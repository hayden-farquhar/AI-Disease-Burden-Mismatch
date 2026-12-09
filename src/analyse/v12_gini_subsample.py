"""Count-size check for the AI vs non-AI concentration comparison (v1.2, post hoc).

AI counts per cause are far smaller than non-AI counts, and small counts inflate dispersion
measures. Each draw thins the non-AI distribution to the AI total by sampling papers without
replacement (multivariate hypergeometric), then recomputes the Gini coefficient and the median
absolute log RAI (+0.5 continuity, as in v12_comparator_totals.py). If the AI-vs-non-AI gap
were a small-count artefact, the thinned non-AI values would approach the AI values.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/analysis/v12/comparator"
RNG = np.random.default_rng(20261210)
N_DRAWS = 2000

tot = pd.read_csv(OUT / "comparator_totals_115.csv", index_col="cause_name")
daly_share = (tot.dalys / tot.dalys.sum()).values


def gini(x):
    x = np.sort(np.asarray(x, float))
    n = len(x)
    return (2 * np.sum(np.arange(1, n + 1) * x) / (n * x.sum())) - (n + 1) / n


def med_abs_log_rai(counts):
    share = (counts + 0.5) / (counts + 0.5).sum()
    return float(np.median(np.abs(np.log(share / daly_share))))


ai = tot.ai.values.astype(np.int64)
non_ai = tot.non_ai.values.astype(np.int64)
n_ai = int(ai.sum())

g_sub, m_sub = [], []
for _ in range(N_DRAWS):
    s = RNG.multivariate_hypergeometric(non_ai, n_ai)
    g_sub.append(gini(s))
    m_sub.append(med_abs_log_rai(s))
g_sub, m_sub = np.array(g_sub), np.array(m_sub)

R = {
    "n_causes": int(len(tot)),
    "n_draws": N_DRAWS,
    "ai_total": n_ai,
    "non_ai_total": int(non_ai.sum()),
    "gini_ai": round(gini(ai), 3),
    "gini_non_ai_full": round(gini(non_ai), 3),
    "gini_non_ai_thinned_mean": round(float(g_sub.mean()), 3),
    "gini_non_ai_thinned_95": [round(float(x), 3) for x in np.percentile(g_sub, [2.5, 97.5])],
    "share_draws_thinned_gini_ge_ai": float((g_sub >= gini(ai)).mean()),
    "med_abs_log_rai_ai": round(med_abs_log_rai(ai), 3),
    "med_abs_log_rai_non_ai_full": round(med_abs_log_rai(non_ai), 3),
    "med_abs_log_rai_non_ai_thinned_mean": round(float(m_sub.mean()), 3),
    "med_abs_log_rai_non_ai_thinned_95": [round(float(x), 3) for x in np.percentile(m_sub, [2.5, 97.5])],
    "share_draws_thinned_mal_ge_ai": float((m_sub >= med_abs_log_rai(ai)).mean()),
}
(OUT / "gini_subsample_results.json").write_text(json.dumps(R, indent=1))
print(json.dumps(R, indent=1))
