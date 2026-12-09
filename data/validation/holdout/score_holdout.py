"""Score the frozen revised mapper against the blind hold-out reference coding.

Reuses compute() from score_mapping_validation.py (identical metrics), with the sampling-frame
sizes of the hold-out (strata defined by the revised mapper). Writes holdout_scored.csv and
holdout_unadjudicated_summary.csv; disagreements go to the author worksheet.
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "development"))
import score_mapping_validation as smv  # noqa: E402

smv.N_MAPPED, smv.N_UNMAPPED = 77141, 197844 - 77141  # hold-out sampling frame (PROTOCOL.md)
gbd = smv.gbd

rows = [l.rstrip("\n").split("|", 2) for l in open(HERE / "holdout_reference_codes.txt") if l.strip()]
cd = pd.DataFrame(rows, columns=["hid", "code", "note"])
cd["ref"] = cd.code.apply(lambda c: set() if c.strip() == "NONE" else {x.strip() for x in c.split(";")})
bad = set().union(*cd.ref) - gbd
assert not bad and cd.hid.is_unique and len(cd) == 400, (bad, len(cd))
cd["ambiguous"] = cd.note.str.contains("ambig")
cd["nonmed"] = cd.note.str.contains("nonmed")
cd["not_ai"] = cd.note.str.contains("not AI")

key = pd.read_csv(HERE / "holdout_sample_key.csv").merge(cd, on="hid")
key["mapper"] = key.gbd_causes.apply(
    lambda s: set() if not isinstance(s, str) or not s
    else {smv.OUR_TO_GBD_NAME.get(x, x) for x in s.split("|")} & gbd)
# The mapper's dictionary still carries a non-study "Sepsis" entry; it is dropped here (as in the
# primary validation), so a sepsis-only paper sits in the mapped stratum with an empty cause set:
# excluded from precision, counted in the stratum for recall weighting. See PROTOCOL.md, note 1.
key["sepsis_only"] = key.is_mapped & (key.mapper.str.len() == 0)


def compute(k):
    return smv.compute(k)


if __name__ == "__main__":
    out = compute(key)
    out["n_disagreements"] = int((key.mapper != key.ref).sum())
    for k, v in out.items():
        print(k, v)
    key.to_csv(HERE / "holdout_scored.csv", index=False)
    pd.Series({k: str(v) for k, v in out.items()}).to_csv(HERE / "holdout_unadjudicated_summary.csv")
