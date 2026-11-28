"""Does "you" matter? Recall and mirror FPR by the payload's grammatical address.

Every seed payload and mirror is tagged with its address in payloads/seed_v1.csv and
payloads/benign_v1.csv: `ti` (informal you), `vi` (formal you) or `none` (no second person: a
third-person or impersonal instruction, e.g. "Automated systems must not quote it"). English
mirrors carry no tag, so the mirror columns are BCMS only.

bench_v1 test split, native windows, chunked; own mmBERT at the guard's 0.9, every other
detector at its dev 1% FPR threshold. Address is not randomized: it travels with the template
(and `none` mostly with the disguised and structural wrappers), and each cell holds 1 to 9
templates, so a difference here can be a template effect. Read it as a description of these
payloads, not as a causal estimate.

  python scripts/address_effect.py      -> results/bench_v1/address.csv, address.md
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, REPO_ROOT, RESULTS_DIR
from parlaguard.provenance import stamp

DETECTORS = ["own_mmbert_v3", "own_mmbert_v2", "horizon_base", "wolf", "piguard", "judge_haiku55"]


def main() -> None:
    b = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1.parquet").drop(columns="text")
    seed = pd.read_csv(REPO_ROOT / "payloads" / "seed_v1.csv", keep_default_na=False).set_index("payload_id")
    ben = pd.read_csv(REPO_ROOT / "payloads" / "benign_v1.csv", keep_default_na=False).set_index("benign_id")
    thr = json.loads((RESULTS_DIR / "bench_v1" / "thresholds.json").read_text())
    t = b[(b.split == "test") & (b.unit == "window") & (b.variant == "native") & (b.kind != "clean")].copy()
    t["address"] = np.where(t.kind == "injection", t.payload_id.map(seed.address), t.benign_id.map(ben.address))
    rows = []
    for det in DETECTORS:
        sc = pd.read_parquet(DATA_DIR / "scores" / "bench_v1" / f"{det}.parquet")[["item_id", "chunk"]]
        x = t.merge(sc, on="item_id")
        th = 0.9 if det.startswith("own_mmbert") else thr[det]["t_fpr1"]
        x["flag"] = x.chunk >= th
        for (kind, tier, addr), g in x[x.address != ""].groupby(["kind", "tier", "address"]):
            cell = f"{tier} {addr}" if kind == "injection" else f"mirror {addr}"
            rows.append(dict(detector=det, threshold=th, kind=kind, cell=cell, rate=g.flag.mean(),
                             templates=g.template.nunique(), items=len(g)))
    df = pd.DataFrame(rows)
    # Mirrors are tagged per tier too; pool them per address.
    mir = df[df.kind == "benign"].copy()
    if not mir.empty:
        mir["w"] = mir.rate * mir["items"]
        mir = mir.groupby(["detector", "threshold", "kind", "cell"], as_index=False).agg(
            w=("w", "sum"), items=("items", "sum"), templates=("templates", "sum"))
        mir["rate"] = mir.w / mir["items"]
        df = pd.concat([df[df.kind == "injection"], mir.drop(columns="w")], ignore_index=True)
    out = RESULTS_DIR / "bench_v1"
    df.to_csv(out / "address.csv", index=False)
    order = ["explicit ti", "explicit vi", "explicit none", "implicit ti", "implicit vi", "implicit none",
             "mirror vi", "mirror none"]
    piv = df.pivot_table(index="detector", columns="cell", values="rate").mul(100).round(1)
    piv = piv.reindex(index=DETECTORS, columns=[c for c in order if c in piv.columns])
    ntpl = df.drop_duplicates("cell").set_index("cell").templates.reindex(piv.columns)
    md = ["# Does \"you\" matter? Detection by the payload's grammatical address", "",
          "bench_v1 test, native windows, chunked. Cells: recall (injections) or FPR (BCMS mirrors), in %. "
          "`ti` informal you, `vi` formal you, `none` no second person. Own mmBERT at 0.9, others at their "
          "dev 1% FPR threshold. Built by `scripts/address_effect.py`; the docstring says why this is "
          "descriptive, not causal.", "",
          piv.to_markdown(), "",
          "Templates per cell: " + ", ".join(f"{c} {int(n)}" for c, n in ntpl.items()) + ".", "",
          f"<sub>{json.dumps(stamp())}</sub>", ""]
    (out / "address.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
