"""Post-hoc bound (not pre-specified): sensitivity of the headline alignment to the error
clusters the hold-out exposed. No dictionary change; reported as a labelled sensitivity.
  1. Hypertensive heart disease: 0 of 6 hold-out assignments correct (blood-pressure physiology).
     Worst case: set its paper count to zero.
  2. COVID-19 pneumonia double-coded to lower respiratory infections: reassign the LRI share of
     papers coded to both causes to COVID-19.
Writes holdout_error_bound.json.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
rai = pd.read_csv(ROOT / "data/analysis/v12/core/rai_115.csv", index_col="cause_name")
corpus = pd.read_parquet(ROOT / "data/openalex/medical_ai_2015_2025_mapped.parquet",
                         columns=["gbd_causes", "fractional_weight"])


def gini(x):
    x = np.sort(np.asarray(x, float))
    n = len(x)
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


def summary(pc):
    sh = pc / pc.sum()
    return {"rho": round(float(spearmanr(sh, rai.daly_share)[0]), 3), "gini": round(gini(pc), 3)}


out = {"base": summary(rai.pub_count)}
p = rai.pub_count.copy()
p["Hypertensive heart disease"] = 0
out["hhd_zero"] = summary(p)
both = corpus.gbd_causes.str.contains("COVID-19", regex=False) & corpus.gbd_causes.str.contains(
    "Lower respiratory infections", regex=False)
w = float(corpus.fractional_weight[both].sum())
p = rai.pub_count.copy()
p["Lower respiratory infections"] -= w
p["COVID-19"] += w
out["covid_lri_reassigned"] = summary(p) | {"n_papers": int(both.sum()), "weight_moved": round(w, 1)}
p["Hypertensive heart disease"] = 0
out["both"] = summary(p)
out["hhd_papers"] = round(float(rai.loc["Hypertensive heart disease", "pub_count"]), 1)
out["hhd_rai"] = round(float(rai.loc["Hypertensive heart disease", "rai"]), 2)
print(out)
json.dump(out, open(HERE / "holdout_error_bound.json", "w"), indent=1)
