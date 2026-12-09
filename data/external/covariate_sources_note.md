# Covariate sources: FDA AI-enabled devices and screening programmes

Prepared 2026-11-20. These codings replace the earlier hard-coded values (round-number FDA device counts per disease and an unsourced screening list). Every coding traces to a file or page saved in this directory.

## 1. FDA AI-enabled medical devices (`n_devices_*`)

**Source.** FDA, "Artificial Intelligence-Enabled Medical Devices" list
(https://www.fda.gov/medical-devices/software-medical-device-samd/artificial-intelligence-enabled-medical-devices).
Accessed and downloaded 2026-11-20. The page reads "Content current as of: 09/04/2026" (dateModified 4 Sep 2026). The CSV (https://www.fda.gov/media/178541/download) and Excel (https://www.fda.gov/media/178540/download) files both carry HTTP Last-Modified 4 Sep 2026. The list holds 1,614 devices (1,553 510(k), 40 De Novo, 21 PMA), with decision dates from 1995-09-29 to 2026-06-29. 863 were decided on or before 2023-12-31.

**Saved files.**
- `fda_ai_enabled_devices_downloaded_2026-11-20.csv` / `.xlsx`: the raw FDA files.
- `fda_ai_enabled_devices_page_snapshot_2026-11-20.html`: the list page.
- `fda_product_classification_foiclass_downloaded_2026-11-20.zip`: the FDA product-classification file (https://www.accessdata.fda.gov/premarket/ftparea/foiclass.zip), used to look up product-code names.
- `fda_summary_pdf_fetch_log_2026-11-20.csv`: the URL each public 510(k)/De Novo/PMA summary PDF was fetched from. 1,602 of 1,614 were retrieved; 12 failed (8 older PMAs, 3 De Novos, 1 K-number).
- `fda_summary_indications_extracts.csv`: the Indications-for-Use text taken from each PDF. Extraction worked for 1,573 devices; for 28 no section was found and 1 PDF had no text layer.
- `map_fda_devices.py`: the mapping script. It is deterministic. Run `python3 -I map_fda_devices.py --causes ../analysis/rai_official_gbd_2015_2025.csv`, and add `--build-extracts PDF_DIR` to re-download the PDFs and rebuild the extracts.

**Procedure.** Each device maps to zero or more of the 115 causes through readable regex keyword rules (`RULES` in the script):
1. The rules are applied to the device name plus the FDA product-code name (e.g. PIB "Diabetic Retinopathy Detection Device", QNP "Gastrointestinal Lesion Software Detection System", OEB "Lung CT System, Computer-Aided Detection").
2. The same rules are applied to the summary's Indications-for-Use text. Before matching, the text is cut at the next section heading and capped at 1,600 characters. Sentences or bullets with negation or exclusion cues are removed ("not intended", "not been validated", "without", "exclud", "contraindicat", etc.).
3. Step 2 is skipped for imaging-acquisition hardware and general-purpose platforms (CT/MR/PET/ultrasound/X-ray systems, radiotherapy planning, tomosynthesis systems, surgical robots, ventilators, tissue-of-origin/NGS panels; see `NO_SUMMARY_MAPPING_CODES`). Their summaries list many applications, so these devices map only when the disease is in the device name.
4. Rules need a disease-specific term, so anatomy alone never maps. Generic acquisition, reconstruction, segmentation, and triage without a named disease are left unmapped (e.g. pneumothorax, PE, fractures, free air, subdural haematoma, ETT position, brain volumetry).
5. I read the matched text for every cause matched from summaries and removed 13 false positives through `OVERRIDES`, each with a stated reason (e.g. diseases named only as comorbidities, at-risk groups, or exclusions; "stroke" inside "NINCDS-ADRDA"; brain metastases rather than primary CNS cancer). A separate rule stops diabetic-retinopathy screening devices from also mapping to Diabetes mellitus, because their summaries mention diabetes only to define the target population.

**Result.** 345 of 1,614 devices (21.4%) map to at least one cause; 5 map to two or more. 129 devices match on the name or product code (some also on the summary) and 216 only on the summary text. 29 causes have at least one device; 24 have at least one device cleared by 2023-12-31. `mapping_basis` records the source and rule label for every mapped cause.

**Borderline decisions.**
- *Intracranial haemorrhage (ICH) detection mapped to Stroke.* These matches are flagged `borderline:` in `mapping_basis`. They cover 25 Stroke devices (17 cleared by 2023), mapped on ICH alone, whose targets include traumatic haemorrhage. Dropping them gives a Stroke count of 35 total / 20 by 2023 for sensitivity analysis.
- *Left unmapped:* cerebral aneurysm triage (precursor of SAH, not stroke itself), cardiac amyloidosis, aortic stenosis and other non-rheumatic valve disease, reduced ejection fraction / heart failure, pulmonary hypertension, hypertension notification, interstitial lung disease, osteoporosis / low BMD, sleep apnoea, sepsis, TBI / concussion, and PTSD. Hypertension and osteoporosis are GBD risk factors rather than causes. The rest are not among the 115 Level-3 causes, or their GBD placement is ambiguous.
- *Lung nodule CAD/CADx mapped to lung cancer.* These tools exist to assess malignancy.
- *Breast density tools mapped to Breast cancer.* Their indications frame density as part of breast cancer screening.
- *Dental caries/periodontal detection mapped to Oral disorders.* Orthodontic and navigation software is unmapped.
- *Semen analysers and BPH aquablation mapped to Urinary diseases and male infertility.*
- *Insulin-dosing calculators and blood-glucose systems mapped to Diabetes mellitus.*

## 2. Screening programmes (`has_screening`)

**Rule.** `has_screening = 1` if any of the following targets the cause itself (or a named GBD sub-cause of it) in asymptomatic people:
- (a) a USPSTF grade A or B screening recommendation in force during 2015 to 2023;
- (b) WHO guidance recommending population or systematic screening;
- (c) a UK NSC "recommended" screening programme.

Preventive medication, counselling, and intervention recommendations do not count. Newborn and antenatal programmes count only when their target is one of the 115 causes.

**Sources, accessed 2026-11-20** (HTML snapshots saved in `screening_source_snapshots_2026-11-20/`):
- USPSTF A & B list: https://www.uspreventiveservicestaskforce.org/uspstf/recommendation-topics/uspstf-a-and-b-recommendations. The list shows the current release date and marks (*) where the previous recommendation was also A/B, which is how in-force status during 2015 to 2023 was judged. The inactive "Hearing Loss in Newborns" topic page was also checked; it was not used.
- UK NSC recommendations list (all 6 pages, 102 conditions): https://view-health-screening-recommendations.service.gov.uk/. Individual condition pages were retrieved to get review dates.
- WHO: cervical pre-cancer screening guideline 2021 (https://www.who.int/publications/i/item/9789240030824); consolidated TB guidelines module 2, systematic screening, 2021 (https://www.who.int/publications/i/item/9789240022676); syphilis screening and treatment for pregnant women 2017 (https://www.who.int/publications/i/item/9789241550093). The WHO mammography position paper landing page was retrieved, but its text does not state a recommendation, so it was not used as a source. Breast cancer is coded 1 from USPSTF and UK NSC anyway.

**Result.** 22 of 115 causes have `has_screening = 1`. Five of these are flagged BORDERLINE in `note`: Endocrine, metabolic, blood, and immune disorders (newborn blood-spot inborn errors and congenital hypothyroidism); Maternal disorders (USPSTF pre-eclampsia and gestational diabetes screening); Neonatal disorders (USPSTF Rh(D) testing); Interpersonal violence (USPSTF IPV screening); and Urinary diseases and male infertility (USPSTF bacteriuria in pregnancy). Dropping them gives 17 for a strict sensitivity coding.

**Other borderline decisions.**
- *Coded 1:*
  - Lung cancer and TB, although screening is targeted at risk groups.
  - Age-related and other hearing loss, via the UK NSC newborn hearing programme (permanent childhood hearing loss).
  - Alcohol and drug use disorders, via USPSTF "unhealthy use" screening, which is broader than the disorder.
- *Coded 0:*
  - Prostate cancer. USPSTF grade is not A/B, and the UK NSC targeted BRCA2 programme was recommended only in March 2026.
  - Hypertensive heart disease. Hypertension screening targets a risk factor.
  - Cirrhosis, Liver cancer, and Acute hepatitis. HBV/HCV screening targets infection.
  - Self-harm. Suicide-risk screening is not A/B.
  - Oral disorders and Falls. The USPSTF B recommendations are fluoride and exercise interventions.
  - Ischaemic heart disease. The statin recommendation is preventive medication.
  - Protein-energy malnutrition. The UK NSC "growth" programme targets growth disorders.
- *Cystic fibrosis newborn screening* (UK NSC recommended) was not used, because its GBD Level-3 placement was not verified against GBD documentation.

`build_screening_coding.py` regenerates `screening_coding.csv` from the cause list.
