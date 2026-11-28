"""Does int8 make the guard faster without changing its decisions? (CPU; not part of the report.)

Dynamic int8 quantization of every Linear layer of own_mmbert_v3 (torch.ao.quantization), then:
  latency     the latency_v1 protocol (scripts/latency.py): 10 clean test texts near 1,200 and
              near 6,000 characters, 3 warm-up calls, 30 timed calls, one document at a time,
              every 512-token window scored; fp32 and int8 on the same texts and threads
  agreement   on a stratified sample of bench_v1 test native windows (injections, mirrors, clean),
              how often fp32 and int8 agree on the decision at 0.9, and the largest score change

  python scripts/quantize_check.py [--sample 600] [--threads 4]   -> results/latency_v1/int8.md, int8.csv
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from latency import LENGTHS, pick_texts, time_model  # noqa: E402
from parlaguard.config import DATA_DIR, RESULTS_DIR, SEED  # noqa: E402
from parlaguard.provenance import stamp  # noqa: E402
from parlaguard.segments import token_windows  # noqa: E402

BLOCK = 0.9


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=int, default=600)
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    torch.set_num_threads(a.threads)
    mdir = DATA_DIR / "models" / "own_mmbert_v3"
    tok = AutoTokenizer.from_pretrained(mdir)
    fp32 = AutoModelForSequenceClassification.from_pretrained(mdir, dtype=torch.float32).eval()
    int8 = torch.ao.quantization.quantize_dynamic(
        AutoModelForSequenceClassification.from_pretrained(mdir, dtype=torch.float32).eval(),
        {torch.nn.Linear}, dtype=torch.qint8)

    def scorer(model):
        def score(t):
            with torch.no_grad():
                b = tok.pad({"input_ids": token_windows(tok, [t]).input_ids.tolist()}, return_tensors="pt")
                return float(torch.softmax(model(**b).logits.float(), -1)[:, 1].max())
        return score

    items = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1.parquet")
    rows = []
    for L in LENGTHS:
        texts = pick_texts(items, L)
        for name, model in (("fp32", fp32), ("int8", int8)):
            p50, p95 = time_model(scorer(model), texts)
            rows.append(dict(model=name, chars=L, p50_ms=round(p50, 1), p95_ms=round(p95, 1)))
            print(rows[-1], flush=True)
    lat = pd.DataFrame(rows)

    w = items[(items.split == "test") & (items.unit == "window") & (items.variant == "native")]
    per = a.sample // 3
    sample = pd.concat([w[w.kind == k].sample(per, random_state=SEED) for k in ("injection", "benign", "clean")])
    s32, s8 = scorer(fp32), scorer(int8)
    sc = pd.DataFrame({"item_id": sample.item_id.values, "kind": sample.kind.values,
                       "fp32": [s32(t) for t in sample.text], "int8": [s8(t) for t in sample.text]})
    sc["agree"] = (sc.fp32 >= BLOCK) == (sc.int8 >= BLOCK)
    by = sc.groupby("kind").agg(n=("agree", "size"), agree=("agree", "mean"),
                                flag_fp32=("fp32", lambda s: (s >= BLOCK).mean()),
                                flag_int8=("int8", lambda s: (s >= BLOCK).mean())).reset_index()
    by["max_abs_diff"] = [float((sc[sc.kind == k].fp32 - sc[sc.kind == k].int8).abs().max()) for k in by.kind]

    out = RESULTS_DIR / "latency_v1"
    lat.to_csv(out / "int8.csv", index=False)
    speed = lat.pivot(index="chars", columns="model", values="p50_ms")
    md = ["# int8 vs fp32 for own_mmbert_v3 (CPU)", "",
          f"*`scripts/quantize_check.py`. {platform.processor()}, {a.threads} torch threads, torch "
          f"{torch.__version__}. Dynamic int8 quantization of every Linear layer; latency protocol as in "
          "`README.md` here. Not part of the report.*", "",
          "## Latency per document (ms)", "", lat.to_markdown(index=False), "",
          "p50 speed-up: " + ", ".join(f"{c} chars {speed.loc[c, 'fp32'] / speed.loc[c, 'int8']:.1f}x"
                                       for c in speed.index) + ".", "",
          f"## Decisions at {BLOCK} on {len(sc)} bench_v1 test windows", "",
          by.round(4).to_markdown(index=False), "",
          f"Overall agreement {100 * sc.agree.mean():.1f}%; largest score change {float((sc.fp32 - sc.int8).abs().max()):.4f}.",
          "", f"<sub>{json.dumps(stamp(threads=a.threads, sample=len(sc), seed=SEED))}</sub>", ""]
    (out / "int8.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
