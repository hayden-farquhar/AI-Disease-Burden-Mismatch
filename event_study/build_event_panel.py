"""Build the cause-by-year panel for the registered event study.

Run only after the registration is locked. Inputs: the frozen mapped corpus (OpenAlex,
harvested April 2026), the comparator counts (OpenAlex, 20 November 2026), and
event_releases.csv. Output: event_panel.csv with one row per included cause and year.

With --simulate, the outcomes are replaced by Gaussian noise (seed 1) so the analysis code
can be tested before lock without touching any outcome value.
"""
import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from src.collect.gbd_name_mapping import OUR_TO_GBD_NAME  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--simulate", action="store_true")
args = ap.parse_args()

ev = pd.read_csv(HERE / "event_releases.csv")
ev = ev[ev.group.isin(["treated", "never_treated"])]
years = range(2015, 2026)
grid = pd.MultiIndex.from_product([ev.cause_name, years], names=["cause", "year"]).to_frame(index=False)

if args.simulate:
    rng = np.random.default_rng(1)
    grid["frac"], grid["whole"] = rng.gamma(2, 20, len(grid)), rng.poisson(40, len(grid))
    grid["total_frac"] = grid["total_whole"] = 5000.0
    grid["comp_ai"], grid["comp_all"] = rng.poisson(30, len(grid)), rng.poisson(3000, len(grid))
else:
    m = pd.read_parquet(ROOT / "data/openalex/medical_ai_2015_2025_mapped.parquet",
                        columns=["year", "gbd_causes", "fractional_weight", "is_mapped"])
    m = m[m.is_mapped]
    frac, whole = defaultdict(float), defaultdict(float)
    for y, cs, w in zip(m.year, m.gbd_causes, m.fractional_weight):
        for c in {OUR_TO_GBD_NAME.get(x, x) for x in cs.split("|") if x}:
            frac[(c, y)] += w
            whole[(c, y)] += 1
    grid["frac"] = [frac.get((c, y), 0.0) for c, y in zip(grid.cause, grid.year)]
    grid["whole"] = [whole.get((c, y), 0.0) for c, y in zip(grid.cause, grid.year)]
    tf = m.groupby("year").fractional_weight.sum()
    tw = m.groupby("year").size()
    grid["total_frac"] = grid.year.map(tf)
    grid["total_whole"] = grid.year.map(tw)
    comp = pd.read_csv(ROOT / "data/analysis/v12/comparator/comparator_by_cause_year.csv")
    comp = comp.rename(columns={"ai": "comp_ai", "all": "comp_all"})[["cause", "year", "comp_ai", "comp_all"]]
    grid = grid.merge(comp, on=["cause", "year"], how="left").fillna({"comp_ai": 0, "comp_all": 0})

grid["y_primary"] = np.log((grid.frac + 0.5) / grid.total_frac)
grid["y_whole"] = np.log((grid.whole + 0.5) / grid.total_whole)
grid["y_offset1"] = np.log((grid.frac + 1) / grid.total_frac)
grid["y_h2"] = np.log((grid.comp_ai + 0.5) / (grid.comp_all + 0.5))
grid = grid.merge(ev[["cause_name", "group", "treatment_year", "date_uncertain_tcga", "borderline_only"]],
                  left_on="cause", right_on="cause_name").drop(columns="cause_name")
out = HERE / ("event_panel_SIMULATED.csv" if args.simulate else "event_panel.csv")
grid.to_csv(out, index=False)
print(f"wrote {out} ({grid.cause.nunique()} causes x {len(years)} years)")
