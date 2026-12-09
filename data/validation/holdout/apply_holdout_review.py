"""Score the frozen revised mapper against the author-adjudicated hold-out reference.

Reads the completed holdout_review_worksheet.xlsx and the hidden A/B key, builds the
adjudicated reference (agreements kept unless the optional spot-check overturns them) and
computes the pre-specified metrics with the same code as the primary validation.
Exits non-zero, listing every problem, if the worksheet is incomplete or invalid.
Outputs: holdout_adjudicated_reference.csv, holdout_validation_summary.csv (this folder).
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score_holdout as sh  # noqa: E402

wb = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "holdout_review_worksheet.xlsx"
dis = pd.read_excel(wb, sheet_name="Disagreements", dtype=str)
spot = pd.read_excel(wb, sheet_name="Agreement spot-check", dtype=str)
ab = pd.read_csv(HERE / "holdout_review_key.csv").set_index("case")
gbd = sh.gbd


def parse(cell):
    if not isinstance(cell, str) or not cell.strip():
        return None
    if cell.strip().lower() in {"(no cause)", "no cause", "none"}:
        return set()
    return {x.strip() for x in cell.split(";") if x.strip()}


def flags(r, hid):
    for col, flag in [("Not medical", "nonmed"), ("Not AI", "not_ai")]:
        if r[col] in ("Y", "N"):
            key.at[hid, flag] = r[col] == "Y"


errors = []
key = sh.key.copy().set_index("hid")
key["source"] = "agreement (not reviewed)"
for _, r in dis.iterrows():
    case = r["Case"]
    dec = r["Decision"].strip() if isinstance(r["Decision"], str) else ""
    hid, a_is_mapper = ab.loc[case, "hid"], ab.loc[case, "a_is_mapper"] in (True, "True")
    if dec not in {"A correct", "B correct", "Other"}:
        errors.append(f"{case}: Decision missing or invalid")
        continue
    if dec == "Other":
        final = parse(r["Final causes (if Other)"])
        if final is None or final - gbd:
            errors.append(f"{case}: Other needs Final causes from the 115-cause list "
                          f"({sorted(final - gbd) if final else 'blank'})")
            continue
        key.at[hid, "ref"], key.at[hid, "source"] = final, "author: other"
    else:
        chose_mapper = (dec == "A correct") == a_is_mapper
        key.at[hid, "ref"] = set(key.at[hid, "mapper"] if chose_mapper else key.at[hid, "ref"])
        key.at[hid, "source"] = "author: upheld mapper" if chose_mapper else "author: upheld reference"
    flags(r, hid)

for _, r in spot.iterrows():
    case, ans = r["Case"], r["Correct?"]
    if ans not in ("Yes", "No"):
        continue  # optional
    hid = ab.loc[case, "hid"]
    key.at[hid, "source"] = "agreement: spot-check confirmed"
    if ans == "No":
        final = parse(r["Final causes (if No)"])
        if final is None or final - gbd:
            errors.append(f"{case}: Correct? is No but Final causes is blank or invalid")
            continue
        key.at[hid, "ref"], key.at[hid, "source"] = final, "agreement: spot-check overturned"
    flags(r, hid)

if errors:
    print(f"{len(errors)} problem(s) in {wb.name}:\n" + "\n".join("  " + e for e in errors))
    sys.exit(1)

key = key.reset_index()
out = sh.compute(key)
out.update({f"n_{k.replace(': ', '_').replace(' ', '_')}": v
            for k, v in key.source.value_counts().to_dict().items()})
out["n_disagreements"] = len(dis)
out["abstract_consulted"] = int((dis["Abstract consulted"] == "Y").sum())
out["spot_check_reviewed"] = int(spot["Correct?"].isin(["Yes", "No"]).sum())
out["spot_check_overturned"] = int((spot["Correct?"] == "No").sum())
for k, v in out.items():
    print(k, v)
key[["hid", "openalex_id", "title", "is_mapped", "mapper", "ref", "source", "nonmed", "not_ai"]].to_csv(
    HERE / "holdout_adjudicated_reference.csv", index=False)
pd.Series({k: str(v) for k, v in out.items()}).to_csv(HERE / "holdout_validation_summary.csv")
