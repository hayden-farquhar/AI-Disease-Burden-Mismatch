"""Cross-sectional AI vs non-AI medical research alignment over all 115 causes (v1.2).

Uses 2015-2025 totals only from the like-for-like comparator harvest (identical disease
queries with and without an AI-term restriction). Year-level comparator data are reserved
for the pre-registered event study and are not analysed here.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, wilcoxon

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/analysis/v12/comparator"
RNG = np.random.default_rng(20261120)

cy = pd.read_csv(OUT / "comparator_by_cause_year.csv")
med = cy[cy.cause == "__all_medicine__"]
tot = cy[cy.cause != "__all_medicine__"].groupby("cause")[["all", "ai", "non_ai", "llm"]].sum()
rai = pd.read_csv(ROOT / "data/analysis/v12/core/rai_115.csv", index_col="cause_name")
tot = tot.join(rai[["dalys"]], how="inner")
for k in ["ai", "non_ai"]:
    tot[f"{k}_share"] = (tot[k] + 0.5) / (tot[k] + 0.5).sum()  # +0.5 keeps zero-count causes finite on the log scale
    tot[f"{k}_rai"] = tot[f"{k}_share"] / (tot.dalys / tot.dalys.sum())
tot["ai_fraction"] = tot.ai / tot["all"]
tot.to_csv(OUT / "comparator_totals_115.csv", index_label="cause_name")

R = {"n_causes": int(len(tot)), "n_zero_ai": int((tot.ai == 0).sum())}


def gini(x):
    x = np.sort(np.asarray(x, float))
    n = len(x)
    return (2 * np.sum(np.arange(1, n + 1) * x) / (n * x.sum())) - (n + 1) / n


R["gini_ai"], R["gini_non_ai"] = round(gini(tot.ai), 3), round(gini(tot.non_ai), 3)
gb = [gini(tot.ai.values[s]) - gini(tot.non_ai.values[s])
      for s in (RNG.choice(len(tot), len(tot)) for _ in range(10000))]
R["gini_diff_ci"] = [round(x, 3) for x in np.percentile(gb, [2.5, 97.5])]
r_ai = spearmanr(tot.ai_share, tot.dalys)[0]
r_gen = spearmanr(tot.non_ai_share, tot.dalys)[0]
boot = []
ix = np.arange(len(tot))
for _ in range(10000):
    s = RNG.choice(ix, len(ix))
    boot.append(spearmanr(tot.ai_share.values[s], tot.dalys.values[s])[0]
                - spearmanr(tot.non_ai_share.values[s], tot.dalys.values[s])[0])
R.update(rho_ai=round(r_ai, 3), rho_non_ai=round(r_gen, 3), rho_diff=round(r_ai - r_gen, 3),
         rho_diff_ci=[round(x, 3) for x in np.percentile(boot, [2.5, 97.5])])
lr = np.log(tot.ai_rai) - np.log(tot.non_ai_rai)
R["median_log_rai_ratio"] = round(float(np.median(lr)), 3)
R["wilcoxon_p_abs_log_rai"] = float(wilcoxon(np.abs(np.log(tot.ai_rai)), np.abs(np.log(tot.non_ai_rai))).pvalue)
R["median_abs_log_rai_ai"] = round(float(np.median(np.abs(np.log(tot.ai_rai)))), 3)
R["median_abs_log_rai_non_ai"] = round(float(np.median(np.abs(np.log(tot.non_ai_rai)))), 3)
R["ai_over_general_top"] = (tot.ai_rai / tot.non_ai_rai).nlargest(6).round(2).to_dict()
R["ai_over_general_bottom"] = (tot.ai_rai / tot.non_ai_rai).nsmallest(6).round(2).to_dict()
R["rho_ai_api_vs_corpus_counts"] = round(spearmanr(tot.ai, rai.loc[tot.index, "pub_count"])[0], 3)
R["ai_fraction_overall_medicine_2015"] = round(float(med[med.year == 2015]["ai"].iloc[0] / med[med.year == 2015]["all"].iloc[0]) * 100, 2)
R["ai_fraction_overall_medicine_2025"] = round(float(med[med.year == 2025]["ai"].iloc[0] / med[med.year == 2025]["all"].iloc[0]) * 100, 2)
R["medicine_articles_2015"], R["medicine_articles_2025"] = int(med[med.year == 2015]["all"].iloc[0]), int(med[med.year == 2025]["all"].iloc[0])
R["llm_share_of_ai_mapped_queries_pct"] = round(100 * tot.llm.sum() / tot.ai.sum(), 2)
R["rho_llm"] = round(spearmanr(tot.llm / tot.llm.sum(), tot.dalys)[0], 3)
(OUT / "comparator_totals_results.json").write_text(json.dumps(R, indent=1))
print(json.dumps(R, indent=1))
