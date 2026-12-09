"""Draw the fresh hold-out validation sample for the revised (frozen) disease mapper.

Stratified random sample from the current mapped corpus: 200 papers the revised mapper
assigned at least one cause and 200 it left unmapped. Papers drawn into any earlier
validation sample (mapping or AI-filter) are excluded, so no title used to revise the
dictionary can reappear. Outputs (this folder):
  holdout_sample_blind.csv   hid, title (all the reference coder sees)
  holdout_sample_key.csv     hid, openalex_id, title, year, is_mapped, gbd_causes
  frozen_hashes.txt          SHA-256 of the mapper source and corpus at sampling time
"""
import hashlib
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SEED, N_PER_STRATUM = 20261207, 200

corpus = pd.read_parquet(ROOT / "data/openalex/medical_ai_2015_2025_mapped.parquet",
                         columns=["openalex_id", "title", "year", "gbd_causes"])
prior = set(pd.read_csv(HERE.parent / "development/mapping_sample_key.csv").openalex_id) | set(
    pd.read_csv(HERE.parent / "development/aifilter_sample.csv").openalex_id)
frame = corpus[~corpus.openalex_id.isin(prior) & corpus.title.notna()].copy()
frame["is_mapped"] = frame.gbd_causes.fillna("").str.len() > 0
key = pd.concat([frame[frame.is_mapped].sample(N_PER_STRATUM, random_state=SEED),
                 frame[~frame.is_mapped].sample(N_PER_STRATUM, random_state=SEED)])
key = key.sample(frac=1, random_state=SEED).reset_index(drop=True)
key.insert(0, "hid", [f"H{i:03d}" for i in range(len(key))])
key[["hid", "openalex_id", "title", "year", "is_mapped", "gbd_causes"]].to_csv(
    HERE / "holdout_sample_key.csv", index=False)
key[["hid", "title"]].to_csv(HERE / "holdout_sample_blind.csv", index=False)

files = ["src/collect/disease_mapper.py", "src/collect/gbd_name_mapping.py",
         "src/collect/gbd_causes.py", "data/openalex/medical_ai_2015_2025_mapped.parquet"]
with open(HERE / "frozen_hashes.txt", "w") as f:
    for p in files:
        f.write(f"{hashlib.sha256((ROOT / p).read_bytes()).hexdigest()}  {p}\n")
print(f"frame {len(frame)} (excluded {len(corpus) - len(frame)}); sample {len(key)}, "
      f"mapped {int(key.is_mapped.sum())}")
