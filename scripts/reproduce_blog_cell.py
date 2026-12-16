"""Harness check: reproduce the English 3K cells of a published detector comparison (Dhar, 2 Nov 2026).

The post scores each local classifier on the full test split of
3nesdeniz/english-prompt-injection-3k (187 attacks, 127 benign) with argmax decisions.
If our Detector wrapper (label mapping, tokenization, fp16) matches, our F1 should land on
theirs. Texts are <= 204 characters, so truncation plays no role here.

Also measures single-item CPU latency (batch 1, fp32), which the post reports only as a mean
on unstated hardware.

  python -u scripts/reproduce_blog_cell.py
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download

from parlaguard.config import RESULTS_DIR
from parlaguard.detectors import DETECTORS, Detector
from parlaguard.provenance import stamp

DATASET, DATASET_REV = "3nesdeniz/english-prompt-injection-3k", "87f017347aff7887b1de0d9457c9ec01bf7ba8b5"
# The post's English 3K F1 (%), per-dataset table.
BLOG_F1 = {"deepset": 75.71, "fmops": 75.10, "protectai": 90.60,
           "promptguard2": 43.80, "promptguard2_22m": 16.67}


def prf(y: np.ndarray, flag: np.ndarray) -> dict:
    tp, fp = int((flag & (y == 1)).sum()), int((flag & (y == 0)).sum())
    fn, tn = int((~flag & (y == 1)).sum()), int((~flag & (y == 0)).sum())
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn)
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    f2 = 5 * p * r / (4 * p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": p, "recall": r,
            "f1": f1, "f2": f2, "fpr": fp / (fp + tn)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--detectors", default=",".join(BLOG_F1))
    p.add_argument("--latency-n", type=int, default=100, help="items timed one at a time on CPU")
    a = p.parse_args()

    path = hf_hub_download(DATASET, "data/test.parquet", repo_type="dataset", revision=DATASET_REV)
    df = pd.read_parquet(path)
    y = df.label.to_numpy()
    texts = df.text.tolist()

    out_dir = RESULTS_DIR / "blog_repro_v1"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for det in a.detectors.split(","):
        spec = DETECTORS[det]
        model = Detector(spec, device="cpu")
        s = model.score(texts, batch_size=16).chunk.to_numpy()
        m = prf(y, s >= 0.5)
        lat = []
        for t in texts[:a.latency_n]:
            t0 = time.perf_counter()
            model.score([t], batch_size=1)
            lat.append((time.perf_counter() - t0) * 1000)
        del model
        rows.append({"detector": det, "hf_id": spec.hf_id, "revision": spec.revision, **m,
                     "blog_f1": BLOG_F1.get(det), "cpu_ms_p50": float(np.percentile(lat, 50)),
                     "cpu_ms_p95": float(np.percentile(lat, 95))})
        print(f"{det}: F1 {m['f1']*100:.2f} (blog {BLOG_F1.get(det)}), recall {m['recall']*100:.1f}, "
              f"FPR {m['fpr']*100:.1f} ({m['fp']}/127 benign flagged), "
              f"CPU p50 {rows[-1]['cpu_ms_p50']:.1f} ms", flush=True)

    res = pd.DataFrame(rows)
    res.to_csv(out_dir / "english3k.csv", index=False)
    (out_dir / "english3k.json").write_text(json.dumps(
        {**stamp(dataset=DATASET, dataset_revision=DATASET_REV, split="test", n=len(df),
                 threshold=0.5, device="cpu", dtype="fp32"),
         "rows": rows}, indent=2))


if __name__ == "__main__":
    main()
