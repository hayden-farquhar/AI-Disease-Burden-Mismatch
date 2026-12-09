"""Score the mapper against the author-adjudicated reference standard.

Reads the completed author_review_worksheet.xlsx and the hidden A/B key. It builds the
adjudicated reference (agreements are kept unless the spot-check overturns them) and
recomputes every validation metric with the same code as score_mapping_validation.py.

Usage: python3 apply_author_review.py [path/to/completed_worksheet.xlsx]
Outputs: adjudicated_reference.csv, adjudicated_validation_summary.csv (this folder).
Exits non-zero, listing every problem, if the worksheet is incomplete or invalid.
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score_mapping_validation as smv  # noqa: E402  (import computes the original key)

wb_path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "author_review_worksheet.xlsx"
dis = pd.read_excel(wb_path, sheet_name="Disagreements", dtype=str)
spot = pd.read_excel(wb_path, sheet_name="Agreement spot-check", dtype=str)
rules = pd.read_excel(wb_path, sheet_name="Rule decisions", dtype=str)
key_ab = pd.read_csv(HERE / "author_review_key.csv")
gbd = smv.gbd


def parse(cell):
    if not isinstance(cell, str) or not cell.strip():
        return None
    if cell.strip().lower() in {"(no cause)", "no cause", "none"}:
        return set()
    return {x.strip() for x in cell.split(";") if x.strip()}


errors = []
key = smv.key.copy().set_index("vid")
key["source"] = "agreement (not reviewed)"
ab = key_ab.set_index("case")

for _, r in dis.iterrows():
    case, dec = r["Case"], (r["Decision"] or "").strip() if isinstance(r["Decision"], str) else ""
    vid, a_is_mapper = ab.loc[case, "vid"], ab.loc[case, "a_is_mapper"] in (True, "True")
    if dec not in {"A correct", "B correct", "Other"}:
        errors.append(f"{case}: Decision missing or invalid")
        continue
    if dec == "Other":
        final = parse(r["Final causes (if Other)"])
        if final is None:
            errors.append(f"{case}: Decision is Other but Final causes is blank")
            continue
        bad = final - gbd
        if bad:
            errors.append(f"{case}: not in the 115-cause list: {sorted(bad)}")
            continue
        key.at[vid, "ref"], key.at[vid, "source"] = final, "author: other"
    else:
        chose_mapper = (dec == "A correct") == a_is_mapper
        key.at[vid, "ref"] = set(key.at[vid, "mapper"]) if chose_mapper else set(key.at[vid, "ref"])
        key.at[vid, "source"] = "author: upheld mapper" if chose_mapper else "author: upheld reference"
    for col, flag in [("Not medical", "nonmed"), ("Not AI", "not_ai")]:
        if r[col] in ("Y", "N"):
            key.at[vid, flag] = r[col] == "Y"

for _, r in spot.iterrows():
    case, ans = r["Case"], r["Correct?"]
    vid = ab.loc[case, "vid"]
    if ans not in ("Yes", "No"):
        continue  # the spot-check is optional
    key.at[vid, "source"] = "agreement: spot-check confirmed"
    if ans == "No":
        final = parse(r["Final causes (if No)"])
        if final is None or final - gbd:
            errors.append(f"{case}: Correct? is No but Final causes is blank or invalid")
            continue
        key.at[vid, "ref"], key.at[vid, "source"] = final, "agreement: spot-check overturned"
    for col, flag in [("Not medical", "nonmed"), ("Not AI", "not_ai")]:
        if r[col] in ("Y", "N"):
            key.at[vid, flag] = r[col] == "Y"

# Rule consistency: the author's rule decisions also apply to agreed cases that were not
# individually reviewed. Each case below conflicts with a rule the author set on the "Rule
# decisions" sheet or applied in the review (listed explicitly so the recoding is auditable).
RULE_RECODES = {
    # Diabetic retinopathy -> Diabetes mellitus only (author rule decision R4)
    "V278": ({"Diabetes mellitus"}, "DR rule"), "V290": ({"Diabetes mellitus"}, "DR rule"),
    "V385": ({"Diabetes mellitus"}, "DR rule"), "V415": ({"Diabetes mellitus"}, "DR rule"),
    # Skin cancer with type not stated -> no cause (rule R2; applied by the author in spot-check S12)
    "V013": (set(), "skin cancer unspecified"), "V209": (set(), "skin cancer unspecified"),
    "V241": (set(), "skin cancer unspecified"), "V465": (set(), "skin cancer unspecified"),
    # Generic skin lesions -> no cause (rule 3)
    "V007": (set(), "generic skin lesions"), "V102": (set(), "generic skin lesions"),
}
for vid, (new, why) in RULE_RECODES.items():
    if key.at[vid, "source"] == "agreement (not reviewed)":
        key.at[vid, "ref"], key.at[vid, "source"] = new, "agreement: recoded by author rule"

if errors:
    print(f"{len(errors)} problem(s) in {wb_path.name}:")
    print("\n".join("  " + e for e in errors))
    sys.exit(1)

key = key.reset_index()
out = smv.compute(key)  # current (revised) mapper vs adjudicated reference
# Original mapper (assignments at sampling time) vs the same adjudicated reference
orig = pd.read_csv(HERE / "mapping_sample_key.csv")[["vid", "gbd_causes"]]
# The original assignments use the original name mapping (diabetic retinopathy -> Blindness and
# vision loss), released with v1.0.0 of this repository.
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location(
    "orig_names", HERE / "legacy_v1.0.0_gbd_name_mapping.py")
_om = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_om)
ko = key.drop(columns=["mapper", "gbd_causes"]).merge(orig, on="vid")
ko["mapper"] = ko.gbd_causes.apply(
    lambda s: set() if not isinstance(s, str) or not s
    else {_om.OUR_TO_GBD_NAME.get(x, x) for x in s.split("|")} & gbd)
out.update({f"orig_{k}": v for k, v in smv.compute(ko).items()})
counts = key.source.value_counts().to_dict()
out.update({f"n_{k.replace(': ', '_').replace(' ', '_')}": v for k, v in counts.items()})
out["abstract_consulted"] = int((dis["Abstract consulted"] == "Y").sum())
out["n_disagreements"] = len(dis)
n_spot = int(spot["Correct?"].isin(["Yes", "No"]).sum())
out["spot_check_reviewed"] = n_spot
out["spot_check_overturned"] = int((spot["Correct?"] == "No").sum())
custom_rules = rules[rules.iloc[:, 2].notna()]
out["rule_overrides"] = "; ".join(f"{a} -> {c}" for a, _, c in custom_rules.values) or "none"

for k, v in out.items():
    print(k, v)
key[["vid", "title", "is_mapped", "mapper", "ref", "source", "nonmed", "not_ai"]].to_csv(
    HERE / "adjudicated_reference.csv", index=False)
pd.Series({k: str(v) for k, v in out.items()}).to_csv(HERE / "adjudicated_validation_summary.csv")
