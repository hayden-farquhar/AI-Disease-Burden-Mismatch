"""Harvest the medical AI corpus from OpenAlex and map each paper to GBD 2023 Level 3 causes.

Step 1 (harvest): title search for AI/ML terms, restricted to the OpenAlex Medicine concept,
articles published 2015-2025 (see openalex_client.py). Writes
data/openalex/medical_ai_works_2015_2025.parquet (about 2-3 hours; not included, because
OpenAlex is a living index and a fresh harvest will differ slightly from ours).

Step 2 (map): applies the dictionary mapper (disease_mapper.py, gbd_causes.py,
gbd_name_mapping.py) to every title and writes data/openalex/medical_ai_2015_2025_mapped.parquet.

The mapped corpus used in the paper is included (OpenAlex concept and topic columns dropped to
keep the file small; no analysis script reads them), so the analysis can be reproduced without
re-harvesting. Re-mapping our harvest with this mapper reproduces the included cause assignments
exactly.

Usage: python -m src.collect.build_corpus [--map-only]
"""
import argparse
from pathlib import Path

import pandas as pd

from src.collect.disease_mapper import map_dataframe
from src.collect.openalex_client import collect_all_to_parquet

OA = Path(__file__).resolve().parents[2] / "data" / "openalex"
WORKS = OA / "medical_ai_works_2015_2025.parquet"
MAPPED = OA / "medical_ai_2015_2025_mapped.parquet"

ap = argparse.ArgumentParser()
ap.add_argument("--map-only", action="store_true", help="skip the harvest; map an existing works file")
args = ap.parse_args()

if not args.map_only and not WORKS.exists():
    collect_all_to_parquet()
df = map_dataframe(pd.read_parquet(WORKS))
df.drop(columns=["concepts_json", "topics"], errors="ignore").to_parquet(MAPPED, index=False)
print(f"Mapped {int(df.is_mapped.sum()):,}/{len(df):,} papers -> {MAPPED}")
