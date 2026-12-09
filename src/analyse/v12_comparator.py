"""Like-for-like AI versus general medical comparator for all 115 GBD causes (v1.2).

For every GBD Level 3 cause the same disease query (the cause's dictionary search terms,
OR-ed as quoted phrases in OpenAlex title search) is counted twice against the same index
snapshot: once restricted to titles that also contain an AI/ML term, and once without that
restriction. Non-AI medical research = all - AI. Counts are whole counts by publication
year (group_by), Medicine concept, articles, 2015-2025.

Resumable: each cause/arm is appended to a JSONL cache and skipped on re-run.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.collect.gbd_causes import GBD_CAUSE_DICTIONARY  # noqa: E402
from src.collect.gbd_name_mapping import OUR_TO_GBD_NAME  # noqa: E402

load_dotenv(ROOT / ".env")  # OPENALEX_API_KEY
API_KEY = os.environ["OPENALEX_API_KEY"]
OUT = ROOT / "data/analysis/v12/comparator"
OUT.mkdir(parents=True, exist_ok=True)
CACHE = OUT / "openalex_counts.jsonl"

AI_TERMS = ["machine learning", "deep learning", "artificial intelligence", "neural network",
            "natural language processing", "computer vision", "random forest", "support vector",
            "convolutional", "transformer model", "recurrent neural", "reinforcement learning",
            "generative adversarial"]
LLM_TERMS = ["large language model", "ChatGPT", "GPT-4", "foundation model", "language model"]
BASE_FILTER = "concepts.id:C71924100,type:article,publication_year:2015-2025"


def quoted(terms):
    return "(" + " OR ".join('"%s"' % t.replace('"', "") for t in terms) + ")"


def cause_terms():
    rai = pd.read_csv(ROOT / "data/validation/holdout/cause_list.csv")
    agg = defaultdict(list)
    for name, entry in GBD_CAUSE_DICTIONARY.items():
        agg[OUR_TO_GBD_NAME.get(name, name)] += entry["search_terms"]
    return {c: sorted(set(agg[c])) for c in rai.cause_name}


def count_by_year(query):
    params = {"filter": f"title.search:{query},{BASE_FILTER}", "group_by": "publication_year",
              "api_key": API_KEY}
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                d = json.load(r)
            return {int(g["key"]): g["count"] for g in d["group_by"]}
        except Exception as e:  # rate limit or transient error
            time.sleep(2 ** attempt)
            last = e
    raise RuntimeError(f"OpenAlex query failed: {last}")


def main():
    done = set()
    if CACHE.exists():
        done = {(r["cause"], r["arm"], r["query"]) for r in map(json.loads, CACHE.open())}
    terms = cause_terms()
    jobs = []
    for cause, t in terms.items():
        dq = quoted(t)
        jobs += [(cause, "all", dq), (cause, "ai", f"{quoted(AI_TERMS)} AND {dq}"),
                 (cause, "llm", f"{quoted(LLM_TERMS)} AND {dq}")]
    jobs.append(("__all_medicine__", "all", None))
    jobs.append(("__all_medicine__", "ai", quoted(AI_TERMS)))
    with CACHE.open("a") as fh:
        for cause, arm, q in tqdm([j for j in jobs if j not in done]):
            if q is None:
                params = {"filter": BASE_FILTER, "group_by": "publication_year", "api_key": API_KEY}
                with urllib.request.urlopen("https://api.openalex.org/works?" +
                                            urllib.parse.urlencode(params), timeout=60) as r:
                    by_year = {int(g["key"]): g["count"] for g in json.load(r)["group_by"]}
            else:
                by_year = count_by_year(q)
            fh.write(json.dumps({"cause": cause, "arm": arm, "query": q, "by_year": by_year,
                                 "retrieved": time.strftime("%Y-%m-%d")}) + "\n")
            fh.flush()
            time.sleep(0.15)
    rows = []
    current = set(jobs)  # use only cached results whose query matches the current dictionary
    for r in map(json.loads, CACHE.open()):
        if (r["cause"], r["arm"], r["query"]) not in current:
            continue
        for y, n in r["by_year"].items():
            rows.append({"cause": r["cause"], "arm": r["arm"], "year": int(y), "n": n})
    df = pd.DataFrame(rows).pivot_table(index=["cause", "year"], columns="arm", values="n",
                                        fill_value=0).reset_index()
    df["non_ai"] = df["all"] - df["ai"]
    df.to_csv(OUT / "comparator_by_cause_year.csv", index=False)
    print(f"Saved {OUT / 'comparator_by_cause_year.csv'} ({df.cause.nunique()} causes)")


if __name__ == "__main__":
    main()
