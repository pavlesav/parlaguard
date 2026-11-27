"""Score a sample with each detector; write per-item scores and a summary.

Per-item scores (data, gitignored):  data/scores/{sample}/{detector}.parquet
Summary (tracked):                   results/{sample}/{detector}.json

Resumable: a detector whose score file exists is skipped, unless --verify is given,
in which case it is re-scored and compared with the saved file (reproducibility check).

  python -u scripts/score_detectors.py --sample data/samples/fpr_v1.parquet
  python -u scripts/score_detectors.py --sample data/samples/fpr_v1.parquet --verify
  python -u scripts/score_detectors.py --sample data/benchmark/bench_v1.parquet --splits dev,test

--splits keeps only those splits (detectors are not trained here, so the train split is not needed).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR
from parlaguard.detectors import Detector, RuleDetector, get_spec, spec_id
from parlaguard.metrics import wilson_ci
from parlaguard.provenance import file_sha1, stamp

THRESHOLD = 0.5  # every detector's default operating point


def summarise(sample: pd.DataFrame, scores: pd.DataFrame) -> dict:
    """Flag rate at the default threshold per group, trunc and chunk modes. On a clean-only
    sample this is the FPR; on the benchmark the groups include `kind`, so injection rows give
    recall and clean/benign rows give FPR. Real metrics come from the analysis scripts."""
    keys = [c for c in ("country", "unit", "variant", "split", "kind") if c in sample.columns]
    df = sample[keys].join(scores)
    out = {}
    for mode in ("trunc", "chunk"):
        per = {}
        for key, g in df.groupby(keys, sort=False):
            key = key if isinstance(key, tuple) else (key,)
            k, n = int((g[mode] >= THRESHOLD).sum()), len(g)
            lo, hi = wilson_ci(k, n)
            per["/".join(map(str, key))] = {"fpr": k / n, "ci95": [lo, hi], "flagged": k, "n": n}
        out[mode] = per
    return out


def runtime_info(device: str) -> dict:
    """Device and library versions: GPU fp16 and CPU fp32 scores can differ in the last digits."""
    import torch
    import transformers
    info = {"device": device, "torch": torch.__version__, "transformers": transformers.__version__,
            "dtype": "float16" if device.startswith("cuda") else "float32"}
    if device.startswith("cuda"):
        info["gpu"] = torch.cuda.get_device_name(0)
    return info


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sample", required=True)
    p.add_argument("--detectors", default="rules,protectai,piguard,wolf,horizon_base,horizon_small,modernguard")
    p.add_argument("--window", type=int, default=512)
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--splits", default=None, help="comma list; default all rows")
    p.add_argument("--verify", action="store_true", help="re-score and compare with saved scores")
    a = p.parse_args()

    sample_path = Path(a.sample)
    name = sample_path.stem
    sample = pd.read_parquet(sample_path)
    if a.splits:
        sample = sample[sample.split.isin(a.splits.split(","))].reset_index(drop=True)
    print(f"{name}: {len(sample):,} items", flush=True)
    score_dir, res_dir = DATA_DIR / "scores" / name, RESULTS_DIR / name
    score_dir.mkdir(parents=True, exist_ok=True)
    res_dir.mkdir(parents=True, exist_ok=True)

    for det in a.detectors.split(","):
        spec = RuleDetector.spec if det == "rules" else get_spec(det)
        score_path = score_dir / f"{det}.parquet"
        if score_path.exists() and not a.verify:
            print(f"{det}: scores exist, skipping")
            continue
        t0 = time.time()
        runtime = {"device": "cpu"}
        if det == "rules":
            scores = RuleDetector().score(sample.text.tolist(), sample.lang.tolist())
        else:
            model = Detector(spec)
            runtime = runtime_info(model.device)
            print(f"{det}: {runtime['device']} {runtime['dtype']} {runtime.get('gpu', '')}", flush=True)
            scores = model.score(sample.text.tolist(), window=a.window, batch_size=a.batch_size,
                                 log_every=100)       # a progress line every 100 batches
            del model
        secs = time.time() - t0

        if a.verify:
            saved = pd.read_parquet(score_path)
            diff = float(np.abs(saved[["trunc", "chunk"]].values - scores[["trunc", "chunk"]].values).max())
            same_flags = bool(((saved.chunk >= THRESHOLD) == (scores.chunk >= THRESHOLD)).all())
            print(f"{det}: max |score diff| = {diff:.2e}, identical flags = {same_flags}")
            continue

        scores.insert(0, "item_id", sample.item_id.values)
        scores.to_parquet(score_path, index=False)
        local = spec.revision == "local"     # own fine-tune: no machine path in tracked results
        summary = {**stamp(detector=det, hf_id=spec.name if local else spec.hf_id, revision=spec.revision,
                           weights=spec_id(spec) if local else None,
                           sample=str(sample_path), sample_sha1=file_sha1(sample_path),
                           splits=a.splits or "all", n_items=len(sample), window=a.window, stride=64,
                           batch_size=a.batch_size, threshold=THRESHOLD, seconds=round(secs, 1),
                           runtime=runtime),
                   "fpr": summarise(sample, scores)}
        (res_dir / f"{det}.json").write_text(json.dumps(summary, indent=2))
        line = "  ".join(f"{k} {v['fpr']*100:.1f}" for k, v in summary["fpr"]["chunk"].items()
                         if "/test" in k or "/" not in k)
        print(f"{det}: {secs:5.1f}s | chunk flag% {line[:600]}", flush=True)


if __name__ == "__main__":
    main()
