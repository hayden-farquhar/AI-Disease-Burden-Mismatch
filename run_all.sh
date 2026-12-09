#!/usr/bin/env bash
# Reproduce every analysis output and figure from the included inputs plus the two GBD downloads.
set -euo pipefail
cd "$(dirname "$0")"
for f in data/gbd/gbd_2023_global_dalys_number.csv data/gbd/gbd_2023_sdi_dalys_number.csv; do
  [ -f "$f" ] || { echo "Missing $f: see README (GBD downloads)"; exit 1; }
done
python src/analyse/v12_core.py
python src/analyse/v12_comparator_totals.py
python src/analyse/v12_gini_subsample.py
python src/analyse/v12_sdi_gradient_comparator.py
python src/analyse/v12_regression.py
python event_study/build_event_panel.py
(cd event_study && Rscript event_study_analysis.R event_panel.csv event_study_results)
python data/validation/holdout/holdout_error_bound.py
python src/visualise/v12_figures.py
echo "Done."
