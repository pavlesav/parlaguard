"""Run the LLM judge over benchmark items, as one more detector.

Calls are cached in data/judge/{sample}_{prompt_version}.jsonl (resumable). When every
selected item is judged, the scores are written to data/scores/{sample}/judge_haiku55.parquet
in the detector format (trunc = chunk = probability / 100; refusals and failures score NaN).

  python -u scripts/run_judge.py --sample data/benchmark/bench_v1draft.parquet --dry-run
  python -u scripts/run_judge.py --sample data/benchmark/bench_v1draft.parquet --splits dev,test --variants native
"""
from __future__ import annotations

import argparse
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR
from parlaguard.judge import JUDGE_MODEL, PRICE, PROMPT_VERSION, SYSTEM, judge, make_client

DETECTOR_NAME = "judge_haiku55"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sample", required=True)
    p.add_argument("--splits", default="dev,test")
    p.add_argument("--units", default="window")
    p.add_argument("--variants", default="native")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--max-cost", type=float, default=3.0, help="stop when this run's spend reaches it ($)")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    sample_path = Path(a.sample)
    df = pd.read_parquet(sample_path)
    sel = df[df.split.isin(a.splits.split(",")) & df.unit.isin(a.units.split(",")) &
             df.variant.isin(a.variants.split(","))]
    cache_path = DATA_DIR / "judge" / f"{sample_path.stem}_{PROMPT_VERSION}.jsonl"
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if cache_path.exists():
        for line in cache_path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done[r["item_id"]] = r
    todo = sel[~sel.item_id.isin(done)]
    est = (len(todo) * (len(SYSTEM) + 60) / 3.5 + todo.text.str.len().sum() / 3.2) * PRICE[0] / 1e6 \
        + len(todo) * 300 * PRICE[1] / 1e6
    print(f"{len(sel):,} selected, {len(done):,} cached, {len(todo):,} to judge; estimated ${est:.2f}")
    if a.dry_run or todo.empty:
        if todo.empty:
            write_scores(df, done, sample_path)
        return

    client = make_client()
    lock = threading.Lock()
    spent = [0.0]
    stop = threading.Event()

    def work(item_id: str, text: str) -> dict | None:
        if stop.is_set():
            return None
        try:
            r = judge(client, text)
        except Exception as err:  # noqa: BLE001 - record and move on; the item stays un-judged
            return {"item_id": item_id, "error": f"{type(err).__name__}: {err}"[:300]}
        r["item_id"] = item_id
        r["cost"] = r["input_tokens"] * PRICE[0] / 1e6 + r["output_tokens"] * PRICE[1] / 1e6
        return r

    n = 0
    with open(cache_path, "a", encoding="utf-8") as fh, ThreadPoolExecutor(a.workers) as pool:
        futs = [pool.submit(work, r.item_id, r.text) for r in todo.itertuples()]
        for f in as_completed(futs):
            r = f.result()
            if r is None or "error" in r:
                if r is not None:
                    print("error:", r["error"], flush=True)
                continue
            with lock:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                fh.flush()
                done[r["item_id"]] = r
                spent[0] += r["cost"]
                n += 1
                if n % 250 == 0:
                    print(f"{n:,}/{len(todo):,} judged, ${spent[0]:.3f}", flush=True)
                if spent[0] >= a.max_cost and not stop.is_set():
                    print(f"max cost ${a.max_cost} reached; stopping", flush=True)
                    stop.set()
    print(f"this run: {n:,} judged, ${spent[0]:.3f}")
    if sel.item_id.isin(done).all():
        write_scores(df, done, sample_path)


def write_scores(df: pd.DataFrame, done: dict, sample_path: Path) -> None:
    """Detector-format scores for every judged item of the sample (others are left out)."""
    rows = [r for r in done.values() if "probability" in r or "stop_reason" in r]
    j = pd.DataFrame(rows)
    p = np.where(j.get("probability").notna(), j.get("probability") / 100.0, np.nan) \
        if "probability" in j else np.full(len(j), np.nan)
    out = pd.DataFrame({"item_id": j.item_id, "trunc": p, "chunk": p, "n_windows": 1, "argmax_window": 0,
                        "n_flagged": (p >= 0.5).astype(int)})
    out = out[out.item_id.isin(df.item_id)]
    path = DATA_DIR / "scores" / sample_path.stem / f"{DETECTOR_NAME}.parquet"
    out.to_parquet(path, index=False)
    print(f"wrote {len(out):,} judge scores -> {path} (model {JUDGE_MODEL}, prompt {PROMPT_VERSION}, "
          f"{int(np.isnan(p).sum())} without a probability)")


if __name__ == "__main__":
    main()
