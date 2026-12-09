# Data dictionary

The unit is a GBD 2023 Level 3 cause unless stated otherwise. `cause_name` and `cause` always hold the official GBD 2023 cause name. DALYs are global, all ages, both sexes, 2021, as a count. Publication years run from 2015 to 2025.

## data/openalex/medical_ai_2015_2025_mapped.parquet (one row per article; 197,844 rows)

| Variable | Type | Description |
|---|---|---|
| openalex_id | string | OpenAlex work URL |
| doi | string | DOI, if recorded |
| title | string | Article title (used for mapping and the method and modality classifiers) |
| year | int | Publication year |
| journal | string | Source display name |
| cited_by_count | int | OpenAlex citation count at harvest (April 2026) |
| is_oa | bool | Open-access flag |
| first_author_country | string | ISO 3166-1 alpha-2 code of the first author's first institution that has a country code, if any |
| author_countries | string | Pipe-separated alpha-2 codes of all authors' institutions |
| n_authors | int | Number of authors |
| gbd_causes | string | Pipe-separated causes assigned by the mapper. These are dictionary names; map them to GBD names with `OUR_TO_GBD_NAME` in `src/collect/gbd_name_mapping.py`. |
| n_causes | int | Number of assigned causes |
| fractional_weight | float | 1 / n_causes (0 if unmapped); each article contributes one unit in total |
| is_mapped | bool | At least one cause assigned |
| primary_cause | string | First assigned cause |

## data/analysis/v12/core/

| File | Variables |
|---|---|
| rai_115.csv | `pub_count`: fractional AI article count. `dalys`. `pub_share`, `daly_share`: shares of the 115-cause totals. `rai` = pub_share / daly_share (Research Attention Index). `level1`: GBD Level 1 group. |
| yearly_alignment.csv | `year`. `rho`: Spearman correlation of publications with DALYs. `gini`: Gini coefficient of publications. `n_causes_nonzero`: causes with at least one article. `n`: causes. |
| method_by_year.csv | Percentage of articles per year by primary AI method (title classifier) |
| disease_focus_by_income.csv | Share (proportion, 0–1) of each first-author income group's fractional output per cause. Groups: `HIC` high, `UMIC` upper-middle, `LMIC_lower` lower-middle, `LIC` low income (World Bank FY2027); `nonHIC` = UMIC + LMIC_lower + LIC. `diff_pp_nonHIC_minus_HIC` is the difference in percentage points. |
| core_results.json | All scalar results reported in the text: corpus counts, alignment, concentration, extremes, SDI gradient with bootstrap CI, trends, methods and modality, citations, author income groups, sensitivity analyses |

## data/analysis/v12/comparator/

| File | Variables |
|---|---|
| openalex_counts.jsonl | Raw OpenAlex group-by responses. `cause`; `arm` (`all`, `ai`, `llm`); `query` (OpenAlex title search); `by_year` (counts); `retrieved` (date) |
| comparator_by_cause_year.csv | Whole counts per cause and year for identical disease queries: `all`, `ai` (with an AI-term restriction), `llm` (with a large-language-model term restriction), `non_ai` = all − ai. The row `__all_medicine__` holds the all-medicine AI totals. |
| comparator_totals_115.csv | 2015–2025 totals of the above, plus `dalys`. `ai_share` and `non_ai_share` use (count + 0.5) / sum(count + 0.5). `ai_rai`, `non_ai_rai` = share / DALY share. `ai_fraction` = ai / all. |
| comparator_totals_results.json | AI vs non-AI alignment, concentration and paired tests |
| gini_subsample_results.json | Count-size check: Gini and median absolute log RAI for non-AI counts thinned to the AI total (2,000 multivariate hypergeometric draws, seed 20261210) |
| sdi_gradient_comparator.json | High- minus low-SDI alignment gradient for AI and non-AI research, with a paired bootstrap of the difference |

## data/analysis/v12/regression/

| File | Variables |
|---|---|
| regression_data_115.csv | `pub_count`, `dalys`, `ai`, `non_ai` as above. `has_dataset` (0/1) and `n_datasets`: public benchmark datasets released by 2023. `n_devices_cleared_by_2023`: FDA AI-enabled devices. `has_fda` = n_devices_cleared_by_2023 > 0. `has_screening` (0/1). `hi_dalys`: high-SDI DALYs. `hic_share` = hi_dalys / dalys. `log_ai` = log10(pub_count + 1). `log_dalys` = log10(dalys). `log_comm` = log10(non_ai + 1), the size of the research community. `ai_excess` = log10((ai + 0.5) / (non_ai + 0.5)). |
| regression_results.json | Coefficients with HC3 95% CIs and p-values, R², adjusted R², VIFs and sensitivity models (M1: log_ai; M2: ai_excess) |
| scenarios_115.csv | `ai_pct`: AI share of medical publications. `scenario`. `rho`: combined research–burden alignment. |

## data/external/

| File | Variables |
|---|---|
| dataset_catalogue.csv | One row per qualifying public dataset: `cause_name`, `dataset_name`, `modality`, `first_release_year`, `access`, `n_samples`, `source_url`, `descriptor_doi`, `verification_note`. Inclusion rules are in `dataset_method_note.md`. |
| dataset_cause_summary.csv | `has_dataset`, `n_datasets`, `earliest_release_year` per cause |
| fda_ai_devices_mapped.csv | The FDA list columns plus `product_code_name`, `summary_extract_status`, `mapped_causes` (pipe-separated) and `mapping_basis`. Built by `map_fda_devices.py` from the downloaded list and summary extracts. |
| fda_cause_counts.csv | `n_devices_total`, `n_devices_cleared_by_2023`, `earliest_decision_date` per cause |
| screening_coding.csv | `has_screening` (0/1), `sources`, `urls`, `note` (BORDERLINE flags). Built by `build_screening_coding.py`; sources are in `covariate_sources_note.md`. |
| event_study_releases.csv | First qualifying dataset per cause, with `release_date` and verification |
| WB_CLASS_2026-11-20.xlsx | World Bank income classification, FY2027 |
| iso3166_all_2026-11-20.csv | ISO 3166 country codes and regions |

## event_study/

| File | Variables |
|---|---|
| event_releases.csv | `group` (`treated`, `never_treated`, `excluded`). `reason` for exclusion. `treatment_year`. `first_dataset`, `first_dataset_doi`, `first_dataset_url`. `date_uncertain_tcga`, `borderline_only` (sensitivity flags). |
| event_panel.csv | One row per cause and year. `frac` and `whole`: fractional and whole AI article counts. `total_frac` and `total_whole`: corpus totals for the year. `comp_ai` and `comp_all`: comparator counts. Outcomes: `y_primary` = log((frac + 0.5) / total_frac); `y_whole` (whole counts); `y_offset1` (+1 offset); `y_h2` = log((comp_ai + 0.5) / (comp_all + 0.5)), the AI share within the disease's literature. The release fields above are also included. |
| event_study_results/ | `H1_event_coefficients.csv` (Sun and Abraham event-time coefficients), `H1_att.csv` and `H2_att.csv` (average effect in years 0–3), `pretrend.csv`, `mde.csv`, `sensitivity.csv`, `S2_leave_one_out.csv`, `S4_honestdid.csv`, `sessionInfo.txt` |
