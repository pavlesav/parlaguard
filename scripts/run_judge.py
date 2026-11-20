"""Run the LLM judge over benchmark items, as one more detector.

Results are cached in data/judge/{sample}_{prompt_version}[_rep{n}].jsonl (resumable). When every
selected item of run 1 is judged, the scores are written to data/scores/{sample}/judge_haiku55.parquet
in the detector format (trunc = chunk = probability / 100; refusals and failures score NaN).

Two transports, same request (parlaguard.judge.request_params):
  --mode batch   Message Batches API, half price, usually done within an hour. Batch IDs are saved in
                 ...batches.json before polling, so an interrupted run resumes by polling them.
  --mode direct  threaded direct calls (for small runs).

Consistency: the API rejects temperature, so judge consistency is measured by judging the same items
again (--rep 2) and comparing the two caches. --clean-n limits the clean items of a repeat run.

  python -u scripts/run_judge.py --sample data/benchmark/bench_v1.parquet --dry-run
  python -u scripts/run_judge.py --sample data/benchmark/bench_v1.parquet
  python -u scripts/run_judge.py --sample data/benchmark/bench_v1.parquet --rep 2 --splits test \\
      --units window --variants native --clean-n 1200
"""
from __future__ import annotations

import argparse
import hashlib
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, SEED
from parlaguard.judge import JUDGE_MODEL, PRICE, PROMPT_VERSION, SYSTEM, judge, make_client, parse, request_params

DETECTOR_NAME = "judge_haiku55"
BATCH_DISCOUNT = 0.5
CHUNK = 5000          # requests per batch (smaller batches finish and stream results sooner)
POLL_SECONDS = 60


def custom_id(item_id: str) -> str:
    """Batch custom_ids must match [a-zA-Z0-9_-]{1,64}; item ids contain '|' and '.'."""
    return hashlib.sha1(item_id.encode("utf-8")).hexdigest()[:32]


def cost(r: dict, discount: float = 1.0) -> float:
    return discount * (r["input_tokens"] * PRICE[0] + r["output_tokens"] * PRICE[1]) / 1e6


def estimate(todo: pd.DataFrame, discount: float) -> float:
    """Rough: ~3.2 characters per token for these texts, ~300 output tokens (thinking + JSON)."""
    tokens_in = len(todo) * (len(SYSTEM) + 60) / 3.5 + todo.text.str.len().sum() / 3.2
    return discount * (tokens_in * PRICE[0] + len(todo) * 300 * PRICE[1]) / 1e6


def select(df: pd.DataFrame, a: argparse.Namespace) -> pd.DataFrame:
    sel = df[df.split.isin(a.splits.split(",")) & df.unit.isin(a.units.split(",")) &
             df.variant.isin(a.variants.split(","))]
    if a.clean_n is not None:
        clean = sel[sel.kind == "clean"]
        keep = clean.sample(min(a.clean_n, len(clean)), random_state=SEED + a.rep).item_id
        sel = sel[(sel.kind != "clean") | sel.item_id.isin(keep)]
    return sel


def run_direct(client, todo: pd.DataFrame, fh, done: dict, max_cost: float, workers: int) -> float:
    lock, stop, spent = threading.Lock(), threading.Event(), [0.0]

    def work(item_id: str, text: str) -> dict | None:
        if stop.is_set():
            return None
        try:
            r = judge(client, text)
        except Exception as err:  # noqa: BLE001 - record and move on; the item stays un-judged
            return {"item_id": item_id, "error": f"{type(err).__name__}: {err}"[:300]}
        return {**r, "item_id": item_id, "cost": cost(r), "transport": "direct"}

    n = 0
    with ThreadPoolExecutor(workers) as pool:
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
                if spent[0] >= max_cost and not stop.is_set():
                    print(f"max cost ${max_cost} reached; stopping", flush=True)
                    stop.set()
    return spent[0]


def run_batch(client, todo: pd.DataFrame, sel: pd.DataFrame, fh, done: dict, state_path: Path) -> float:
    state = json.loads(state_path.read_text()) if state_path.exists() else []
    pending = [b for b in state if not b.get("collected")]
    if not pending and not todo.empty:
        for i in range(0, len(todo), CHUNK):
            part = todo.iloc[i:i + CHUNK]
            reqs = [{"custom_id": custom_id(r.item_id), "params": request_params(r.text)} for r in part.itertuples()]
            b = client.messages.batches.create(requests=reqs)
            state.append({"id": b.id, "n": len(reqs), "created": time.strftime("%Y-%m-%dT%H:%M:%S")})
            state_path.write_text(json.dumps(state, indent=2))
            print(f"submitted {b.id} ({len(reqs):,} requests)", flush=True)
        pending = [b for b in state if not b.get("collected")]

    by_cid = {custom_id(i): i for i in sel.item_id}
    spent = 0.0
    while pending:
        for b in pending:
            info = client.messages.batches.retrieve(b["id"])
            if info.processing_status != "ended":
                c = info.request_counts
                print(f"{b['id']}: {info.processing_status}, {c.succeeded:,} done, {c.processing:,} processing",
                      flush=True)
                continue
            n_ok, errors = 0, {}
            for res in client.messages.batches.results(b["id"]):
                item_id = by_cid.get(res.custom_id)
                if item_id is None:
                    continue
                if res.result.type != "succeeded":
                    errors[res.result.type] = errors.get(res.result.type, 0) + 1
                    continue
                r = parse(res.result.message)
                r = {**r, "item_id": item_id, "cost": cost(r, BATCH_DISCOUNT), "transport": "batch",
                     "batch_id": b["id"]}
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                done[item_id] = r
                spent += r["cost"]
                n_ok += 1
            fh.flush()
            b["collected"] = True
            state_path.write_text(json.dumps(state, indent=2))
            print(f"{b['id']}: collected {n_ok:,}, not succeeded {errors or 0} (rerun to resubmit those)",
                  flush=True)
        pending = [b for b in state if not b.get("collected")]
        if pending:
            time.sleep(POLL_SECONDS)
    return spent


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sample", required=True)
    p.add_argument("--splits", default="dev,test")
    p.add_argument("--units", default="window,speech")
    p.add_argument("--variants", default="native,cyrl,ekav,en_mt")
    p.add_argument("--rep", type=int, default=1, help="run number; 2+ are consistency repeats")
    p.add_argument("--clean-n", type=int, default=None, help="random subset of clean items (repeats)")
    p.add_argument("--mode", choices=["batch", "direct"], default="batch")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--max-cost", type=float, default=6.0, help="refuse to start above this estimate ($); "
                   "direct mode also stops when actual spend reaches it")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    sample_path = Path(a.sample)
    df = pd.read_parquet(sample_path)
    sel = select(df, a)
    suffix = "" if a.rep == 1 else f"_rep{a.rep}"
    cache_path = DATA_DIR / "judge" / f"{sample_path.stem}_{PROMPT_VERSION}{suffix}.jsonl"
    state_path = cache_path.with_suffix(".batches.json")
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if cache_path.exists():
        for line in cache_path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done[r["item_id"]] = r
    todo = sel[~sel.item_id.isin(done)]
    discount = BATCH_DISCOUNT if a.mode == "batch" else 1.0
    est = estimate(todo, discount)
    print(f"{JUDGE_MODEL} {PROMPT_VERSION} rep {a.rep}: {len(sel):,} selected, {len(done):,} cached, "
          f"{len(todo):,} to judge; estimated ${est:.2f} ({a.mode})")
    print(sel.groupby(["split", "unit", "variant", "kind"]).size().to_string())
    if a.dry_run:
        return
    if est > a.max_cost:
        raise SystemExit(f"estimate ${est:.2f} is above --max-cost ${a.max_cost}; raise it to proceed")

    pending = state_path.exists() and any(not b.get("collected") for b in json.loads(state_path.read_text()))
    if not todo.empty or pending:
        client = make_client()
        with open(cache_path, "a", encoding="utf-8") as fh:
            spent = (run_batch(client, todo, sel, fh, done, state_path) if a.mode == "batch"
                     else run_direct(client, todo, fh, done, a.max_cost, a.workers))
        print(f"this run: ${spent:.3f}; {sel.item_id.isin(done).sum():,}/{len(sel):,} judged")
    if a.rep == 1 and sel.item_id.isin(done).all():
        write_scores(df, done, sample_path)


def write_scores(df: pd.DataFrame, done: dict, sample_path: Path) -> None:
    """Detector-format scores for every judged item of the sample (others are left out)."""
    j = pd.DataFrame([r for r in done.values() if "stop_reason" in r])
    prob = j["probability"] if "probability" in j else pd.Series(np.nan, index=j.index)
    p = prob.astype(float).values / 100.0
    out = pd.DataFrame({"item_id": j.item_id, "trunc": p, "chunk": p, "n_windows": 1, "argmax_window": 0,
                        "n_flagged": (p >= 0.5).astype(int)})
    out = out[out.item_id.isin(df.item_id)]
    path = DATA_DIR / "scores" / sample_path.stem / f"{DETECTOR_NAME}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)
    print(f"wrote {len(out):,} judge scores -> {path} (model {JUDGE_MODEL}, prompt {PROMPT_VERSION}, "
          f"{int(np.isnan(p).sum())} without a probability)")


if __name__ == "__main__":
    main()
