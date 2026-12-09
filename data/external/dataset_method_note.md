# Public benchmark dataset availability: coding method

Prepared 2026-11-20. Unit of analysis: the 115 GBD 2023 Level 3 causes in `gbd115_causes.csv`.

## Operational definition (applied identically to every cause)

A cause is coded `has_dataset = 1` if at least one dataset meets all four criteria:

1. **Disease-specific.** The dataset carries labels for the cause or one of its direct sub-conditions. Generic multi-disease sets count only if they carry an explicit label for the cause and are widely used for it. Examples that qualify are ChestX-ray14, CheXpert and MIMIC-CXR for pneumonia under lower respiratory infections.
2. **Publicly downloadable.** Access is open, by free registration, or under a data-use agreement or EULA. Data available only "on request from the authors" does not count.
3. **Documented.** The dataset has a descriptor paper, an official challenge page, or an official repository page.
4. **Released on or before 31 Dec 2023.**

## Search and verification procedure

- **Candidate datasets.** For each cause I listed candidates (the canonical benchmarks plus TCGA/CPTAC projects for cancers). Then I ran targeted web searches for every cause with no obvious candidate. These covered all neglected tropical diseases, injuries, mental and substance-use disorders, nutritional causes and residual categories. Each search is recorded in that cause's NONE row.
- **DOIs.** Every descriptor DOI was resolved against CrossRef (`api.crossref.org/works/<DOI>`). Title, first author, venue and issued date were checked against the record. DataCite DOIs were checked against `api.datacite.org` (UCI, PhysioNet, Zenodo, TCIA, figshare, Mendeley, arXiv, Arca Dados). One DOI is registered outside both CrossRef and DataCite: the Shenzhen/Montgomery QIMS DOI. It was resolved through the doi.org handle API.
- **DOIs found by search, never typed from memory.** DOIs I could not confirm were searched via CrossRef bibliographic or author queries, or left blank. Three wrong candidates were caught and corrected this way:
  - a DOI that resolved to an unrelated Sci Data paper (ABIDE II);
  - a CrossRef correction notice (TCGA-LAML);
  - a "Faculty Opinions" record (Kermany).
- **First-release year.** This is the earliest date confirmed from a primary record, in this order of preference:
  1. a repository or DOI record creation date (Zenodo, DataCite, TCIA, PhysioNet, GitHub API);
  2. a preprint date (arXiv API);
  3. the year in the official challenge name (e.g. ISBI 2015, KiTS21);
  4. Kaggle/DrivenData launch, taken as the earliest Wayback Machine capture of the competition page, with the deadline confirmed via the Kaggle API;
  5. the descriptor paper's issued date.
- **Years are upper bounds.** Many first-release years are therefore conservative. For TCGA projects the year is the marker paper, although data were public earlier. For BraTS it is 2015 (the Menze descriptor), although the challenge ran from 2012. Generic web-archive captures of challenge pages were not treated as data-release dates. The two exceptions are 3D-IRCADb and BBBC041, which have no other dated record and are flagged UPPER BOUND.
- **Access and URLs.** The access route is recorded as stated on the dataset page or descriptor. Every `source_url` was HTTP-checked on 2026-11-20 and the result is logged in `verification_note`. PH2's official page now returns 404 (mirrors exist). Several pages timed out from the checker. These were retained because the descriptor DOI was verified.
- **Cap.** No more than 5 datasets were kept per cause, prioritising canonical ones.

## Borderline decisions

**Included, flagged BORDERLINE.** These are the candidates for a strict sensitivity coding.

| Cause | Dataset | Why it is borderline |
|---|---|---|
| Leprosy | AI4leprosy (Fiocruz Arca Dados, 2021) | Access needs registration plus user validation |
| Dengue | DengAI (DrivenData) | City-week surveillance counts, not patient-level labels |
| Larynx cancer | Moccia NBI laryngeal patches (Zenodo, 2017) | Small; "widely used" is debatable |
| Endocrine, metabolic, blood and immune disorders | UCI Thyroid Disease | Thyroid disease falls inside this residual cause |
| Maternal disorders | UCI Maternal Health Risk | A risk-level label, not a specific disorder; UCI donation 2023 |
| Bipolar disorder | Turkish Audio-Visual BD corpus | Access by EULA permission |
| Eating disorders | eRisk 2019 anorexia | Access by user agreement |
| Low back pain | Sudirman lumbar MRI (2019) | All patients have symptomatic back pain, but the labels are structural |

Additional flags are attached to individual rows within causes that also have non-borderline datasets: TCGA-HNSC for oral cavity, INbreast access, polyp sets for colorectal cancer, MobileODT cervix-type labels, and ILPD.

The eight causes in the table, whose only qualifying datasets are borderline, account for the gap between the main and strict codings (71 vs 63).

**Excluded.**

| Cause | Dataset | Why it was excluded |
|---|---|---|
| Rheumatoid arthritis | RA2-DREAM | Images "available upon reasonable request" per its descriptor preprint |
| Aortic aneurysm | Kodenko AAA CTA | Descriptor is 2025; release on or before 2023 not confirmed |
| Pancreatitis | OSF peri-pancreatic oedema set | Created 2024 |
| Trachoma | OPTED | 2026 |
| Leishmaniasis | LeishFuNet | 2024 |
| Schistosomiasis | Schistoscope set | Public download not confirmed |
| Hypertensive heart disease | EchoNet-LVH | Labels LVH aetiology, not hypertension |
| Dietary iron deficiency | Eyes-defy-anemia | Anaemia, not iron deficiency |
| Anxiety disorders | DASPS | Induced anxiety states, not a disorder |
| Asthma | ICBHI, SPRSound | No asthma-diagnosis labels |
| Hodgkin lymphoma | Gdansk WSIs | Single cases, not a benchmark |
| Psoriasis, dermatitis | Various | Only uncurated scrapes or gated sets |

**GBD hierarchy rule.** Diabetic retinopathy datasets (Kaggle EyePACS 2015, APTOS 2019, Messidor, IDRiD) are assigned to *Diabetes mellitus*, because GBD codes DR as a diabetes sequela. *Blindness and vision loss* is coded on glaucoma and AMD sets (REFUGE, ADAM, Kermany OCT). If the publication mapping placed DR papers under vision loss, the two causes should be read together.

## Result

- **Main coding:** 71 of 115 causes coded 1; 44 coded 0. There are 162 qualifying dataset rows.
- **By GBD level 1:**
  - Non-communicable: 59 of 80
  - Communicable, maternal, neonatal and nutritional: 10 of 27
  - Injuries: 2 of 8 (self-harm, falls)
- **Strict variant:** dropping the eight borderline-only causes gives 63 of 115.

## Event-study file

`event_study_releases.csv` lists 19 releases from 2016 to 2022. Each one carries a release date taken from a confirmed record: an arXiv posting date, a GitHub repo creation date, a DataCite record date, or the earliest web-archive capture of a Kaggle or challenge page. The note says which source was used and whether the date is an upper bound.

Releases outside the window are not in the file:
- Kaggle Diabetic Retinopathy: page live by 2015-02-19
- ADNI: 2010 descriptor; data from 2005, not verified here
- Shenzhen/Montgomery TB sets: 2014
- BraTS: 2012 onward
- UBC-OCEAN: 2023

LiTS was omitted from the event file because its 2017 release month could not be confirmed; only a 2019-01 upper bound was found.
