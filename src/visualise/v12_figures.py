"""v1.2 figures (Tier 1: SciencePlots 'science'+'nature'+'no-latex', Okabe-Ito palette).

Main: Fig 1 attention vs burden; Fig 2 RAI extremes (causes >= 1 million DALYs);
Fig 3 AI vs non-AI research RAI (like-for-like comparator); Fig 4 exploratory event study.
Supplementary: S1 SDI gradient; S2 yearly alignment and concentration; S3 regression
coefficients; S4 scenarios; S5 author income groups vs SDI burden profiles.
Run from the project root; figures are written to outputs/figures/.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import scienceplots  # noqa: E402,F401

plt.style.use(["science", "nature", "no-latex"])
plt.rcParams.update({"font.size": 7, "axes.labelsize": 7, "legend.fontsize": 6, "pdf.fonttype": 42})
OI = {"blue": "#0072B2", "vermil": "#D55E00", "green": "#009E73", "orange": "#E69F00",
      "sky": "#56B4E9", "purple": "#CC79A7", "grey": "#999999", "black": "#000000"}
L1 = {"Non-communicable diseases": ("Non-communicable", OI["blue"]),
      "Communicable, maternal, neonatal, and nutritional diseases": ("Communicable, maternal, neonatal, nutritional", OI["vermil"]),
      "Injuries": ("Injuries", OI["green"])}
SHORT = {"Malignant skin melanoma": "Melanoma", "Brain and central nervous system cancer": "Brain/CNS cancer",
         "Tracheal, bronchus, and lung cancer": "Lung cancer", "Alzheimer's disease and other dementias": "Dementia",
         "Blindness and vision loss": "Vision loss", "Ischemic heart disease": "Ischaemic heart disease",
         "Chronic obstructive pulmonary disease": "COPD", "Inflammatory bowel disease": "IBD",
         "Lower respiratory infections": "Lower respiratory infections", "Diarrheal diseases": "Diarrhoeal diseases",
         "Dietary iron deficiency": "Iron deficiency", "Colon and rectum cancer": "Colorectal cancer",
         "Other cardiovascular and circulatory diseases": "Other cardiovascular",
         "Endocrine, metabolic, blood, and immune disorders": "Endocrine/metabolic/blood/immune",
         "Age-related and other hearing loss": "Hearing loss", "Typhoid and paratyphoid": "Typhoid/paratyphoid",
         "Idiopathic developmental intellectual disability": "Intellectual disability",
         "Atrial fibrillation and flutter": "Atrial fibrillation", "Sexually transmitted infections excluding HIV": "STIs (excl. HIV)"}
W1, W2 = 3.5, 7.2  # single and double column widths (inches)

A = ROOT / "data/analysis/v12"
rai = pd.read_csv(A / "core/rai_115.csv", index_col="cause_name")
core = json.loads((A / "core/core_results.json").read_text())
comp = pd.read_csv(A / "comparator/comparator_totals_115.csv", index_col="cause_name")
reg = json.loads((A / "regression/regression_results.json").read_text())
scen = pd.read_csv(A / "regression/scenarios_115.csv")
yr = pd.read_csv(A / "core/yearly_alignment.csv")
ev = pd.read_csv(ROOT / "event_study/event_study_results/H1_event_coefficients.csv")
OUTD = ROOT / "outputs/figures"
OUTD.mkdir(parents=True, exist_ok=True)
os.chdir(OUTD)  # save with relative filenames only
short = lambda c: SHORT.get(c, c)


def save(fig, name):
    fig.savefig(f"{name}.pdf")
    fig.savefig(f"{name}.png", dpi=300)
    plt.close(fig)


# ---- Figure 1 ----
fig, ax = plt.subplots(figsize=(W2, 4.2))
for lv, (lab, col) in L1.items():
    d = rai[rai.level1 == lv]
    ax.scatter(np.log10(d.dalys), np.log10(d.pub_count + 1), s=6 + 60 * np.sqrt(d.pub_count / rai.pub_count.max()),
               c=col, alpha=0.75, edgecolors="white", linewidths=0.3, label=lab)
x = np.linspace(np.log10(rai.dalys.min()), np.log10(rai.dalys.max()), 10)
k = np.log10(rai.pub_count.sum() / rai.dalys.sum())
ax.plot(x, x + k, ls="--", c=OI["grey"], lw=0.7, label="Proportional to burden")
lab = ["Malignant skin melanoma", "Breast cancer", "Brain and central nervous system cancer", "COVID-19",
       "Ischemic heart disease", "Stroke", "Road injuries", "Diarrheal diseases", "Neonatal disorders",
       "Tuberculosis", "Malaria", "Depressive disorders", "Anxiety disorders", "Low back pain", "HIV/AIDS",
       "Blindness and vision loss", "Diabetes mellitus"]
OFF = {"Road injuries": (6, 7), "Diarrheal diseases": (-62, 4), "Tuberculosis": (6, -9),
       "Depressive disorders": (4, 4), "Malaria": (4, -8), "HIV/AIDS": (-36, 2), "Anxiety disorders": (5, -9),
       "Blindness and vision loss": (-48, 5), "Ischemic heart disease": (-40, 14), "Stroke": (8, -14),
       "COVID-19": (-30, 5), "Diabetes mellitus": (-62, 4), "Neonatal disorders": (-10, 8)}
for c in lab:
    r = rai.loc[c]
    xy = (np.log10(r.dalys), np.log10(r.pub_count + 1))
    ax.annotate(short(c), xy, xytext=OFF.get(c, (3, 2)), textcoords="offset points", fontsize=5.5,
                arrowprops=dict(arrowstyle="-", lw=0.3, color=OI["grey"]) if c in OFF else None)
ax.set_xlabel("Global burden, log$_{10}$ DALYs (2021, GBD 2023)")
ax.set_ylabel("Medical AI publications 2015–2025, log$_{10}$(n + 1)")
ax.legend(loc="lower right", frameon=False)
save(fig, "Figure_1")

# ---- Figure 2 ----
big = rai[rai.dalys >= 1e6]
top, bot = big.head(15), big.tail(15).iloc[::-1]
fig, axs = plt.subplots(1, 2, figsize=(W2, 3.6))
for ax, d, title in [(axs[0], top, "Highest RAI"), (axs[1], bot, "Lowest RAI")]:
    y = np.arange(len(d))[::-1]
    ax.barh(y, np.log2(d.rai), color=[L1[lv][1] for lv in d.level1], height=0.7)
    ax.set_yticks(y, [short(c) for c in d.index])
    ax.axvline(0, c="black", lw=0.5)
    ax.set_xlabel("log$_2$ Research Attention Index")
    ax.set_title(title, fontsize=7)
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, c in L1.values()]
fig.legend(handles, [l for l, _ in L1.values()], loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.02))
fig.tight_layout(rect=(0, 0.05, 1, 1))
save(fig, "Figure_2")

# ---- Figure 3 ----
fig, ax = plt.subplots(figsize=(W1, 3.3))
for lv, (lab_, col) in L1.items():
    d = comp.join(rai.level1)[lambda t: t.level1 == lv]
    ax.scatter(np.log2(d.non_ai_rai), np.log2(d.ai_rai), s=8, c=col, alpha=0.8, edgecolors="white", linewidths=0.3, label=lab_)
lim = (-9, 7)
ax.plot(lim, lim, ls="--", c=OI["grey"], lw=0.6)
ax.axhline(0, c=OI["grey"], lw=0.3); ax.axvline(0, c=OI["grey"], lw=0.3)
ratio = (comp.ai_rai / comp.non_ai_rai)
for c in dict.fromkeys(list(ratio.nlargest(4).index) + list(ratio[comp.ai > 0].nsmallest(3).index)
                       + ["Malignant skin melanoma", "Road injuries", "HIV/AIDS", "Conduct disorder"]):
    ax.annotate(short(c), (np.log2(comp.loc[c, "non_ai_rai"]), np.log2(comp.loc[c, "ai_rai"])),
                xytext={"HIV/AIDS": (-34, 4), "Endocarditis": (3, -7), "Brain and central nervous system cancer": (-46, 3)}.get(c, (2, 2)),
                textcoords="offset points", fontsize=5)
ax.set_xlim(lim); ax.set_ylim(lim)
ax.set_xlabel("Non-AI medical research, log$_2$ RAI")
ax.set_ylabel("AI medical research, log$_2$ RAI")
ax.legend(loc="upper left", frameon=False, fontsize=5)
save(fig, "Figure_3")

# ---- Figure 4 (exploratory event study) ----
e = ev.assign(t=ev.term.str.replace("year::", "").astype(int))
e = pd.concat([e, pd.DataFrame({"t": [-1], "Estimate": [0.0], "Std. Error": [0.0]})]).sort_values("t")
fig, ax = plt.subplots(figsize=(W1, 2.4))
ax.errorbar(e.t, e.Estimate, yerr=1.96 * e["Std. Error"], fmt="o", ms=3, c=OI["blue"], capsize=2, lw=0.8)
ax.axhline(0, ls="--", c=OI["grey"], lw=0.6); ax.axvline(-0.5, ls=":", c=OI["grey"], lw=0.6)
ax.set_xticks(range(-4, 6), ["≤−4"] + [str(i).replace("-", "−") for i in range(-3, 5)] + ["≥5"])
ax.set_xlabel("Years relative to first public dataset release")
ax.set_ylabel("Change in log share of AI papers")
save(fig, "Figure_4")

# ---- S1 SDI gradient ----
sdi = pd.read_csv(ROOT / "data/gbd/gbd_2023_sdi_dalys_number.csv")
sdi = sdi[(sdi.measure_name.str.startswith("DALYs")) & (sdi.metric_name == "Number") & (sdi.year == 2021)
          & (sdi.sex_name == "Both") & (sdi.age_name == "All ages")]
fig, axs = plt.subplots(1, 2, figsize=(W2, 3.0), sharey=True)
for ax, loc, key in [(axs[0], "High SDI", "rho_high_sdi"), (axs[1], "Low SDI", "rho_low_sdi")]:
    b = sdi[sdi.location_name == loc].groupby("cause_name").val.sum().reindex(rai.index).fillna(0)
    ax.scatter(np.log10(b + 1), np.log10(rai.pub_count + 1), s=5, c=OI["blue"], alpha=0.7)
    ax.set_xlabel(f"{loc} burden, log$_{{10}}$(DALYs + 1)")
    ax.text(0.03, 0.95, f"Spearman ρ = {core[key]:.3f}", transform=ax.transAxes, va="top", fontsize=6)
axs[0].set_ylabel("AI publications, log$_{10}$(n + 1)")
save(fig, "Figure_S1")

# ---- S2 yearly alignment ----
fig, ax1 = plt.subplots(figsize=(W1, 2.4))
ax1.plot(yr.year, yr.rho, "o-", c=OI["blue"], ms=3, lw=0.8, label="Spearman ρ (left)")
ax1.set_ylabel("Spearman ρ, AI papers vs DALYs"); ax1.set_xlabel("Publication year")
ax2 = ax1.twinx(); ax2.plot(yr.year, yr.gini, "s--", c=OI["vermil"], ms=3, lw=0.8, label="Gini (right)")
ax2.set_ylabel("Gini coefficient")
h = ax1.get_legend_handles_labels(); g = ax2.get_legend_handles_labels()
ax1.legend(h[0] + g[0], h[1] + g[1], loc="lower right", frameon=False)
save(fig, "Figure_S2")

# ---- S3 regression coefficients ----
NAMES = {"log_dalys": "Disease burden (log$_{10}$ DALYs)", "has_dataset": "Public benchmark dataset",
         "hic_share": "High-SDI share of burden", "has_screening": "Population screening recommendation",
         "has_fda": "FDA-authorised AI device (by 2023)", "log_comm": "Research community size (log$_{10}$)"}
fig, ax = plt.subplots(figsize=(W1, 2.6))
for j, (m, col, lab_) in enumerate([("M1_log_ai_6pred", OI["blue"], "AI publications (M1)"),
                                     ("M2_ai_excess_5pred", OI["vermil"], "AI excess over non-AI (M2)")]):
    cf = reg[m]["coef"]
    keys = [k for k in NAMES if k in cf]
    y = np.array([list(NAMES).index(k) for k in keys])[::-1] if False else np.array([5 - list(NAMES).index(k) for k in keys])
    ax.errorbar([cf[k]["b"] for k in keys], y + (0.15 if j else -0.15),
                xerr=[[cf[k]["b"] - cf[k]["lo"] for k in keys], [cf[k]["hi"] - cf[k]["b"] for k in keys]],
                fmt="o", ms=3, c=col, capsize=1.5, lw=0.8, label=lab_)
ax.set_yticks([5 - i for i in range(6)], list(NAMES.values()))
ax.axvline(0, ls="--", c=OI["grey"], lw=0.6)
ax.set_xlabel("Coefficient (log$_{10}$ units), 95% CI (HC3)")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, frameon=False, fontsize=5)
save(fig, "Figure_S3")

# ---- S4 scenarios ----
fig, ax = plt.subplots(figsize=(W1, 2.6))
cols = [OI["black"], OI["blue"], OI["vermil"], OI["green"], OI["orange"], OI["purple"]]
for s_, col in zip(scen.scenario.unique(), cols):
    d = scen[scen.scenario == s_]
    ax.plot(d.ai_pct, d.rho, "o-", ms=2.5, lw=0.8, c=col, label=s_)
ax.axhline(reg["scenario_baseline_rho_general"], ls="--", c=OI["grey"], lw=0.6)
ax.axvline(2, ls=":", c=OI["grey"], lw=0.6)
ax.set_xlabel("AI share of all medical publications (%)")
ax.set_ylabel("Combined alignment with burden (Spearman ρ)")
ax.legend(frameon=False, fontsize=5, loc="upper left")
save(fig, "Figure_S4")

# ---- S5 author income groups ----
ag = core["author_group_vs_sdi_burden"]
fig, ax = plt.subplots(figsize=(W1, 2.4))
groups = [("HIC", "High-income"), ("UMIC", "Upper-middle-income"), ("LIC_LMIC", "Low/lower-middle-income")]
for j, (pk, plab, col) in enumerate([("high_sdi", "High-SDI burden", OI["blue"]), ("middle_sdi", "Middle-SDI burden", OI["orange"]),
                                     ("low_sdi", "Low-SDI burden", OI["vermil"])]):
    v = [ag[g][pk] for g, _ in groups]
    xs = np.arange(3) + (j - 1) * 0.22
    ax.errorbar(xs, [x[0] for x in v], yerr=[[x[0] - x[1] for x in v], [x[2] - x[0] for x in v]], fmt="o", ms=3,
                c=col, capsize=1.5, lw=0.8, label=plab)
ax.set_xticks(range(3), [l for _, l in groups])
ax.set_xlabel("First-author country income group (World Bank)")
ax.set_ylabel("Spearman ρ with burden profile")
ax.set_ylim(-0.05, 0.95)
ax.legend(frameon=False, fontsize=5, loc="upper center", ncol=3)
save(fig, "Figure_S5")
print("figures written to", OUTD.relative_to(ROOT))
