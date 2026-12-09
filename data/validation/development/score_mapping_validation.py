"""Score the title-to-GBD mapper against blind title-level reference coding.

Reference codes (claude_codes_batch*.txt) were assigned from titles alone, without sight of
the mapper output, by an AI model (Claude); they await author verification of the
disagreement file. Precision is paper-level among mapped papers; recall is weighted back to
the corpus using the stratified design (250 mapped + 250 unmapped).
"""
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from src.collect.gbd_name_mapping import OUR_TO_GBD_NAME  # noqa: E402

CODE = {
    "LARYNX": "Larynx cancer", "ALZ": "Alzheimer's disease and other dementias",
    "MEL": "Malignant skin melanoma", "URIN": "Urinary diseases and male infertility",
    "BRCA": "Breast cancer", "TB": "Tuberculosis", "LIVC": "Liver cancer",
    "CIRR": "Cirrhosis and other chronic liver diseases", "PROST": "Prostate cancer",
    "ESOC": "Esophageal cancer", "OA": "Osteoarthritis",
    "BRAIN": "Brain and central nervous system cancer", "AF": "Atrial fibrillation and flutter",
    "COVID": "COVID-19", "ENDO": "Endocrine, metabolic, blood, and immune disorders",
    "LEUK": "Leukemia", "IHD": "Ischemic heart disease", "PANC": "Pancreatic cancer",
    "NEO": "Neonatal disorders", "STROKE": "Stroke", "CKD": "Chronic kidney disease",
    "BLIND": "Blindness and vision loss", "COPD": "Chronic obstructive pulmonary disease",
    "OMSK": "Other musculoskeletal disorders",
    "OCVD": "Other cardiovascular and circulatory diseases", "UTER": "Uterine cancer",
    "LUNG": "Tracheal, bronchus, and lung cancer", "RA": "Rheumatoid arthritis",
    "HEAR": "Age-related and other hearing loss", "PARK": "Parkinson's disease",
    "DM": "Diabetes mellitus", "COLO": "Colon and rectum cancer",
    "IBD": "Inflammatory bowel disease", "CERV": "Cervical cancer", "OVAR": "Ovarian cancer",
    "HIV": "HIV/AIDS", "DEP": "Depressive disorders", "THYC": "Thyroid cancer",
    "LRI": "Lower respiratory infections", "ORALD": "Oral disorders",
    "AUT": "Autism spectrum disorders", "ORAL": "Lip and oral cavity cancer",
    "EPI": "Idiopathic epilepsy", "NECK": "Neck pain", "CONG": "Congenital birth defects",
    "ROAD": "Road injuries", "MS": "Multiple sclerosis", "SELF": "Self-harm",
    "ADHD": "Attention-deficit/hyperactivity disorder", "GYN": "Gynecological diseases",
    "HODG": "Hodgkin lymphoma", "MAT": "Maternal disorders", "PSOR": "Psoriasis",
    "STOM": "Stomach cancer", "DIAR": "Diarrheal diseases",
    "UPDIG": "Upper digestive system diseases", "MAL": "Malaria", "BLAD": "Bladder cancer",
    "ALC": "Alcohol use disorders", "ORESP": "Other chronic respiratory diseases",
    "SCZ": "Schizophrenia", "BIP": "Bipolar disorder", "KIDC": "Kidney cancer",
}
N_MAPPED, N_TOTAL = 84611, 197844
N_UNMAPPED = N_TOTAL - N_MAPPED


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return round((c - h) / d, 3), round((c + h) / d, 3)


rows = []
for f in sorted(glob.glob(str(HERE / "claude_codes_batch*.txt"))):
    for line in open(f):
        v, c, n = line.rstrip("\n").split("|", 2)
        rows.append((v, c, n))
cd = pd.DataFrame(rows, columns=["vid", "code", "note"])
assert cd.vid.is_unique and len(cd) == 500
cd["ref"] = cd.code.apply(lambda c: set() if c == "NONE" else {CODE[x] for x in c.split(";")})
cd["ambiguous"] = cd.note.str.startswith("ambig")
cd["nonmed"] = cd.note.str.contains("nonmed")
cd["not_ai"] = cd.note.str.contains("not AI")

rai = pd.read_csv(ROOT / "data/validation/holdout/cause_list.csv")
gbd = set(rai.cause_name)
lv = rai.set_index("cause_name").level1.to_dict()

key = pd.read_csv(HERE / "mapping_sample_key.csv").merge(cd, on="vid")
# Score the CURRENT mapper: take each sampled paper's causes from the current corpus file.
# is_mapped keeps the sampling stratum (mapped/unmapped when the sample was drawn), which
# the corpus weighting of recall depends on. N_MAPPED/N_UNMAPPED are the sampling-frame sizes.
cur = pd.read_parquet(ROOT / "data/openalex/medical_ai_2015_2025_mapped.parquet",
                      columns=["openalex_id", "gbd_causes"])
key = key.drop(columns="gbd_causes").merge(cur, on="openalex_id", how="left")
key["mapper"] = key.gbd_causes.apply(
    lambda s: set() if not isinstance(s, str) or not s
    else {OUR_TO_GBD_NAME.get(x, x) for x in s.split("|")} & gbd)
key["ref"] = key.ref.apply(lambda s: s & gbd)
def compute(key):
    """Validation metrics for a scored key (columns mapper, ref, is_mapped, ambiguous, nonmed, not_ai)."""
    m, u = key[key.is_mapped], key[~key.is_mapped]

    out = {}
    mm = m[m.mapper.str.len() > 0]
    strict = mm.apply(lambda r: len(r.ref) > 0 and r.mapper <= r.ref, axis=1).sum()
    lenient = mm.apply(lambda r: len(r.mapper & r.ref) > 0, axis=1).sum()
    out["n_mapped_scored"] = len(mm)
    out["precision_strict"] = round(strict / len(mm), 3)
    out["precision_strict_ci"] = wilson(strict, len(mm))
    out["precision_lenient"] = round(lenient / len(mm), 3)
    out["precision_lenient_ci"] = wilson(lenient, len(mm))
    ma = mm[~mm.ambiguous]
    out["precision_strict_unambiguous"] = round(
        ma.apply(lambda r: len(r.ref) > 0 and r.mapper <= r.ref, axis=1).mean(), 3)

    pos_m = (m.ref.str.len() > 0).mean()
    pos_u = (u.ref.str.len() > 0).mean()
    hit_m = m.apply(lambda r: len(r.mapper & r.ref) > 0, axis=1).mean()
    recall = N_MAPPED * hit_m / (N_MAPPED * pos_m + N_UNMAPPED * pos_u)
    out["unmapped_with_cause"] = int((u.ref.str.len() > 0).sum())
    out["recall_weighted"] = round(recall, 3)
    out["f1_strict"] = round(2 * out["precision_strict"] * recall / (out["precision_strict"] + recall), 3)
    out["nonmed_in_sample"] = int(key.nonmed.sum())
    out["not_ai_in_sample"] = int(key.not_ai.sum())

    res = []
    for L in sorted(set(lv.values())):
        a = m[m.ref.apply(lambda s: any(lv[x] == L for x in s))]
        b = u[u.ref.apply(lambda s: any(lv[x] == L for x in s))]
        hit = a.apply(lambda r: any(lv[x] == L for x in (r.mapper & r.ref)), axis=1).sum()
        denom = N_MAPPED * len(a) / len(m) + N_UNMAPPED * len(b) / len(u)
        res.append((L, len(a), len(b), round(N_MAPPED * hit / len(m) / denom, 3) if denom else None))
    out["recall_by_level1"] = res
    return out


if __name__ == "__main__":
    out = compute(key)
    for k, v in out.items():
        print(k, v)

    key["disagree"] = key.apply(lambda r: r.mapper != r.ref, axis=1)
    key[key.disagree][["vid", "title", "mapper", "ref", "note"]].to_csv(
        HERE / "disagreements_for_author_review.csv", index=False)
    key.drop(columns=["disagree"]).to_csv(HERE / "mapping_validation_scored.csv", index=False)
    pd.Series({k: str(v) for k, v in out.items()}).to_csv(HERE / "mapping_validation_summary.csv")
