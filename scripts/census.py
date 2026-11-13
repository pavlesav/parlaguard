"""E5 corpus census: score every speech with a detector, native and English MT.

For each detector x country x variant, speeches are processed in parts of PART_SIZE in
parquet row order, and each part is written to
data/census/{detector}/{country}_{variant}/part_{i:04d}.parquet
(id, trunc, chunk, n_windows, argmax_window, n_flagged). A part that exists is skipped,
so the job resumes after an interruption. Text is cleaned exactly as in the FPR sample.

  python -u scripts/census.py --detectors wolf,modernguard
  python -u scripts/census.py --detectors wolf --countries HR --limit-parts 1   # quick test
"""
from __future__ import annotations

import argparse
import math
import time

import pandas as pd

from parlaguard.config import DATA_DIR
from parlaguard.corpus import clean_text, load_speeches
from parlaguard.detectors import DETECTORS, Detector

PART_SIZE = 20_000
HAS_MT = {"HR", "RS", "BA"}
DEFAULT_COUNTRIES = "HR,RS,BA,GB"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--detectors", default="wolf,modernguard")
    p.add_argument("--countries", default=DEFAULT_COUNTRIES)
    p.add_argument("--variants", default="native,en_mt")
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--limit-parts", type=int, default=None, help="stop after N new parts (testing)")
    a = p.parse_args()

    new_parts = 0
    for det in a.detectors.split(","):
        model = None  # load lazily: a fully done detector costs nothing
        for cc in a.countries.split(","):
            for variant in a.variants.split(","):
                if variant == "en_mt" and cc not in HAS_MT:
                    continue
                out_dir = DATA_DIR / "census" / det / f"{cc}_{variant}"
                out_dir.mkdir(parents=True, exist_ok=True)
                df = load_speeches(cc, columns=["id", "text"], english=variant == "en_mt")
                col = "text_en" if variant == "en_mt" else "text"
                n_parts = math.ceil(len(df) / PART_SIZE)
                for i in range(n_parts):
                    path = out_dir / f"part_{i:04d}.parquet"
                    if path.exists():
                        continue
                    if a.limit_parts is not None and new_parts >= a.limit_parts:
                        return
                    if model is None:
                        model = Detector(DETECTORS[det])
                    part = df.iloc[i * PART_SIZE:(i + 1) * PART_SIZE]
                    texts = [clean_text(t) if isinstance(t, str) else "" for t in part[col]]
                    t0 = time.time()
                    sc = model.score(texts, batch_size=a.batch_size)
                    sc.insert(0, "id", part.id.values)
                    sc["empty"] = [len(t) == 0 for t in texts]
                    tmp = path.with_suffix(".tmp")
                    sc.to_parquet(tmp, index=False)
                    tmp.replace(path)
                    new_parts += 1
                    print(f"{time.strftime('%H:%M:%S')} {det} {cc}_{variant} part {i + 1}/{n_parts}: "
                          f"{len(part):,} speeches, {int(sc.n_windows.sum()):,} windows, "
                          f"{time.time() - t0:.0f}s, flag {100 * (sc.chunk >= 0.5).mean():.1f}%",
                          flush=True)
        del model


if __name__ == "__main__":
    main()
