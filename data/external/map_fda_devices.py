#!/usr/bin/env python3
"""Map FDA AI-enabled medical devices to GBD 2023 Level-3 causes.

Inputs (all in this directory unless overridden):
  fda_ai_enabled_devices_downloaded_2026-11-20.csv   raw FDA list (CSV download)
  fda_product_classification_foiclass_downloaded_2026-11-20.zip   FDA product-code names
  gbd115_causes.csv (path passed with --causes)       the 115 analysed causes
  fda_summary_indications_extracts.csv                Indications-for-Use text extracted
                                                      from each device's public 510(k) /
                                                      De Novo / PMA summary PDF (built by
                                                      --build-extracts; cached thereafter)

Outputs:
  fda_ai_devices_mapped.csv   every FDA row + mapped_causes (pipe-separated) + mapping_basis
  fda_cause_counts.csv        cause_name, n_devices_total, n_devices_cleared_by_2023,
                              earliest_decision_date (all 115 causes, zeros included)

Mapping procedure (conservative; a device maps to zero or more causes):
  1. Text A = device name + FDA product-code classification name (e.g. PIB "Diabetic
     Retinopathy Detection Device"). Every keyword rule below is applied to Text A.
  2. Text B = Indications-for-Use text from the device's public summary PDF, with any
     sentence containing a negation/limitation cue ("not intended", "not for use",
     "should not", "contraindicat", "does not") removed. The same rules are applied.
  3. mapped_causes = union of causes matched in A or B. mapping_basis records, per cause,
     whether it came from device_name/product_code (A) or summary_indications (B) and
     the rule label that fired. Devices with no match are left unmapped (generic image
     acquisition/reconstruction/segmentation/triage-without-named-disease).
  Rules require a disease-specific term; anatomy alone (e.g. "prostate", "breast MRI",
  "coronary segmentation") never maps. Rules flagged BORDERLINE in RULES are listed in
  mapping_basis with a 'borderline:' prefix so sensitivity analyses can drop them.

Usage:
  python3 -I map_fda_devices.py --causes /path/gbd115_causes.csv [--build-extracts PDF_DIR]
"""
import argparse
import csv
import io
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
FDA_CSV = HERE / "fda_ai_enabled_devices_downloaded_2026-11-20.csv"
FOICLASS_ZIP = HERE / "fda_product_classification_foiclass_downloaded_2026-11-20.zip"
EXTRACTS = HERE / "fda_summary_indications_extracts.csv"
OUT_MAPPED = HERE / "fda_ai_devices_mapped.csv"
OUT_COUNTS = HERE / "fda_cause_counts.csv"

# ---------------------------------------------------------------------------
# Keyword rules: (cause_name, rule_label, regex, borderline_flag)
# Regexes are case-insensitive and applied to normalised text (lower case,
# hyphens/underscores -> spaces, collapsed whitespace).
# ---------------------------------------------------------------------------
RULES = [
    # Cardiovascular
    ("Stroke", "LVO/stroke", r"\blvo\b|large vessel occlusion|\bstroke\b(?! volume)|ischemic core|ischaemic core|penumbra|aspects score|alberta stroke|cerebral (artery|arterial) occlusion|vessel occlusion", False),
    ("Stroke", "intracranial/intracerebral haemorrhage", r"intracranial h(a)?emorrhage|intracerebral h(a)?emorrhage|\bich\b|intraparenchymal h(a)?emorrhage", True),
    ("Atrial fibrillation and flutter", "AF", r"atrial fibrillation|\bafib\b|\ba fib\b|atrial flutter", False),
    ("Ischemic heart disease", "CAD/coronary stenosis/FFR/MI", r"coronary artery disease|coronary (artery )?stenos[ie]s|coronary plaque|fractional flow reserve|\bffr ?ct\b|\bct ?ffr\b|\bffr\b|myocardial infarction|\bstemi\b|coronary (artery )?calcium|calcium scor|myocardial ischemi|coronary vascular physiologic|epicardial vascular|coronary vascular simulation|obstructive coronary|acute coronary syndrome", False),
    ("Aortic aneurysm", "aortic aneurysm/dissection", r"aortic aneurysm|aortic dissection|\baaa\b", False),
    ("Cardiomyopathy and myocarditis", "cardiomyopathy", r"cardiomyopath|myocarditis", False),
    ("Hypertensive heart disease", "hypertensive heart disease", r"hypertensive heart", False),
    ("Rheumatic heart disease", "RHD", r"rheumatic heart", False),
    ("Endocarditis", "endocarditis", r"endocarditis", False),
    # Neoplasms
    ("Breast cancer", "breast cancer/mammography CAD", r"breast cancer|breast lesion|breast carcinoma|breast malignan|suspicious for (breast )?cancer.{0,40}breast|mammograph[a-z]* (cad|computer aided|detection|triage|lesion|findings|density|risk)|\bbi ?rads\b|breast density|breast (abnormalit|mass)|(mammogra|breast tomosynthesis|\bdbt\b).{0,300}(cancer|lesion|calcification|suspici|malignan|masses)|(cancer|lesion|calcification|suspici|malignan).{0,300}mammogra", False),
    ("Prostate cancer", "prostate cancer", r"prostate cancer|prostate carcinoma|prostatic adenocarcinoma|\bpi ?rads\b|gleason|prostate (lesion|tumou?r|malignan)|clinically significant cancer.{0,60}prostat|prostat.{0,60}(suspicious for cancer|clinically significant)|lesions? in the prostate|(suspicious|suspected) (prostate )?lesions?.{0,60}prostat", False),
    ("Tracheal, bronchus, and lung cancer", "lung cancer/lung nodule", r"lung cancer|lung nodule|pulmonary nodule|\blung rads\b|lung (lesion|carcinoma|adenocarcinoma|malignan)|non small cell|nsclc|lung computed tomography system, computer aided detection", False),
    ("Colon and rectum cancer", "colorectal neoplasia/polyp", r"colorectal|colon (polyp|cancer|lesion)|colonic (polyp|lesion|mucosal lesion)|\bpolyp|adenoma detection|gastrointesinal lesion software|gastrointestinal lesion software", False),
    ("Malignant skin melanoma", "melanoma", r"melanoma", False),
    ("Cervical cancer", "cervical cancer/cytology", r"cervical cancer|cervical (pre ?cancer|precancer|intraepithelial|neoplasia|cytology)|\bpap\b|papanicolaou|\bcin ?2|cervical cytology", False),
    ("Thyroid cancer", "thyroid nodule/cancer", r"thyroid (nodule|cancer|carcinoma|malignan)|\bti ?rads\b", False),
    ("Liver cancer", "HCC", r"hepatocellular carcinoma|liver cancer|\bhcc\b", False),
    ("Pancreatic cancer", "pancreatic cancer", r"pancreatic (cancer|adenocarcinoma|ductal|malignan)", False),
    ("Stomach cancer", "gastric cancer", r"gastric (cancer|carcinoma|neoplas)|stomach cancer", False),
    ("Esophageal cancer", "oesophageal neoplasia", r"(o)?esophageal (cancer|carcinoma|neoplas|adenocarcinoma)|barrett", False),
    ("Bladder cancer", "bladder cancer", r"bladder (cancer|carcinoma|tumou?r)|urothelial", False),
    ("Kidney cancer", "renal cancer", r"renal cell carcinoma|kidney cancer|renal (mass|tumou?r)", False),
    ("Ovarian cancer", "ovarian cancer/adnexal mass", r"ovarian (cancer|carcinoma|mass|tumou?r|malignan)|adnexal mass", False),
    ("Brain and central nervous system cancer", "primary brain tumour", r"glioma|glioblastoma|brain tumou?r|primary brain (cancer|neoplas)", False),
    ("Leukemia", "leukaemia", r"leuk(a)?emia", False),
    ("Multiple myeloma", "myeloma", r"myeloma", False),
    ("Lip and oral cavity cancer", "oral cancer", r"oral (cavity )?cancer|oral squamous", False),
    ("Nasopharynx cancer", "nasopharyngeal cancer", r"nasopharyn[gx][a-z]* (cancer|carcinoma)", False),
    # Sense organs
    ("Blindness and vision loss", "retinal disease/vision loss", r"macular degeneration|\bamd\b|glaucoma|amblyopia|cataract|vision loss", False),  # diabetic retinopathy/DME -> Diabetes mellitus (GBD sequela; author rule 2026-12-06)
    ("Age-related and other hearing loss", "hearing loss", r"hearing loss|hearing impair|hearing aid", False),
    # Neurological / mental
    ("Alzheimer's disease and other dementias", "dementia/AD/MCI", r"alzheimer|dementia|mild cognitive impairment|cognitive impairment|amyloid (plaque|pet)", False),
    ("Parkinson's disease", "Parkinson's", r"parkinson|dopamine transporter|datscan", False),
    ("Multiple sclerosis", "MS", r"multiple sclerosis|demyelinat", False),
    ("Idiopathic epilepsy", "epilepsy/seizure", r"epilep|seizure", False),
    ("Motor neuron disease", "ALS/MND", r"amyotrophic|motor neuron disease", False),
    ("Headache disorders", "migraine/headache", r"migraine|headache", False),
    ("Autism spectrum disorders", "autism", r"autism", False),
    ("Attention-deficit/hyperactivity disorder", "ADHD", r"\badhd\b|attention deficit", False),
    ("Depressive disorders", "depression", r"major depressive|depressive disorder|(?<!st )(?<!respiratory )\bdepression\b", False),
    ("Anxiety disorders", "anxiety", r"anxiety disorder|generali[sz]ed anxiety|panic disorder", False),
    ("Schizophrenia", "schizophrenia", r"schizophren", False),
    ("Bipolar disorder", "bipolar", r"bipolar disorder", False),
    ("Drug use disorders", "SUD", r"opioid use disorder|substance use disorder", False),
    ("Self-harm", "suicide", r"suicid", False),
    # Diabetes / kidney / metabolic
    ("Diabetes mellitus", "diabetes/insulin/glucose", r"diabet(es|ic)|retinopathy detection|insulin|blood glucose", False),
    ("Chronic kidney disease", "CKD", r"chronic kidney disease|\bckd\b|kidney disease progression|diabetic kidney|albuminuria|albumin to creatinine|nephropathy", False),
    ("Hemoglobinopathies and hemolytic anemias", "SCD/thalassaemia", r"sickle cell|thalass(a)?emia|h(a)?emolytic an(a)?emia", False),
    # Digestive / liver
    ("Cirrhosis and other chronic liver diseases", "liver fibrosis/steatotic liver disease", r"cirrhosis|liver fibrosis|hepatic fibrosis|fatty liver|\bnafld\b|\bnash\b|\bmasld\b|\bmash\b|steatohepatitis|hepatic steatosis", False),
    ("Inflammatory bowel disease", "IBD", r"crohn|ulcerative colitis|inflammatory bowel", False),
    ("Appendicitis", "appendicitis", r"appendicitis", False),
    ("Pancreatitis", "pancreatitis", r"pancreatitis", False),
    ("Gallbladder and biliary diseases", "gallstones/cholecystitis", r"cholecystitis|gallstone|cholelithiasis", False),
    ("Upper digestive system diseases", "GERD/peptic ulcer", r"gastro ?(o)?esophageal reflux|\bgerd\b|peptic ulcer", False),
    # Respiratory / infectious
    ("Chronic obstructive pulmonary disease", "COPD", r"\bcopd\b|chronic obstructive|emphysema", False),
    ("Asthma", "asthma", r"asthma", False),
    ("Tuberculosis", "TB", r"tuberculosis|\btb\b", False),
    ("COVID-19", "COVID-19", r"covid|sars ?cov ?2", False),
    ("Lower respiratory infections", "pneumonia", r"(?<!interstitial )pneumonia", False),
    ("Malaria", "malaria", r"malaria|plasmodium", False),
    ("HIV/AIDS", "HIV", r"\bhiv\b", False),
    # Musculoskeletal / skin
    ("Osteoarthritis", "OA", r"osteoarthritis", False),
    ("Rheumatoid arthritis", "RA", r"rheumatoid", False),
    ("Gout", "gout", r"\bgout\b", False),
    ("Low back pain", "low back pain", r"low back pain", False),
    ("Psoriasis", "psoriasis", r"psoria", False),
    ("Dermatitis", "dermatitis", r"atopic dermatitis|eczema", False),
    ("Acne vulgaris", "acne", r"\bacne\b", False),
    # Oral
    ("Oral disorders", "caries/periodontal disease", r"caries|carious|periodont", False),
    # Urinary / reproductive / maternal
    ("Urinary diseases and male infertility", "semen analysis/male infertility/urolithiasis", r"semen analysis|sperm|male infertility|kidney stone|urolithiasis|nephrolithiasis|benign prostatic", False),
    ("Gynecological diseases", "endometriosis/fibroids/PCOS", r"endometriosis|uterine fibroid|leiomyoma|polycystic ovary", False),
    ("Maternal disorders", "maternal disorders", r"pre ?eclampsia|postpartum h(a)?emorrhage|gestational diabetes", False),
    ("Congenital birth defects", "congenital anomalies", r"congenital heart|fetal (anomal|abnormal)|abnormal fetal|fetal heart.{0,300}(abnormal|defect|anomal)|down syndrome|trisomy", False),
    # Injuries
    ("Falls", "fall detection/fall risk", r"\bfalls?\b .{0,20}(detect|risk|prevent)|(detect|risk|prevent)[a-z]* .{0,20}\bfalls?\b", False),
]

NEGATION = re.compile(r"not intended|not for use|should not|contraindicat|does not|is not|are not|not to be used|not been validated|not validated|not located|without|exclud", re.I)


def norm(s: str) -> str:
    s = (s or "").lower().replace("-", " ").replace("_", " ").replace("/", " ")
    return re.sub(r"\s+", " ", s)


def strip_negated(text: str) -> str:
    sents = re.split(r"(?<=[.;])\s+|\s*[\u2022\u25cf]\s*", text or "")
    return " ".join(x for x in sents if not NEGATION.search(x))


# The cached extract is a fixed-length window after the "Indications for Use" heading,
# which often runs on into later sections. At match time it is cut at the first
# following section heading and capped at 1600 characters.
SECTION_END = re.compile(r"device description|predicate device|substantial(ly)? equivalen|contraindication|exclusion|warnings?\b|precautions|type of use|prescription use|over the counter use|technological characteristics|comparison (to|with)|summary of (non ?clinical|clinical|performance)|performance (data|testing)|limitations|continue on a separate page|form fda 3881", re.I)


def ifu_core(text: str) -> str:
    text = text or ""
    m = SECTION_END.search(text, 40)
    if m:
        text = text[: m.start()]
    return text[:1600]


# Product codes for image-acquisition hardware, general-purpose workstations, radiotherapy
# planning, surgical robots, ventilators/monitors and multi-cancer tissue-of-origin tests.
# Their summaries list many clinical applications, so summary-indications text is NOT used
# for them; only the device name / product-code name can map them.
NO_SUMMARY_MAPPING_CODES = {
    "JAK", "KPS", "IYN", "IYO", "LNH", "OWB", "KPR", "JAA", "MQB", "IZL", "OXO", "OUO", "IYE",
    "OTE", "MUJ", "QKB", "NAY", "QZB", "BZD", "CCK", "LWS", "MKJ", "MVK", "PZP", "OIW", "PQP",
    "PZM",
}


def match(text: str):
    t = norm(text)
    hits = []
    for cause, label, rx, borderline in RULES:
        if re.search(rx, t, flags=re.I):
            hits.append((cause, label, borderline))
    return hits


# ---------------------------------------------------------------------------
# Summary-PDF Indications-for-Use extraction (only used with --build-extracts)
# ---------------------------------------------------------------------------
IFU_START = re.compile(r"indications? for use\s*\(describe\)|indications? for use\s*:|indications? for use\b|intended use\s*/\s*indications|intended use\s*:", re.I)
COVER_LETTER = re.compile(r"indications for use stated in the enclosure|for the indications for use stated", re.I)


def extract_ifu(text: str, window: int = 1500) -> str:
    chunks = []
    for m in IFU_START.finditer(text):
        ctx = text[max(0, m.start() - 80): m.end() + 20]
        if COVER_LETTER.search(ctx):
            continue
        chunks.append(text[m.end(): m.end() + window])
        if len(chunks) >= 2:
            break
    out = " ".join(chunks)
    out = re.sub(r"\s+", " ", out)
    return out[:3000]


def summary_pdf_urls(sn: str):
    """Candidate public summary-PDF URLs on accessdata.fda.gov for a submission number."""
    sn = sn.strip()
    if sn.startswith("K"):
        yy = sn[1:3]
        return [f"https://www.accessdata.fda.gov/cdrh_docs/pdf{yy}/{sn}.pdf", f"https://www.accessdata.fda.gov/cdrh_docs/pdf{int(yy)}/{sn}.pdf"]
    if sn.startswith("DEN"):
        return [f"https://www.accessdata.fda.gov/cdrh_docs/reviews/{sn}.pdf"]
    if sn.startswith("P"):
        yy, base = sn[1:3], sn.split("/")[0]
        return [f"https://www.accessdata.fda.gov/cdrh_docs/pdf{yy}/{base}B.pdf", f"https://www.accessdata.fda.gov/cdrh_docs/pdf{int(yy)}/{base}B.pdf", f"https://www.accessdata.fda.gov/cdrh_docs/pdf{yy}/{base}.pdf"]
    return []


def fetch_pdfs(pdf_dir: Path, sns):
    """Download each device's summary PDF (first candidate URL returning a PDF)."""
    import concurrent.futures as cf
    import time
    import urllib.request
    pdf_dir.mkdir(parents=True, exist_ok=True)

    def get(sn):
        out = pdf_dir / f"{sn.replace('/', '_')}.pdf"
        if out.exists() and out.stat().st_size > 1000:
            return sn, "cached"
        for u in summary_pdf_urls(sn):
            try:
                b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
                if b[:4] == b"%PDF":
                    out.write_bytes(b)
                    return sn, u
            except Exception:
                pass
            time.sleep(0.2)
        return sn, "FAIL"

    with cf.ThreadPoolExecutor(8) as ex:
        return list(ex.map(get, sns))


def build_extracts(pdf_dir: Path, sns):
    rows = []
    for sn in sns:
        pdf = pdf_dir / f"{sn.replace('/', '_')}.pdf"
        status, ifu = "no_pdf", ""
        if pdf.exists():
            try:
                txt = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, timeout=120).stdout
            except Exception:
                txt = ""
            if len(txt.strip()) < 200:
                status = "pdf_no_text_layer"
            else:
                ifu = extract_ifu(txt)
                status = "ifu_extracted" if ifu else "ifu_section_not_found"
        rows.append({"Submission Number": sn, "extract_status": status, "indications_text": ifu})
    pd.DataFrame(rows).to_csv(EXTRACTS, index=False, quoting=csv.QUOTE_NONNUMERIC)


# Manual-review overrides: summary-derived matches checked by reading the matched
# context and judged not to be an intended disease target of the device.
# {submission_number: ([causes to remove], reason)}
OVERRIDES = {
    "K252029": (["Stroke", "Diabetes mellitus", "Atrial fibrillation and flutter"], "opportunistic CT quantification; diseases listed only as general risk context (CAC score retained -> IHD)"),
    "K233409": (["Diabetes mellitus", "Cardiomyopathy and myocarditis"], "low-EF detection; diseases listed only as patient comorbidities"),
    "K201103": (["Chronic obstructive pulmonary disease", "Parkinson's disease", "Tracheal, bronchus, and lung cancer"], "general nuclear-medicine processing workstation with many optional applications"),
    "K221680": (["Chronic obstructive pulmonary disease", "Parkinson's disease", "Tracheal, bronchus, and lung cancer"], "general nuclear-medicine processing workstation with many optional applications"),
    "P150046": (["Dermatitis", "Psoriasis"], "conditions named only as lesion-site exclusions"),
    "DEN220066": (["Stroke"], "'stroke' occurs only in the name of the NINCDS-ADRDA criteria"),
    "K250330": (["Ischemic heart disease"], "structural-heart (TAVR) planning workstation; calcium scoring is an auxiliary measurement"),
    "K213998": (["Ischemic heart disease"], "general cardiac MR/CT analysis workstation; calcium scoring is one of many measurements"),
    "K232416": (["Urinary diseases and male infertility"], "urine particle analyser; sperm is one counted particle class"),
    "K043341": (["Rheumatoid arthritis"], "ANA screen; RA named only in a list of connective-tissue diseases"),
    "K252922": (["Brain and central nervous system cancer"], "device targets brain metastases, not primary CNS cancer"),
    "K250652": (["Atrial fibrillation and flutter", "Cardiomyopathy and myocarditis", "Ischemic heart disease"], "low-EF AI-ECG; diseases listed only as at-risk populations"),
    "K232699": (["Atrial fibrillation and flutter", "Cardiomyopathy and myocarditis", "Ischemic heart disease"], "low-EF AI-ECG; diseases listed only as at-risk populations"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--causes", required=True)
    ap.add_argument("--build-extracts", metavar="PDF_DIR", default=None, help="download summary PDFs into PDF_DIR (cached) and rebuild the extracts CSV")
    a = ap.parse_args()

    dev = pd.read_csv(FDA_CSV, dtype=str).fillna("")
    causes = pd.read_csv(a.causes)["cause_name"].tolist()
    rule_causes = {r[0] for r in RULES}
    missing = rule_causes - set(causes)
    if missing:
        sys.exit(f"Rule cause names not in cause list: {missing}")

    with zipfile.ZipFile(FOICLASS_ZIP) as z:
        name = [n for n in z.namelist() if n.lower().endswith(".txt")][0]
        pc = pd.read_csv(io.BytesIO(z.read(name)), sep="|", dtype=str, encoding="latin1")
    pcname = dict(zip(pc["PRODUCTCODE"], pc["DEVICENAME"]))

    if a.build_extracts:
        fetch_pdfs(Path(a.build_extracts), dev["Submission Number"].tolist())
        build_extracts(Path(a.build_extracts), dev["Submission Number"].tolist())
    ext = pd.read_csv(EXTRACTS, dtype=str).fillna("") if EXTRACTS.exists() else pd.DataFrame(columns=["Submission Number", "extract_status", "indications_text"])
    ifu = dict(zip(ext["Submission Number"], ext["indications_text"]))
    ifu_status = dict(zip(ext["Submission Number"], ext["extract_status"]))

    mapped, basis, pcn, stat = [], [], [], []
    for _, r in dev.iterrows():
        code = r["Primary Product Code"].strip()
        a_text = f"{r['Device']} ; {pcname.get(code, '')}"
        b_text = "" if code in NO_SUMMARY_MAPPING_CODES else strip_negated(ifu_core(ifu.get(r["Submission Number"], "")))
        found = {}
        for cause, label, bl in match(a_text):
            found.setdefault(cause, []).append(("borderline:" if bl else "") + f"device_name/product_code[{label}]")
        for cause, label, bl in match(b_text):
            if cause not in found:
                found.setdefault(cause, []).append(("borderline:" if bl else "") + f"summary_indications[{label}]")
        # a cause matched only via a borderline rule while a non-borderline rule also matched stays non-borderline
        # Diabetic retinopathy and macular oedema are coded to Diabetes mellitus (GBD 2023 sequela rule).
        for c in OVERRIDES.get(r["Submission Number"], ([], ""))[0]:
            if c in found and all("summary_indications" in x for x in found[c]):
                del found[c]
        cs = [c for c in causes if c in found]
        mapped.append("|".join(cs))
        basis.append("; ".join(f"{c}: {', '.join(found[c])}" for c in cs) if cs else "unmapped: no disease-specific term in device name, product-code name, or summary indications")
        pcn.append(pcname.get(code, ""))
        stat.append(ifu_status.get(r["Submission Number"], "not_attempted"))

    out = dev.copy()
    out["product_code_name"] = pcn
    out["summary_extract_status"] = stat
    out["mapped_causes"] = mapped
    out["mapping_basis"] = basis
    out.to_csv(OUT_MAPPED, index=False)

    out["decision_date"] = pd.to_datetime(out["Date of Final Decision"], format="%m/%d/%Y", errors="coerce")
    rows = []
    for c in causes:
        m = out[out["mapped_causes"].str.split("|").apply(lambda xs: c in xs)]
        rows.append({
            "cause_name": c,
            "n_devices_total": len(m),
            "n_devices_cleared_by_2023": int((m["decision_date"] <= "2023-12-31").sum()),
            "earliest_decision_date": m["decision_date"].min().strftime("%Y-%m-%d") if len(m) else "",
        })
    pd.DataFrame(rows).to_csv(OUT_COUNTS, index=False)
    n_map = (out["mapped_causes"] != "").sum()
    print(f"devices={len(out)} mapped={n_map} causes_with_device={sum(r['n_devices_total'] > 0 for r in rows)}")


if __name__ == "__main__":
    main()
