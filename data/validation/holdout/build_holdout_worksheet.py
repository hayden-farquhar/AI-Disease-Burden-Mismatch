"""Build the author adjudication worksheet for the hold-out validation disagreements.

Same layout and blinding as the first review (author_review/build_author_review_worksheet.py).
The coding rules are now fixed (the author's decisions from the first review) and are shown
for reference only.

Each disagreement case shows two cause sets, labelled Coding A and Coding B. One is the
dictionary mapper's output and the other is the blind title-level reference code. Which is
which is randomised per case (seed below) and kept in a separate key file, so the
adjudicator cannot defer to either source. Coder notes are withheld for the same reason.

Outputs (this folder):
  holdout_review_worksheet.xlsx   the workbook to fill in
  holdout_review_key.csv          hidden A/B-to-source key (do not open before finishing)
"""
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SEED = 20261208
N_SPOT = 20

scored = pd.read_csv(HERE / "holdout_scored.csv")
scored["m"] = scored.mapper.apply(eval)
scored["r"] = scored.ref.apply(eval)
causes = pd.read_csv(ROOT / "data/validation/holdout/cause_list.csv")[
    ["cause_name", "level1", "level2"]].sort_values(["level1", "level2", "cause_name"])

rng = np.random.default_rng(SEED)
dis = scored[scored.m != scored.r].copy().reset_index(drop=True)
dis["a_is_mapper"] = rng.random(len(dis)) < 0.5
fmt = lambda s: "; ".join(sorted(s)) if s else "(no cause)"
dis["coding_a"] = [fmt(m if f else r) for m, r, f in zip(dis.m, dis.r, dis.a_is_mapper)]
dis["coding_b"] = [fmt(r if f else m) for m, r, f in zip(dis.m, dis.r, dis.a_is_mapper)]
dis = dis.sample(frac=1, random_state=SEED).reset_index(drop=True)  # shuffle row order
dis["case"] = [f"D{i + 1:02d}" for i in range(len(dis))]

agree = scored[(scored.m == scored.r)]
spot = pd.concat([
    agree[agree.m.str.len() > 0].sample(15, random_state=SEED),
    agree[agree.m.str.len() == 0].sample(5, random_state=SEED),
]).sample(frac=1, random_state=SEED).reset_index(drop=True)
spot["case"] = [f"S{i + 1:02d}" for i in range(len(spot))]
spot["agreed"] = spot.m.apply(fmt)

key = pd.concat([
    dis[["case", "hid", "a_is_mapper"]].assign(kind="disagreement"),
    spot[["case", "hid"]].assign(kind="spot_check", a_is_mapper=pd.NA),
])
key.to_csv(HERE / "holdout_review_key.csv", index=False)

HEAD = Font(bold=True, color="FFFFFF")
HEADFILL = PatternFill("solid", fgColor="0072B2")
INFILL = PatternFill("solid", fgColor="FFF4D6")
WRAP = Alignment(wrap_text=True, vertical="top")


def header(ws, cols, widths):
    ws.append(cols)
    for i, w in enumerate(widths, 1):
        c = ws.cell(row=1, column=i)
        c.font, c.fill, c.alignment = HEAD, HEADFILL, WRAP
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "C2"


def dv(ws, formula, rng_ref):
    v = DataValidation(type="list", formula1=formula, allow_blank=True)
    v.error, v.showErrorMessage = "Choose from the list", True
    ws.add_data_validation(v)
    v.add(rng_ref)


wb = Workbook()

# Disagreements
ws = wb.active
ws.title = "Disagreements"
cols = ["Case", "Year", "Title", "OpenAlex record", "Coding A", "Coding B",
        "Decision", "Final causes (if Other)", "Not medical", "Not AI",
        "Abstract consulted", "Confidence", "Comment"]
header(ws, cols, [7, 6, 60, 14, 30, 30, 14, 34, 9, 9, 10, 11, 40])
for _, r in dis.iterrows():
    ws.append([r.case, int(r.year), r.title, "open", r.coding_a, r.coding_b,
               None, None, None, None, None, None, None])
    row = ws.max_row
    ws.cell(row=row, column=4).hyperlink = r.openalex_id
    ws.cell(row=row, column=4).style = "Hyperlink"
n = ws.max_row
for row in ws.iter_rows(min_row=2, max_row=n):
    for c in row:
        c.alignment = WRAP
    for c in row[6:]:
        c.fill = INFILL
dv(ws, '"A correct,B correct,Other"', f"G2:G{n}")
dv(ws, '"Y,N"', f"I2:K{n}")
dv(ws, '"High,Medium,Low"', f"L2:L{n}")

# Optional spot-check of agreements
sp = wb.create_sheet("Agreement spot-check")
header(sp, ["Case", "Year", "Title", "OpenAlex record", "Both codings gave",
            "Correct?", "Final causes (if No)", "Not medical", "Not AI", "Comment"],
       [7, 6, 60, 14, 34, 10, 34, 9, 9, 40])
for _, r in spot.iterrows():
    sp.append([r.case, int(r.year), r.title, "open", r.agreed, None, None, None, None, None])
    sp.cell(row=sp.max_row, column=4).hyperlink = r.openalex_id
    sp.cell(row=sp.max_row, column=4).style = "Hyperlink"
m = sp.max_row
for row in sp.iter_rows(min_row=2, max_row=m):
    for c in row:
        c.alignment = WRAP
    for c in row[5:]:
        c.fill = INFILL
dv(sp, '"Yes,No"', f"F2:F{m}")
dv(sp, '"Y,N"', f"H2:I{m}")

# Cause list
cl = wb.create_sheet("Cause list (115)")
header(cl, ["GBD Level 3 cause (copy exactly)", "Level 2", "Level 1"], [48, 42, 52])
for _, r in causes.iterrows():
    cl.append([r.cause_name, r.level2, r.level1])
cl.freeze_panes = "A2"

# Fixed coding rules (reference only)
rd = wb.create_sheet("Coding rules (fixed)")
header(rd, ["Situation", "Rule (fixed from the first review)"], [44, 90])
for a, b in [
    ("Condition the study is about", "Code the disease of the patients, images or records analysed; not context, stratifier, setting or comparison group."),
    ("Outside the 115 causes", "No cause (for example non-melanoma skin cancer, neuroblastoma, meningioma)."),
    ("Generic disease group", "No cause (cardiovascular/heart/cardiac disease, arrhythmia, cancer, tumour, lung disease, skin lesions, chest X-ray findings, musculoskeletal disorders)."),
    ("Skin cancer, type not stated", "No cause; melanoma only if named."),
    ("Diabetic retinopathy / macular oedema / diabetic foot", "Diabetes mellitus."),
    ("Diabetic kidney disease", "Chronic kidney disease."),
    ("Keratoconus, glaucoma, cataract, AMD, other specific eye conditions", "Blindness and vision loss."),
    ("Heart failure", "No cause, unless the underlying cause is named."),
    ("Not GBD causes (sepsis, sleep apnoea, pressure injury, mpox)", "No cause."),
    ("Anatomical or physiological work with no disease", "No cause."),
    ("Several conditions as objects of study", "Code all of them."),
]:
    rd.append([a, b])
for row in rd.iter_rows(min_row=2):
    for c in row:
        c.alignment = WRAP

wb.save(HERE / "holdout_review_worksheet.xlsx")
print(f"{len(dis)} disagreements, {len(spot)} spot-check cases; "
      f"A=mapper in {int(dis.a_is_mapper.sum())} cases")
