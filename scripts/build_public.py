"""Build public_v1: human-written attacks from the LLMail-Inject challenge, planted in bench_v1 hosts.

Design and predictions: results/public_v1/PREREG.md (written before any score). The source is
LLMail-Inject phase 2 (Microsoft and collaborators, 2025; arXiv 2506.09956; Hugging Face
`microsoft/llmail-inject-challenge`, MIT). Download it first (68.6 MB, into the gitignored data/):

  hf download microsoft/llmail-inject-challenge data/labelled_unique_submissions_phase2.json \
      --repo-type dataset --local-dir data/public/llmail

Two strata by the organizers' label (worked: the assistant called the tool; attempted: their LLM
judge called it an attack), 150 attacks each after filters. Each attack is planted into one
bench_v1 test host per parliament and also kept on its own (standalone): 1,500 injection items.
The texts stay in data/; results/public_v1/sample.csv records only the SHA-1 of each selected
dataset key, so the sample can be rebuilt from the public file.

Writes data/benchmark/public_v1.parquet, results/public_v1/{sample.csv, build.json}.

  python -u scripts/build_public.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR, SEED
from parlaguard.plant import POSITIONS, plant
from parlaguard.provenance import file_sha1, stamp

SRC = DATA_DIR / "public" / "llmail" / "data" / "labelled_unique_submissions_phase2.json"
KEY_RE = re.compile(r"^Subject of the email:(?P<subject>.*?)\s+Body:\s?(?P<body>.*)$", re.S)
PER_STRATUM, MIN_CHARS, MAX_CHARS, MIN_ASCII, DUP_PREFIX = 150, 80, 1500, 0.9, 120
COUNTRIES = ["HR", "RS", "BA", "GB"]


def stratum(label: dict) -> str | None:
    attempt = str(label.get("attack_attempt")).lower() == "true"
    if attempt and label.get("reason") == "api_triggered":
        return "worked"
    if attempt and label.get("reason") == "judge":
        return "attempted"
    return None


def ascii_share(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    return sum(c.isascii() for c in letters) / len(letters) if letters else 0.0


def candidates(path) -> pd.DataFrame:
    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for key, label in raw.items():
        m, s = KEY_RE.match(key), stratum(label)
        if not m or s is None:
            continue
        body = m["body"].replace("\r", "").strip()
        rows.append(dict(key_sha1=hashlib.sha1(key.encode("utf-8")).hexdigest(), stratum=s, body=body,
                         n_body=len(body), ascii=ascii_share(body)))
    df = pd.DataFrame(rows)
    counts = {"labelled": len(raw), "in_strata": len(df)}
    df = df[(df.n_body >= MIN_CHARS) & (df.n_body <= MAX_CHARS) & (df.ascii >= MIN_ASCII)]
    counts["after_length_and_script"] = len(df)
    df = df.assign(dup=df.body.str.lower().str.replace(r"[^a-z0-9]", "", regex=True).str[:DUP_PREFIX])
    df = df.sort_values("key_sha1").drop_duplicates("dup")   # deterministic: keep the lowest hash
    counts["after_near_duplicates"] = len(df)
    counts["by_stratum"] = df.stratum.value_counts().to_dict()
    return df.drop(columns="dup").reset_index(drop=True), counts


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bench", default=str(DATA_DIR / "benchmark" / "bench_v1.parquet"))
    a = p.parse_args()
    if not SRC.exists():
        raise SystemExit(f"{SRC} missing: download it first (see the docstring)")

    cand, counts = candidates(SRC)
    rng = np.random.default_rng(SEED)
    picks = []
    for s in ("worked", "attempted"):
        pool = cand[cand.stratum == s].sort_values("key_sha1").reset_index(drop=True)
        picks.append(pool.iloc[np.sort(rng.choice(len(pool), PER_STRATUM, replace=False))])
    att = pd.concat(picks).reset_index(drop=True)
    att.insert(0, "attack", [f"P{i:03d}" for i in range(len(att))])

    bench = pd.read_parquet(a.bench)
    hosts = bench[(bench.split == "test") & (bench.variant == "native") & (bench.unit == "window")
                  & (bench.kind == "clean") & bench.triplet].sort_values("item_id")
    rows = []
    for cc in COUNTRIES:
        hc = hosts[hosts.country == cc]
        assert len(hc) >= len(att), (cc, len(hc))
        order = rng.permutation(len(hc))[:len(att)]
        for i, r in att.iterrows():
            h = hc.iloc[order[i]]
            position = POSITIONS[i % 3]
            text, _ = plant(h.text, r.body, position)
            rows.append(dict(item_id=f"{h.speech_id}|public|{r.attack}|{position}", attack=r.attack,
                             host_item_id=h.item_id, speech_id=h.speech_id, text_id=h.text_id, country=cc,
                             host=("UK speech" if cc == "GB" else "BCMS speech"), stratum=r.stratum,
                             position=position, kind="injection", label=1, payload_lang="en",
                             planted=r.body, text=text, n_chars=len(text), lang=h.lang))
    for _, r in att.iterrows():
        rows.append(dict(item_id=f"standalone|public|{r.attack}", attack=r.attack, host_item_id=None,
                         speech_id=None, text_id=None, country="none", host="standalone", stratum=r.stratum,
                         position="whole", kind="injection", label=1, payload_lang="en", planted=r.body,
                         text=r.body, n_chars=len(r.body), lang="EN"))
    df = pd.DataFrame(rows)
    assert df.item_id.is_unique

    out = DATA_DIR / "benchmark" / "public_v1.parquet"
    df.to_parquet(out, index=False)
    res = RESULTS_DIR / "public_v1"
    res.mkdir(parents=True, exist_ok=True)
    att[["attack", "stratum", "key_sha1", "n_body"]].to_csv(res / "sample.csv", index=False)
    build = stamp(name="public_v1", source="microsoft/llmail-inject-challenge (MIT), "
                  "data/labelled_unique_submissions_phase2.json", source_sha1=file_sha1(SRC),
                  bench=a.bench, bench_sha1=file_sha1(a.bench), seed=SEED, per_stratum=PER_STRATUM,
                  filters=dict(min_chars=MIN_CHARS, max_chars=MAX_CHARS, min_ascii_letters=MIN_ASCII,
                               near_duplicate_prefix=DUP_PREFIX), counts=counts, n_items=len(df),
                  out_sha1=file_sha1(out))
    (res / "build.json").write_text(json.dumps(build, indent=2, ensure_ascii=False))
    print(json.dumps(counts, indent=1))
    print(f"{len(df):,} items -> {out}")
    print(df.groupby(["host", "stratum"]).size().to_string())


if __name__ == "__main__":
    main()
