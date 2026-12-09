# Medical AI research and global disease burden: replication code and data

Code and data for:

> Farquhar, H. Medical artificial intelligence research is concentrated on high-income disease burden and on diseases with public datasets: implications for research priority-setting. Preprint: https://doi.org/10.5281/zenodo.19534429

Hayden Farquhar, Independent Researcher, Finley, NSW, Australia. ORCID [0009-0002-6226-440X](https://orcid.org/0009-0002-6226-440X)

## Overview

The study maps 197,844 medical AI journal articles (OpenAlex, 2015–2025) to 115 Global Burden of Disease (GBD) 2023 Level 3 causes. It compares each cause's share of AI papers with its share of global disability-adjusted life years (the Research Attention Index, RAI), and asks four further questions:

- how alignment differs between high- and low-SDI burden;
- whether AI research differs from non-AI medical research on identical disease queries;
- which disease characteristics predict AI attention (public benchmark datasets, FDA-authorised AI devices, population screening);
- whether attention rose after a first public dataset was released (an exploratory staggered event study).

This repository holds every script and every input needed to recompute the numbers, tables and figures in the paper and its supplementary material. The only exception is the GBD downloads, which must be obtained from IHME (see below).

Version 1.0.0 of this repository accompanied an earlier version of the paper. Version 1.2.0 contains the current analysis:

- a revised disease dictionary with development and hold-out validation;
- a like-for-like AI versus non-AI comparator;
- sourced covariates;
- the event study.

## Data sources

| Source | Access | Included here |
|---|---|---|
| [OpenAlex](https://openalex.org) works API | Open (CC0) | Mapped corpus (`data/openalex/`), comparator API responses (`data/analysis/v12/comparator/openalex_counts.jsonl`) |
| [GBD 2023 Results tool](https://vizhub.healthdata.org/gbd-results/) (IHME) | Free registration | No: download as described below |
| [GBD 2023 Socio-demographic Index](https://ghdx.healthdata.org/record/gbd-2023-socio-demographic-index-sdi) (doi:10.6069/BCX2-VV69) | Free registration | Not needed; SDI quintile burden comes from the Results tool |
| [FDA AI-enabled medical devices list](https://www.fda.gov/medical-devices/software-medical-device-samd/artificial-intelligence-enabled-medical-devices) | Open (US Government work) | Yes, downloaded 20 Nov 2026 (`data/external/`) |
| World Bank country income classification, FY2027 ([CLASS](https://datahelpdesk.worldbank.org/knowledgebase/articles/906519)) | Open | Yes (`data/external/WB_CLASS_2026-11-20.xlsx`) |
| ISO 3166 country list ([lukes/ISO-3166-Countries-with-Regional-Codes](https://github.com/lukes/ISO-3166-Countries-with-Regional-Codes), `all/all.csv`) | Open; see the source repository for terms | Yes (`data/external/iso3166_all_2026-11-20.csv`) |
| Screening recommendations (USPSTF A/B, UK NSC, WHO) | Open | Coded file plus source notes (`data/external/screening_coding.csv`, `covariate_sources_note.md`) |
| Public benchmark dataset catalogue | Compiled for this study | Yes (`data/external/dataset_catalogue.csv`, method in `dataset_method_note.md`) |

### GBD downloads (required)

GBD data are not redistributed here, in line with the IHME terms of use. From the [GBD Results tool](https://vizhub.healthdata.org/gbd-results/) (GBD 2023), select:

- Measure: DALYs and Deaths
- Metric: Number
- Cause: all Level 3 causes
- Age: All ages
- Sex: Both
- Year: 2021, 2022 and 2023

Download twice:

1. Location = Global. Save as `data/gbd/gbd_2023_global_dalys_number.csv`.
2. Location = the five SDI quintiles (Low, Low-middle, Middle, High-middle, High SDI). Save as `data/gbd/gbd_2023_sdi_dalys_number.csv`.

The primary analysis uses 2021 DALYs. Deaths and 2022–2023 DALYs are used only in sensitivity analyses. Keep the tool's default column layout; the scripts filter on `measure_name`, `metric_name`, `location_name`, `cause_name` and `year`.

## Requirements

- Python 3.10 or later (tested with 3.14). Install with `pip install -r requirements.txt`.
- R 4.3 or later (tested with 4.6.1) for the event study, with `data.table`, `fixest` and `HonestDiD` (tested versions are in `event_study/event_study_results/sessionInfo.txt`).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
Rscript -e 'install.packages(c("data.table", "fixest", "HonestDiD"))'
```

## Reproduction

With the two GBD files in place, run from the repository root:

```bash
bash run_all.sh
```

The steps are:

| Step | Command | Output |
|---|---|---|
| 0 (optional) | `python -m src.collect.build_corpus` | Re-harvests and re-maps the corpus. About 2–3 hours; OpenAlex changes over time, so a fresh harvest will differ slightly. `--map-only` re-maps an existing harvest. |
| 0 (optional) | `OPENALEX_API_KEY=... python src/analyse/v12_comparator.py` | Comparator counts. Reuses the included API responses, so no requests are sent unless the dictionary changes. |
| 1 | `python src/analyse/v12_core.py` | RAI, alignment, concentration, SDI gradient, trends, methods and modality, citations, author income groups (`data/analysis/v12/core/`) |
| 2 | `python src/analyse/v12_comparator_totals.py` | AI vs non-AI alignment and concentration (`comparator/comparator_totals_*`) |
| 3 | `python src/analyse/v12_gini_subsample.py` | Count-size check: non-AI counts thinned to the AI total (`comparator/gini_subsample_results.json`) |
| 4 | `python src/analyse/v12_sdi_gradient_comparator.py` | SDI gradient, AI vs non-AI (`comparator/sdi_gradient_comparator.json`) |
| 5 | `python src/analyse/v12_regression.py` | Determinants models and scenarios (`data/analysis/v12/regression/`) |
| 6 | `python event_study/build_event_panel.py` | Event-study panel (`event_study/event_panel.csv`) |
| 7 | `Rscript event_study_analysis.R event_panel.csv event_study_results` (run inside `event_study/`) | Event-study estimates (`event_study/event_study_results/`) |
| 8 | `python data/validation/holdout/holdout_error_bound.py` | Hold-out misclassification bound |
| 9 | `python src/visualise/v12_figures.py` | Figures 1–4 and S1–S5 (`outputs/figures/`) |

Steps 1–9 take about two minutes on a laptop. With the GBD downloads described above, every file under `data/analysis/v12/` and `event_study/event_study_results/` regenerates byte-for-byte from the included inputs. Figure files differ only in embedded metadata.

## Mapping validation

`data/validation/` holds both validation rounds of the disease mapper.

- `development/` is the first round: 250 mapped and 250 unmapped titles (seed 20261120), plus a 200-title sample for checking the AI filter. Reference codes were assigned from the title alone, blind to the mapper's output, by an AI model (Claude, Anthropic), and every disagreement was adjudicated by the author. Files:
  - samples and keys;
  - the model's reference codes (`claude_codes_batch*.txt`);
  - the completed adjudication worksheet;
  - scoring scripts and summaries.

  This round led to the dictionary revision. `legacy_v1.0.0_gbd_name_mapping.py` is the pre-revision name mapping (as released in v1.0.0), which is used to score the original mapper.

  `disagreements_for_author_review.csv` is the historical input to the adjudication and was produced with the original mapper. Re-running the scorer with the revised mapper changes that file but not the summary. Set-valued columns print in arbitrary order between runs.
- `holdout/` is a fresh hold-out sample of 200 mapped and 200 unmapped titles, drawn after the dictionary was frozen and coded in the same way. It contains:
  - the protocol and coding rules;
  - reference codes;
  - the completed adjudication worksheet;
  - the misclassification bound used in the paper.

## Event study

`event_study/` contains the analysis plan's companion files:

- dataset catalogue and method note;
- treated releases;
- data-access verification;
- amendment log, which lists deviations;
- the panel builder;
- the R analysis;
- results.

`frozen_plan_sha256_2026-11-20.txt` records SHA-256 hashes of the plan and code taken before the analysis was run. The plan document is not included, and the analysis is reported as exploratory. The `event_panel_SIMULATED.csv` file was used to test the code before the real panel was built.

## Repository structure

```
src/collect/        OpenAlex harvest, disease dictionary and mapper, corpus builder
src/analyse/        v1.2 analysis scripts (v12_*.py) and title classifiers
src/visualise/      figure script
data/openalex/      mapped corpus (197,844 articles)
data/gbd/           place GBD downloads here (citation text included)
data/external/      covariate sources, catalogues and coding scripts
data/analysis/v12/  analysis outputs (core, comparator, regression)
data/validation/    mapping validation (development and hold-out)
event_study/        exploratory event study
outputs/figures/    Figures 1-4 and S1-S5 (PDF and PNG)
```

Variable definitions are in `data_dictionary.md`.

## Citation

Please cite the paper (preprint: https://doi.org/10.5281/zenodo.19534429) and this software (https://doi.org/10.5281/zenodo.19534200). Citation metadata is in `CITATION.cff`.

## Licence

Code is released under the MIT License. Data compiled for this study and the documentation are released under CC BY 4.0 (see `LICENSE`). Third-party files in `data/external/` remain under their providers' terms.
