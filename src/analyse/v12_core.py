"""v1.2 core recomputation: every descriptive value reported in the main text.

Rebuilds the Research Attention Index from the mapped corpus and GBD 2023 (year-2021 DALYs),
then recomputes alignment, concentration, extremes, the SDI gradient (with a bootstrap CI
for the difference between dependent correlations), temporal trends (OLS plus Mann-Kendall),
method and modality shares, year-normalised citation impact, author-country groupings using
the World Bank classification, and the GBD Level 1 comparison against Rottingen et al.
(2013) clinical-trial shares. Results are written to data/analysis/v12/core/.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, linregress, mannwhitneyu, spearmanr

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.collect.gbd_causes import GBD_CAUSE_DICTIONARY  # noqa: E402
from src.collect.gbd_name_mapping import OUR_TO_GBD_NAME  # noqa: E402

OUT = ROOT / "data/analysis/v12/core"
OUT.mkdir(parents=True, exist_ok=True)
RNG = np.random.default_rng(20261120)
N_BOOT = 10000
R = {}


def gini(x):
    x = np.sort(np.asarray(x, float))
    n = len(x)
    return (2 * np.sum(np.arange(1, n + 1) * x) / (n * x.sum())) - (n + 1) / n


def load_gbd(path, location=None):
    g = pd.read_csv(path)
    g = g[(g.measure_name.str.startswith("DALYs")) & (g.metric_name == "Number") & (g.year == 2021)
          & (g.sex_name == "Both") & (g.age_name == "All ages")]
    if location:
        g = g[g.location_name == location]
    return g.groupby("cause_name").val.sum()


def cause_counts(df, fractional=True):
    counts = defaultdict(float)
    for causes, w in zip(df.gbd_causes, df.fractional_weight):
        for c in causes.split("|"):
            if c:
                counts[OUR_TO_GBD_NAME.get(c, c)] += w if fractional else 1.0
    return pd.Series(counts)


def rai_table(pubs, dalys):
    t = pd.DataFrame({"pub_count": pubs}).join(dalys.rename("dalys"), how="inner")
    t = t[t.dalys > 0]
    t["pub_share"] = t.pub_count / t.pub_count.sum()
    t["daly_share"] = t.dalys / t.dalys.sum()
    t["rai"] = t.pub_share / t.daly_share
    return t.sort_values("rai", ascending=False)


corpus = pd.read_parquet(ROOT / "data/openalex/medical_ai_2015_2025_mapped.parquet")
mapped = corpus[corpus.is_mapped]
glob_dalys = load_gbd(ROOT / "data/gbd/gbd_2023_global_dalys_number.csv")
rai = rai_table(cause_counts(mapped), glob_dalys)
rai["level1"] = [next((v["level1"] for k, v in GBD_CAUSE_DICTIONARY.items()
                       if OUR_TO_GBD_NAME.get(k, k) == c), "") for c in rai.index]
rai.to_csv(OUT / "rai_115.csv", index_label="cause_name")

# ---- corpus and coverage ----
R["n_corpus"] = int(len(corpus))
R["n_mapped"] = int(len(mapped))
R["pct_mapped"] = round(100 * len(mapped) / len(corpus), 1)
R["n_causes"] = int(len(rai))
R["daly_coverage_pct"] = round(100 * rai.dalys.sum() / glob_dalys.sum(), 1)
by_year = corpus.groupby("year").size()
R["pubs_2015"], R["pubs_2025"] = int(by_year[2015]), int(by_year[2025])

# ---- alignment ----
rho, p = spearmanr(rai.pub_share, rai.daly_share)
boot = []
idx = np.arange(len(rai))
for _ in range(N_BOOT):
    s = RNG.choice(idx, len(idx))
    boot.append(spearmanr(rai.pub_share.values[s], rai.daly_share.values[s])[0])
R["rho"] = round(rho, 3)
R["rho_ci"] = [round(x, 3) for x in np.percentile(boot, [2.5, 97.5])]
R["rho_p"] = float(p)
R["gini"] = round(gini(rai.pub_count), 3)
R["top10_share_pct"] = round(100 * rai.pub_count.nlargest(10).sum() / rai.pub_count.sum(), 1)
half = len(rai) // 2
R["bottom_half_n"] = half
R["bottom_half_share_pct"] = round(100 * rai.pub_count.nsmallest(half).sum() / rai.pub_count.sum(), 1)
R["median_rai"] = round(rai.rai.median(), 2)
R["median_rai_ci"] = [round(x, 2) for x in np.percentile(
    [np.median(RNG.choice(rai.rai.values, len(rai))) for _ in range(N_BOOT)], [2.5, 97.5])]
R["n_over"], R["n_under"] = int((rai.rai > 1).sum()), int((rai.rai < 1).sum())
el = linregress(np.log10(rai.dalys), np.log10(rai.pub_count))
R["elasticity"] = round(el.slope, 3)
R["elasticity_r2"] = round(el.rvalue ** 2, 2)
R["elasticity_p"] = float(el.pvalue)

# ---- extremes: all causes, and causes with >= 1 million DALYs (small-denominator rule) ----
def ext(t, n=5):
    f = lambda d: [(c, round(r.rai, 3 if r.rai < 1 else 1), round(r.pub_count), round(r.dalys / 1e6, 1))
                   for c, r in d.iterrows()]
    return {"top": f(t.head(n)), "bottom": f(t.tail(n).iloc[::-1])}


R["extremes_all"] = ext(rai)
R["extremes_ge1M_dalys"] = ext(rai[rai.dalys >= 1e6])
R["n_causes_ge1M_dalys"] = int((rai.dalys >= 1e6).sum())

# ---- SDI gradient ----
sdi_path = ROOT / "data/gbd/gbd_2023_sdi_dalys_number.csv"
hi = load_gbd(sdi_path, "High SDI")
lo = load_gbd(sdi_path, "Low SDI")
sdi = rai[["pub_share"]].join(hi.rename("hi")).join(lo.rename("lo")).dropna()
rh, rl = spearmanr(sdi.pub_share, sdi.hi)[0], spearmanr(sdi.pub_share, sdi.lo)[0]
d_boot = []
ix = np.arange(len(sdi))
for _ in range(N_BOOT):
    s = RNG.choice(ix, len(ix))
    d_boot.append(spearmanr(sdi.pub_share.values[s], sdi.hi.values[s])[0]
                  - spearmanr(sdi.pub_share.values[s], sdi.lo.values[s])[0])
R["sdi_n"] = int(len(sdi))
R["rho_high_sdi"], R["rho_low_sdi"] = round(rh, 3), round(rl, 3)
R["rho_sdi_diff"] = round(rh - rl, 3)
R["rho_sdi_diff_ci"] = [round(x, 3) for x in np.percentile(d_boot, [2.5, 97.5])]

# ---- temporal ----
# fixed set of 115 causes each year; causes with no papers in a year enter as zero
yr = []
for y, d in mapped.groupby("year"):
    c = cause_counts(d).reindex(rai.index, fill_value=0.0)
    yr.append({"year": y, "rho": spearmanr(c, rai.dalys)[0], "gini": gini(c),
               "n_causes_nonzero": int((c > 0).sum()), "n": len(d)})
yr = pd.DataFrame(yr)
yr.to_csv(OUT / "yearly_alignment.csv", index=False)
for k in ["rho", "gini"]:
    lr = linregress(yr.year, yr[k])
    tau, ptau = kendalltau(yr.year, yr[k])
    R[f"trend_{k}_slope"] = round(lr.slope, 4)
    R[f"trend_{k}_p"] = round(lr.pvalue, 3)
    R[f"trend_{k}_mk_tau"] = round(tau, 3)
    R[f"trend_{k}_mk_p"] = round(ptau, 4)
R["rho_2015"], R["rho_2025"] = round(yr.rho.iloc[0], 2), round(yr.rho.iloc[-1], 2)

# ---- methods and modality (title patterns from the original analysis code) ----
from src.analyse.title_classifiers import classify_method, classify_modality  # noqa: E402

meth = corpus.title.apply(classify_method)
corpus["method"] = meth.apply(lambda x: x[0] if x else "Unclassified")
corpus["modality"] = corpus.title.apply(classify_modality).apply(lambda x: x[0] if x else "Unclassified")
R["method_share_pct"] = (100 * corpus.method.value_counts(normalize=True)).round(1).to_dict()
R["modality_share_pct"] = (100 * corpus.modality.value_counts(normalize=True)).round(1).to_dict()
my = pd.crosstab(corpus.year, corpus.method, normalize="index") * 100
my.round(2).to_csv(OUT / "method_by_year.csv")
R["method_by_year_2015_2025"] = my.loc[[2015, 2025]].round(1).to_dict()
llm = corpus.title.str.contains(r"large language model|\bllm|chatgpt|\bgpt-?\d|foundation model",
                                case=False, regex=True)
R["llm_title_pct_2025"] = round(100 * llm[corpus.year == 2025].mean(), 2)
R["llm_title_pct_2023_2025"] = round(100 * llm[corpus.year >= 2023].mean(), 2)

# ---- citations: percentile of cited_by_count within publication year ----
mapped = corpus[corpus.is_mapped].copy()
corpus["cite_pct"] = corpus.groupby("year").cited_by_count.rank(pct=True)
mapped["cite_pct"] = corpus.loc[mapped.index, "cite_pct"]
pc = mapped[mapped.primary_cause != ""].copy()
pc["cause"] = pc.primary_cause.map(lambda c: OUR_TO_GBD_NAME.get(c, c))
cp = pc.groupby("cause").cite_pct.median().to_frame().join(rai.rai, how="inner")
over, under = cp[cp.rai > 1].cite_pct, cp[cp.rai < 1].cite_pct
R["cite_pct_over_median"] = round(over.median(), 3)
R["cite_pct_under_median"] = round(under.median(), 3)
R["cite_pct_p"] = round(mannwhitneyu(over, under).pvalue, 3)
R["cite_pct_rho_with_log_rai"] = round(spearmanr(cp.cite_pct, np.log(cp.rai))[0], 3)
R["cite_pct_rho_p"] = round(spearmanr(cp.cite_pct, np.log(cp.rai))[1], 3)

# ---- countries: World Bank income groups (FY2027 classification, accessed 2026-11-20) ----
iso = pd.read_csv(ROOT / "data/external/iso3166_all_2026-11-20.csv", keep_default_na=False)
a2to3 = dict(zip(iso["alpha-2"], iso["alpha-3"]))
a2to3.update({"XK": "XKX"})
wb = pd.read_excel(ROOT / "data/external/WB_CLASS_2026-11-20.xlsx", sheet_name="List of economies")
wb = wb.dropna(subset=["Income group"])
inc = dict(zip(wb.Code, wb["Income group"]))
grp = {"High income": "HIC", "Upper middle income": "UMIC", "Lower middle income": "LMIC_lower",
       "Low income": "LIC"}


def income(a2):
    return grp.get(inc.get(a2to3.get(a2, ""), ""), "Unclassified")


corpus["fa_income"] = corpus.first_author_country.fillna("").map(income)
R["first_author_income_pct"] = (100 * corpus.fa_income.value_counts(normalize=True)).round(1).to_dict()
R["first_author_country_top3_pct"] = (100 * corpus.first_author_country.value_counts(normalize=True)
                                      ).head(3).round(1).to_dict()
R["first_author_known_pct"] = round(100 * (corpus.first_author_country.fillna("") != "").mean(), 1)
R["lmic_any_first_author_pct_of_classified"] = round(
    100 * corpus.fa_income.isin(["UMIC", "LMIC_lower", "LIC"]).sum()
    / corpus.fa_income.isin(["HIC", "UMIC", "LMIC_lower", "LIC"]).sum(), 1)


def collab(s):
    if not isinstance(s, str) or not s:
        return "Unknown"
    g = {income(c) for c in s.split("|")} - {"Unclassified"}
    hic, non = "HIC" in g, bool(g & {"UMIC", "LMIC_lower", "LIC"})
    return "HIC-nonHIC" if hic and non else "HIC only" if hic else "nonHIC only" if non else "Unknown"


mapped = corpus[corpus.is_mapped].copy()
mapped["collab"] = mapped.author_countries.map(collab)
WHO_NTDS = {"Dengue", "Rabies", "Trachoma", "Leprosy", "Chagas disease", "Leishmaniasis",
            "Schistosomiasis", "Lymphatic filariasis", "Onchocerciasis", "Intestinal nematode infections"}
ntd_paper = mapped.gbd_causes.map(lambda s: any(OUR_TO_GBD_NAME.get(c, c) in WHO_NTDS for c in s.split("|")))
nt = mapped.assign(ntd=ntd_paper).groupby("collab").agg(n=("ntd", "size"), ntd_pct=("ntd", "mean"))
nt["ntd_pct"] = (100 * nt.ntd_pct).round(2)
R["ntd_by_collab"] = nt.to_dict(orient="index")

# disease focus by first-author income group (fractional shares), HIC vs all non-HIC
foc = {}
for g in ["HIC", "UMIC", "LMIC_lower", "LIC"]:
    c = cause_counts(mapped[mapped.fa_income == g])
    foc[g] = c / c.sum()
foc = pd.DataFrame(foc).fillna(0)
nonhic = cause_counts(mapped[mapped.fa_income.isin(["UMIC", "LMIC_lower", "LIC"])])
foc["nonHIC"] = nonhic / nonhic.sum()
foc["diff_pp_nonHIC_minus_HIC"] = 100 * (foc.nonHIC - foc.HIC)
foc.to_csv(OUT / "disease_focus_by_income.csv", index_label="cause_name")
R["focus_largest_nonHIC_excess_pp"] = foc.diff_pp_nonHIC_minus_HIC.nlargest(5).round(1).to_dict()
R["n_mapped_by_fa_income"] = mapped.fa_income.value_counts().to_dict()

# ---- GBD Level 1 vs Rottingen et al. 2013, Table 4 (WHO ICTRP clinical trials) ----
# Source: Rottingen et al., Lancet 2013;382:1286-1307, Table 4 (p. 1303), row 'Proportion of all trials',
# disease-group columns. Denominator: 5% random sample (10 Aug 2012) of interventional, actively
# recruiting trials on the WHO ICTRP. Checked against the published PDF on 6 Dec 2026.
ROTT_TRIALS_PCT = {"Non-communicable diseases": 87.3,
                   "Communicable, maternal, neonatal, and nutritional diseases": 10.1,
                   "Injuries": 2.6}
l1 = rai.groupby("level1")[["pub_count", "dalys"]].sum()
l1["ai_pct"] = 100 * l1.pub_count / l1.pub_count.sum()
l1["daly_pct"] = 100 * l1.dalys / l1.dalys.sum()
l1["ai_ratio"] = l1.ai_pct / l1.daly_pct
l1["trials_pct_rottingen"] = l1.index.map(ROTT_TRIALS_PCT)
l1["trials_ratio"] = l1.trials_pct_rottingen / l1.daly_pct
R["level1"] = l1.drop(columns=["pub_count", "dalys"]).round(2).to_dict(orient="index")

(OUT / "core_results.json").write_text(json.dumps(R, indent=1, default=str))
print(json.dumps(R, indent=1, default=str))


# ---- author income group vs SDI burden profiles (appended v1.2) ----
def sdi_profile(loc):
    return load_gbd(ROOT / "data/gbd/gbd_2023_sdi_dalys_number.csv", loc)


profiles = {k: sdi_profile(v) for k, v in [("high_sdi", "High SDI"), ("middle_sdi", "Middle SDI"),
                                           ("low_sdi", "Low SDI")]}
mapped["fa_group"] = mapped.fa_income.replace({"LIC": "LIC_LMIC", "LMIC_lower": "LIC_LMIC"})
AG = {}
for g in ["HIC", "UMIC", "LIC_LMIC"]:
    c = cause_counts(mapped[mapped.fa_group == g]).reindex(rai.index, fill_value=0.0)
    AG[g] = {"n_papers": int((mapped.fa_group == g).sum())}
    for pn, pv in profiles.items():
        pv = pv.reindex(rai.index).fillna(0)
        r_ = spearmanr(c, pv)[0]
        bs = [spearmanr(c.values[s], pv.values[s])[0]
              for s in (RNG.choice(len(c), len(c)) for _ in range(2000))]
        AG[g][pn] = [round(r_, 3)] + [round(x, 3) for x in np.percentile(bs, [2.5, 97.5])]
R["author_group_vs_sdi_burden"] = AG
(OUT / "core_results.json").write_text(json.dumps(R, indent=1, default=str))
print(json.dumps(AG, indent=1))


# ---- robustness of the headline alignment (appended v1.2) ----
def load_measure(measure, year):
    g = pd.read_csv(ROOT / "data/gbd/gbd_2023_global_dalys_number.csv")
    g = g[g.measure_name.str.startswith(measure) & (g.metric_name == "Number") & (g.year == year)
          & (g.sex_name == "Both") & (g.age_name == "All ages")]
    return g.groupby("cause_name").val.sum()


def rho_of(pubs, burden):
    t = rai_table(pubs, burden)
    return round(spearmanr(t.pub_share, t.daly_share)[0], 3), int(len(t))


mp = corpus[corpus.is_mapped]
single = mp[mp.n_causes == 1]
SENS = {
    "primary (fractional, DALYs 2021)": rho_of(cause_counts(mp), glob_dalys),
    "excluding COVID-19": rho_of(cause_counts(mp).drop("COVID-19", errors="ignore"), glob_dalys),
    "pre-pandemic 2015-2019": rho_of(cause_counts(mp[mp.year <= 2019]), glob_dalys),
    "2020-2025": rho_of(cause_counts(mp[mp.year >= 2020]), glob_dalys),
    "whole counts": rho_of(cause_counts(mp, fractional=False), glob_dalys),
    "single-cause papers only": rho_of(cause_counts(single), glob_dalys),
    "deaths (2021) instead of DALYs": rho_of(cause_counts(mp), load_measure("Deaths", 2021)),
    "DALYs 2022": rho_of(cause_counts(mp), load_measure("DALYs", 2022)),
    "DALYs 2023": rho_of(cause_counts(mp), load_measure("DALYs", 2023)),
}
from scipy.stats import kendalltau as _kt, pearsonr as _pr  # noqa: E402
SENS["Kendall tau"] = (round(_kt(rai.pub_share, rai.daly_share)[0], 3), int(len(rai)))
SENS["Pearson r on log10 shares"] = (round(_pr(np.log10(rai.pub_share), np.log10(rai.daly_share))[0], 3), int(len(rai)))
R["sensitivity_alignment"] = SENS
(OUT / "core_results.json").write_text(json.dumps(R, indent=1, default=str))
print(json.dumps(SENS, indent=1))


# ---- imaging intensity by cause and selected trajectories (appended v1.2) ----
corpus["imaging"] = corpus.title.apply(classify_modality).apply(lambda x: "Medical imaging" in x)
mpi = corpus[corpus.is_mapped].copy()
mpi["causes"] = mpi.gbd_causes.str.split("|").apply(lambda l: {OUR_TO_GBD_NAME.get(x, x) for x in l if x})
img = pd.Series({c: mpi[mpi.causes.apply(lambda s: c in s)].imaging.mean() for c in rai.index})
R["imaging_pct_mapped"] = round(100 * mpi.imaging.mean(), 1)
R["imaging_pct_by_cause"] = (100 * img[["Brain and central nervous system cancer", "Breast cancer",
                                        "Blindness and vision loss", "Malignant skin melanoma",
                                        "Ischemic heart disease", "Chronic kidney disease",
                                        "Road injuries", "Diarrheal diseases"]]).round(1).to_dict()
rr = spearmanr(img, np.log(rai.rai))
R["rho_imaging_share_log_rai"] = [round(rr[0], 3), float(rr[1])]


def rai_in_year(y):
    c = cause_counts(mpi[mpi.year == y]).reindex(rai.index, fill_value=0.0)
    return (c / c.sum()) / (rai.dalys / rai.dalys.sum())


r15, r25 = rai_in_year(2015), rai_in_year(2025)
R["rai_trajectory_2015_2025"] = {c: [round(r15[c], 2), round(r25[c], 2)] for c in
                                 ["Malignant skin melanoma", "Ischemic heart disease", "Road injuries"]}
(OUT / "core_results.json").write_text(json.dumps(R, indent=1, default=str))
print(R["imaging_pct_by_cause"], R["rho_imaging_share_log_rai"], R["rai_trajectory_2015_2025"])
