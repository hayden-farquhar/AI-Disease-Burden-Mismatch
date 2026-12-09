# Data access verification (probed 20 November 2026)

| Source | URL | HTTP status | Access | Version / build | Fallback |
|---|---|---|---|---|---|
| OpenAlex works API | https://api.openalex.org/works | 200 | Anonymous; an API key raises the daily limit | Corpus harvested April 2026; comparator counts harvested 20 Nov 2026 | Local frozen copies of both are used; no new harvest is required |
| GBD 2023 Results Tool | https://vizhub.healthdata.org/gbd-results/ | 200 | Free registration | GBD 2023, DALYs, year 2021 | Local frozen download |
| GBD 2023 SDI record | https://ghdx.healthdata.org/record/gbd-2023-socio-demographic-index-sdi | 200 | Free registration | doi:10.6069/BCX2-VV69 | Not used in the event-study model |
| Parent preprint | https://doi.org/10.5281/zenodo.19534429 | 200 | Open | v2 | — |
| fixest (CRAN) | https://cran.r-project.org/package=fixest | 200 | Open | 0.14.2 | — |
| HonestDiD (CRAN) | https://cran.r-project.org/package=HonestDiD | 200 | Open | 0.2.8 | — |

## First qualifying dataset per treated cause (source pages)

The treatment year comes from the frozen catalogue. A failing URL does not change treatment status, because every descriptor DOI was verified separately when the catalogue was built.

| Cause | First dataset | URL | HTTP status |
|---|---|---|---|
| Leprosy | AI4leprosy | https://doi.org/10.35078/1PSIEL | 200 |
| Inflammatory bowel disease | Kvasir | https://datasets.simula.no/kvasir/ | 200 |
| Blindness and vision loss | Kermany retinal OCT | https://data.mendeley.com/datasets/rscbjbr9sj | 200 |
| Dengue | DengAI: Predicting Disease Spread | https://www.drivendata.org/competitions/44/dengai-predicting-disease-spread/ | 200 |
| Mesothelioma | TCGA-MESO | https://portal.gdc.cancer.gov/projects/TCGA-MESO | 200 |
| Cervical cancer | Intel & MobileODT Cervical Cancer Screening | https://www.kaggle.com/c/intel-mobileodt-cervical-cancer-screening | 200 |
| Multiple myeloma | SegPC-2021 | https://segpc-2021.grand-challenge.org/ | 200 |
| Acne vulgaris | ACNE04 | https://github.com/xpwu95/LDL | 200 |
| Gallbladder and biliary tract cancer | TCGA-CHOL | https://portal.gdc.cancer.gov/projects/TCGA-CHOL | 200 |
| Pancreatic cancer | TCGA-PAAD | https://portal.gdc.cancer.gov/projects/TCGA-PAAD | 200 |
| Cardiomyopathy and myocarditis | ACDC | https://www.creatis.insa-lyon.fr/Challenge/acdc/ | 200 |
| Esophageal cancer | TCGA-ESCA | https://portal.gdc.cancer.gov/projects/TCGA-ESCA | 200 |
| Larynx cancer | Laryngeal Dataset (Moccia NBI patches) | https://zenodo.org/record/1003200 | 200 |
| Urinary diseases and male infertility | VISEM | https://datasets.simula.no/visem/ | 200 |
| Testicular cancer | TCGA-TGCT | https://portal.gdc.cancer.gov/projects/TCGA-TGCT | 200 |
| Lower respiratory infections | ChestX-ray14 | https://nihcc.app.box.com/v/ChestXray-NIHCC | 200 |
| Oral disorders | Tufts Dental Database | http://tdd.ece.tufts.edu/ | 200 |
| Self-harm | UMD Reddit Suicidality Dataset (CLPsych 2019) | https://users.umiacs.umd.edu/~resnik/umd_reddit_suicidality_dataset.html | 200 |
| Gynecological diseases | GLENDA | https://ftp.itec.aau.at/datasets/GLENDA/ | 200 |
| Chronic obstructive pulmonary disease | ICBHI 2017 Respiratory Sound Database | https://bhichallenge.med.auth.gr/ | 000 |
| Bipolar disorder | Turkish Audio-Visual Bipolar Disorder Corpus | https://www.cmpe.boun.edu.tr/~salah/bipolar/ | 000 |
| Eating disorders | eRisk 2019 (early anorexia detection) | https://erisk.irlab.org/ | 200 |
| Malaria | NIH/NLM Malaria Cell Images | https://lhncbc.nlm.nih.gov/LHC-research/LHC-projects/image-processing/malaria-datasheet.html | 200 |
| Intestinal nematode infections | Chula-ParasiteEgg-11 (ICIP 2022 challenge) | https://icip2022challenge.piclab.ai/ | 000 |
| Upper digestive system diseases | Kvasir (oesophagitis class) | https://datasets.simula.no/kvasir/ | 200 |
| Low back pain | Lumbar Spine MRI Dataset (Sudirman) | https://data.mendeley.com/datasets/k57fr854j2 | 200 |
| Congenital birth defects | ImageCHD | https://github.com/XiaoweiXu/ImageCHD-A-3D-Computed-Tomography-Image-Dataset-for-Classification-of-Congenital-Heart-Disease | 200 |
