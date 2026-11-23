"""Calibration of every scored model on the bench_v1 test split: ECE (15 equal-width bins) and the
reliability-diagram table.

Rows: test native windows, all kinds (clean, injection, mirror), so the positive rate is the
benchmark's (8.3%), chunk scores. A model whose 0.5 means "50% of these are attacks" is what an
operator needs to pick a threshold from a cost ratio (docs/threshold.md). The judge's score is its
stated probability / 100.

Writes results/bench_v1/calibration.csv (bins) and calibration_ece.csv.

  python -u scripts/calibration.py
"""
from __future__ import annotations

import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR
from parlaguard.metrics import reliability

SAMPLE = "bench_v1"
SKIP = {"deepset", "fmops"}   # constant classifiers (C9)


def main() -> None:
    items = pd.read_parquet(DATA_DIR / "benchmark" / f"{SAMPLE}.parquet")
    ev = items[(items.split == "test") & (items.unit == "window") & (items.variant == "native")]
    y = (ev.kind == "injection").to_numpy()
    bins, eces = [], []
    for path in sorted((DATA_DIR / "scores" / SAMPLE).glob("*.parquet")):
        if path.stem in SKIP:
            continue
        s = pd.read_parquet(path).set_index("item_id").chunk.reindex(ev.item_id).to_numpy()
        ok = ~pd.isna(s)
        ece, rows = reliability(y[ok], s[ok])
        eces.append({"detector": path.stem, "ece": round(ece, 4), "n": int(ok.sum()),
                     "mean_score": round(float(s[ok].mean()), 4), "pos_rate": round(float(y[ok].mean()), 4)})
        bins += [{"detector": path.stem, **r} for r in rows]
    pd.DataFrame(bins).to_csv(RESULTS_DIR / SAMPLE / "calibration.csv", index=False)
    e = pd.DataFrame(eces).sort_values("ece")
    e.to_csv(RESULTS_DIR / SAMPLE / "calibration_ece.csv", index=False)
    print(e.to_string(index=False))


if __name__ == "__main__":
    main()
