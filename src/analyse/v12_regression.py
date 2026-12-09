"""v1.2 predictors of disease-level AI attention, all 115 GBD causes, sourced covariates.

Covariates (data/external/): public benchmark dataset (documented catalogue; see
dataset_method_note.md), FDA AI-enabled devices authorised by 31 Dec 2023 (FDA list, content
current 4 Sep 2026), population screening recommendation (USPSTF A/B, WHO, UK NSC), high-SDI
share of global burden (GBD 2023), research community size (non-AI medical publications on the
same disease query, OpenAlex, like-for-like comparator), and disease burden.

Models: (M1) log10 AI publications on all six predictors; (M2) the AI excess over general
research, log10[(AI+0.5)/(non-AI+0.5)], on the five predictors other than community size, which
the outcome already conditions on. OLS with HC3 standard errors; VIFs from auxiliary regressions.
Also: dose-response (number of qualifying datasets vs AI publications) and the scenario model.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / "data/external"
OUT = ROOT / "data/analysis/v12/regression"
OUT.mkdir(parents=True, exist_ok=True)
RNG = np.random.default_rng(20261120)

rai = pd.read_csv(ROOT / "data/analysis/v12/core/rai_115.csv", index_col="cause_name")
comp = pd.read_csv(ROOT / "data/analysis/v12/comparator/comparator_totals_115.csv", index_col="cause_name")
ds = pd.read_csv(EXT / "dataset_cause_summary.csv", index_col="cause_name")
fda = pd.read_csv(EXT / "fda_cause_counts.csv", index_col="cause_name")
scr = pd.read_csv(EXT / "screening_coding.csv", index_col="cause_name")
sdi = pd.read_csv(ROOT / "data/gbd/gbd_2023_sdi_dalys_number.csv")
sdi = sdi[(sdi.measure_name.str.startswith("DALYs")) & (sdi.metric_name == "Number") & (sdi.year == 2021)
          & (sdi.location_name == "High SDI") & (sdi.sex_name == "Both") & (sdi.age_name == "All ages")]
hi = sdi.groupby("cause_name").val.sum()

d = rai[["pub_count", "dalys"]].join(comp[["ai", "non_ai"]]).join(ds[["has_dataset", "n_datasets"]])
d = d.join(fda[["n_devices_cleared_by_2023"]]).join(scr[["has_screening"]]).join(hi.rename("hi_dalys"))
assert d.isna().sum().sum() == 0, d[d.isna().any(axis=1)]
d["log_ai"] = np.log10(d.pub_count + 1)
d["log_dalys"] = np.log10(d.dalys)
d["log_comm"] = np.log10(d.non_ai + 1)
d["hic_share"] = d.hi_dalys / d.dalys
d["has_fda"] = (d.n_devices_cleared_by_2023 > 0).astype(int)
d["ai_excess"] = np.log10((d.ai + 0.5) / (d.non_ai + 0.5))
d.to_csv(OUT / "regression_data_115.csv", index_label="cause_name")

X6 = ["log_dalys", "has_dataset", "hic_share", "has_screening", "has_fda", "log_comm"]
X5 = [x for x in X6 if x != "log_comm"]
R = {"n": int(len(d)), "n_has_dataset": int(d.has_dataset.sum()), "n_has_fda": int(d.has_fda.sum()),
     "n_has_screening": int(d.has_screening.sum())}


def vif(df, cols):
    if len(cols) < 2:
        return {cols[0]: 1.0}
    out = {}
    for c in cols:
        r2 = smf.ols(f"{c} ~ " + " + ".join(x for x in cols if x != c), df).fit().rsquared
        out[c] = round(1 / (1 - r2), 2)
    return out


def fit(name, y, xs, df=d):
    m = smf.ols(f"{y} ~ " + " + ".join(xs), df).fit(cov_type="HC3")
    ci = m.conf_int()
    R[name] = {"r2": round(m.rsquared, 3), "adj_r2": round(m.rsquared_adj, 3), "n": int(m.nobs),
               "coef": {k: {"b": round(m.params[k], 3), "lo": round(ci.loc[k, 0], 3),
                            "hi": round(ci.loc[k, 1], 3), "p": round(m.pvalues[k], 4)} for k in xs},
               "vif": vif(df, xs)}
    return m


fit("M1_log_ai_6pred", "log_ai", X6)
fit("M1b_log_ai_5pred_no_comm", "log_ai", X5)
fit("M2_ai_excess_5pred", "ai_excess", X5)
fit("M3_log_ai_dataset_only", "log_ai", ["has_dataset"])
# sensitivity: strict dataset coding (borderline-only causes set to 0; dataset_method_note.md),
# datasets first released by 2017 only, FDA counts excluding borderline (ICH-only) mappings
BORDERLINE_ONLY = ["Leprosy", "Dengue", "Larynx cancer", "Endocrine, metabolic, blood, and immune disorders",
                   "Maternal disorders", "Bipolar disorder", "Eating disorders", "Low back pain"]
assert set(BORDERLINE_ONLY) <= set(d.index)
d["has_dataset_strict"] = d.has_dataset.where(~d.index.isin(BORDERLINE_ONLY), 0)
d["has_dataset_by2017"] = ((d.has_dataset == 1) & (ds.loc[d.index, "earliest_release_year"] <= 2017)).astype(int)
dev = pd.read_csv(EXT / "fda_ai_devices_mapped.csv")
dev = dev[pd.to_datetime(dev["Date of Final Decision"], errors="coerce") <= "2023-12-31"]
dev = dev[~dev.mapping_basis.fillna("").str.contains("borderline")]
strict_fda = set(c for s_ in dev.mapped_causes.dropna() for c in s_.split("|") if c)
d["has_fda_strict"] = d.index.isin(strict_fda).astype(int)
for tag, sub in [("strict_dataset", {"has_dataset": "has_dataset_strict"}),
                 ("dataset_by2017", {"has_dataset": "has_dataset_by2017"}),
                 ("strict_fda", {"has_fda": "has_fda_strict"})]:
    xs = [sub.get(x, x) for x in X6]
    fit(f"S_{tag}_M1", "log_ai", xs)
    fit(f"S_{tag}_M2", "ai_excess", [x for x in xs if x != "log_comm"])
noncovid = d[d.index != "COVID-19"]
fit("S_excl_covid_M1", "log_ai", X6, noncovid)
R["n_has_dataset_strict"] = int(d.has_dataset_strict.sum())
R["n_has_dataset_by2017"] = int(d.has_dataset_by2017.sum())

# drop-one contributions to R2 in M1
full = smf.ols("log_ai ~ " + " + ".join(X6), d).fit().rsquared
R["M1_drop_one_delta_r2"] = {x: round(full - smf.ols("log_ai ~ " + " + ".join(v for v in X6 if v != x), d)
                                       .fit().rsquared, 3) for x in X6}
# dose-response
r, p = spearmanr(d.n_datasets, d.pub_count)
R["dose_response"] = {"rho": round(r, 3), "p": float(p), "n": int(len(d))}
r, p = spearmanr(d.n_datasets, d.ai_excess)
R["dose_response_ai_excess"] = {"rho": round(r, 3), "p": float(p)}

# ---- scenario model on the like-for-like comparator (all 115 causes) ----
gen = (d.non_ai + 0.5) / (d.non_ai + 0.5).sum()
ai = d.pub_count / d.pub_count.sum()
burden = d.dalys / d.dalys.sum()
cw = 1 / (gen / burden + 0.01)
eligible = d[d.dalys >= 1e6]
target = (ai / burden)[eligible.index].nsmallest(10).index
R["scenario_targets"] = list(target)


def targeted(t_rai, idx=target):
    a = ai.copy()
    a[idx] = t_rai * burden[idx]
    return a / a.sum()


scen = {"Business as usual": ai, "Proportional to burden": burden, "Counter-weighted": cw / cw.sum(),
        "Targeted datasets (RAI = 2)": targeted(2.0), "Targeted datasets (RAI = 1)": targeted(1.0),
        "Targeted datasets (RAI = 0.5)": targeted(0.5)}
rows = []
for pct in [0, 1, 2, 5, 10, 15, 20, 30, 40, 50]:
    a_ = pct / 100
    for k, v in scen.items():
        rows.append({"ai_pct": pct, "scenario": k,
                     "rho": spearmanr((1 - a_) * gen + a_ * v, burden)[0]})
sc = pd.DataFrame(rows)
sc.to_csv(OUT / "scenarios_115.csv", index=False)
R["scenario_baseline_rho_general"] = round(spearmanr(gen, burden)[0], 3)
R["scenario_at"] = sc[sc.ai_pct.isin([2, 10, 30])].pivot(index="scenario", columns="ai_pct",
                                                           values="rho").round(3).to_dict()
# permutation: does targeting these 10 beat 10 random eligible causes at 10% AI share?
obs = spearmanr(0.9 * gen + 0.1 * targeted(2.0), burden)[0]
null = []
for _ in range(10000):
    idx = RNG.choice(eligible.index, 10, replace=False)
    null.append(spearmanr(0.9 * gen + 0.1 * targeted(2.0, idx), burden)[0])
R["scenario_permutation"] = {"rho_obs": round(obs, 3), "null_mean": round(float(np.mean(null)), 3),
                             "p": round(float(np.mean(np.array(null) >= obs)), 4)}
(OUT / "regression_results.json").write_text(json.dumps(R, indent=1))
print(json.dumps(R, indent=1))
