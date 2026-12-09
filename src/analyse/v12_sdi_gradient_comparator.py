"""Is the high- vs low-SDI alignment gradient specific to AI research?

Compares the SDI gradient (rho with high-SDI burden minus rho with low-SDI burden) for
  (a) AI research on the identical-query comparator counts,
  (b) non-AI research on the same queries,
  (c) the primary mapped AI corpus (as reported in the main text),
with a paired bootstrap over causes for the AI-minus-non-AI difference in gradients.

Added 2026-12-09 in response to a pre-submission review; not part of the original plan.
Writes data/analysis/v12/comparator/sdi_gradient_comparator.json.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
N_BOOT = 10_000
RNG = np.random.default_rng(20261209)


def load_gbd(path, location):
    g = pd.read_csv(path)
    g = g[(g.measure_name.str.startswith("DALYs")) & (g.metric_name == "Number") & (g.year == 2021)
          & (g.sex_name == "Both") & (g.age_name == "All ages") & (g.location_name == location)]
    return g.groupby("cause_name").val.sum()


sdi_path = ROOT / "data/gbd/gbd_2023_sdi_dalys_number.csv"
hi, lo = load_gbd(sdi_path, "High SDI"), load_gbd(sdi_path, "Low SDI")
comp = pd.read_csv(ROOT / "data/analysis/v12/comparator/comparator_totals_115.csv", index_col="cause_name")
rai = pd.read_csv(ROOT / "data/analysis/v12/core/rai_115.csv", index_col="cause_name")

d = (comp[["ai", "non_ai"]].join(rai["pub_share"].rename("corpus_ai"))
     .join(hi.rename("hi")).join(lo.rename("lo")).dropna())


def grad(x, h, l_):
    rh, rl = spearmanr(x, h)[0], spearmanr(x, l_)[0]
    return rh, rl, rh - rl


R = {"n_causes": int(len(d))}
for col in ["ai", "non_ai", "corpus_ai"]:
    rh, rl, g = grad(d[col], d.hi, d.lo)
    R[col] = {"rho_high_sdi": round(rh, 3), "rho_low_sdi": round(rl, 3), "gradient": round(g, 3)}

ix = np.arange(len(d))
boot = {"ai_minus_non_ai": [], "corpus_ai_minus_non_ai": [], "non_ai_gradient": []}
A, N, C, H, L = (d[c].values for c in ["ai", "non_ai", "corpus_ai", "hi", "lo"])
for _ in range(N_BOOT):
    s = RNG.choice(ix, len(ix))
    gn = grad(N[s], H[s], L[s])[2]
    boot["non_ai_gradient"].append(gn)
    boot["ai_minus_non_ai"].append(grad(A[s], H[s], L[s])[2] - gn)
    boot["corpus_ai_minus_non_ai"].append(grad(C[s], H[s], L[s])[2] - gn)

R["non_ai"]["gradient_ci"] = [round(x, 3) for x in np.percentile(boot["non_ai_gradient"], [2.5, 97.5])]
R["ai_minus_non_ai_gradient"] = {"estimate": round(R["ai"]["gradient"] - R["non_ai"]["gradient"], 3),
                                 "ci": [round(x, 3) for x in np.percentile(boot["ai_minus_non_ai"], [2.5, 97.5])]}
R["corpus_ai_minus_non_ai_gradient"] = {"estimate": round(R["corpus_ai"]["gradient"] - R["non_ai"]["gradient"], 3),
                                        "ci": [round(x, 3) for x in np.percentile(boot["corpus_ai_minus_non_ai"], [2.5, 97.5])]}
R["bootstrap"] = {"n": N_BOOT, "seed": 20261209, "resampling": "causes, paired across distributions"}

# ---- within each first-author income group: high-SDI minus low-SDI rho, paired bootstrap ----
import sys  # noqa: E402
from collections import defaultdict  # noqa: E402
sys.path.insert(0, str(ROOT))
from src.collect.gbd_name_mapping import OUR_TO_GBD_NAME  # noqa: E402

iso = pd.read_csv(ROOT / "data/external/iso3166_all_2026-11-20.csv", keep_default_na=False)
a2to3 = dict(zip(iso["alpha-2"], iso["alpha-3"]))
a2to3.update({"XK": "XKX"})
wb = pd.read_excel(ROOT / "data/external/WB_CLASS_2026-11-20.xlsx", sheet_name="List of economies").dropna(subset=["Income group"])
inc = dict(zip(wb.Code, wb["Income group"]))
grp = {"High income": "HIC", "Upper middle income": "UMIC", "Lower middle income": "LIC_LMIC", "Low income": "LIC_LMIC"}
corpus = pd.read_parquet(ROOT / "data/openalex/medical_ai_2015_2025_mapped.parquet")
mapped = corpus[corpus.is_mapped].copy()
mapped["fa_group"] = mapped.first_author_country.fillna("").map(lambda a: grp.get(inc.get(a2to3.get(a, ""), ""), "Unclassified"))
mid = load_gbd(sdi_path, "Middle SDI")


def cause_counts(df):
    counts = defaultdict(float)
    for causes, w_ in zip(df.gbd_causes, df.fractional_weight):
        for c in causes.split("|"):
            if c:
                counts[OUR_TO_GBD_NAME.get(c, c)] += w_
    return pd.Series(counts)


H_, M_, L_ = (x.reindex(rai.index).fillna(0).values for x in (hi, mid, lo))
R["author_group_high_minus_low"] = {}
for g in ["HIC", "UMIC", "LIC_LMIC"]:
    c = cause_counts(mapped[mapped.fa_group == g]).reindex(rai.index, fill_value=0.0).values
    est_hl = spearmanr(c, H_)[0] - spearmanr(c, L_)[0]
    est_hm = spearmanr(c, H_)[0] - spearmanr(c, M_)[0]
    bh, bm = [], []
    for _ in range(N_BOOT):
        s = RNG.choice(len(c), len(c))
        rh_ = spearmanr(c[s], H_[s])[0]
        bh.append(rh_ - spearmanr(c[s], L_[s])[0])
        bm.append(rh_ - spearmanr(c[s], M_[s])[0])
    R["author_group_high_minus_low"][g] = {
        "n_papers": int((mapped.fa_group == g).sum()),
        "high_minus_low": round(est_hl, 3), "ci": [round(x, 3) for x in np.percentile(bh, [2.5, 97.5])],
        "high_minus_middle": round(est_hm, 3), "ci_hm": [round(x, 3) for x in np.percentile(bm, [2.5, 97.5])]}

out = ROOT / "data/analysis/v12/comparator/sdi_gradient_comparator.json"
out.write_text(json.dumps(R, indent=1))
print(json.dumps(R, indent=1))
