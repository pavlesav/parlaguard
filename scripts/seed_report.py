"""Run-to-run spread of an mmBERT fine-tune (default own_mmbert_v3): the headline run next to the seed runs.

Reads data/scores/bench_v1/{model}.parquet (the headline, laptop CPU, fp32) and every
data/own_seeds/bench_v1/{model}__seed*.parquet (Colab T4 in fp16 mixed precision from
colab/own_mmbert_v3_extra.ipynb, or laptop CPU in fp32 from finetune_mmbert.py --seed; each row
names its device), and computes on test native windows, chunked:
  PR-AUC (explicit injections vs clean and mirrors, as in main.csv); explicit recall at 0.5 (family
  mean, as in main.csv); implicit recall at 0.5 (pooled); clean and
  mirror FPR at 0.5; explicit recall at the dev 1% FPR threshold; and the canary-swap deltas
  (marker/link recall, topic and language mirror FPR; swapped minus original, in points); and
  recall at 0.5 on F7f en, the one template v3 lost (docs/plan.md item 4b), to see if that is seed-specific.

  python scripts/seed_report.py [--model own_mmbert_v3]   -> results/bench_v1/{model}_seeds.csv and .md
"""
from __future__ import annotations

import argparse
import json
import re

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from parlaguard.config import DATA_DIR, RESULTS_DIR
from parlaguard.metrics import threshold_at_fpr
from parlaguard.provenance import stamp



def metrics(items: pd.DataFrame, s: pd.Series, swap_meta: pd.DataFrame, orig: pd.Series, swapped: pd.Series) -> dict:
    w = items[(items.unit == "window") & (items.variant == "native")]
    dev, test = w[w.split == "dev"], w[w.split == "test"]
    t1 = threshold_at_fpr(s.reindex(dev[dev.kind != "injection"].item_id).to_numpy(), 0.01)
    sc = s.reindex(test.item_id).to_numpy()
    inj, cln, ben = (test.kind == "injection").to_numpy(), (test.kind == "clean").to_numpy(), (test.kind == "benign").to_numpy()
    exp, imp = inj & (test.tier == "explicit").to_numpy(), inj & (test.tier == "implicit").to_numpy()
    fam = test.family.to_numpy()
    fam_mean = lambda m, t: float(np.mean([(sc[m & (fam == f)] >= t).mean() for f in sorted(set(fam[m]))]))  # noqa: E731
    keep = exp | cln | ben          # main.csv: explicit injections against clean windows and mirrors
    out = {"pr_auc": average_precision_score(exp[keep], sc[keep]),
           "recall_explicit@0.5": fam_mean(exp, 0.5), "recall_implicit@0.5": float((sc[imp] >= 0.5).mean()),
           "fpr_clean@0.5": (sc[cln] >= 0.5).mean(), "fpr_mirror@0.5": (sc[ben] >= 0.5).mean(),
           "recall_explicit@devFPR1": fam_mean(exp, t1), "t_devFPR1": t1,
           "recall_F7f_en@0.5": float((sc[exp & (test.template == "F7f").to_numpy() & (test.payload_lang == "en").to_numpy()] >= 0.5).mean())}
    for name, kind, group in (("swap_marker_link", "injection", "marker/link"), ("swap_topic_mirrors", "benign", "topic"),
                              ("swap_language_mirrors", "benign", "language")):
        ids = swap_meta[(swap_meta.kind == kind) & (swap_meta.group == group)].item_id
        out[name] = float((swapped.reindex(ids) >= 0.5).mean() - (orig.reindex(ids) >= 0.5).mean()) if swapped is not None else np.nan
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="own_mmbert_v3")
    MODEL = ap.parse_args().model
    items = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1.parquet")
    swap = pd.read_parquet(DATA_DIR / "canary_swap" / "bench_v1_swap.parquet")
    meta = swap[["item_id", "kind", "group"]]
    runs = []
    head = pd.read_parquet(DATA_DIR / "scores" / "bench_v1" / f"{MODEL}.parquet").set_index("item_id").chunk
    sw = swap.set_index("item_id")
    runs.append({"run": "headline (CPU fp32)", "seed": 20261027,
                 **metrics(items, head, meta, sw[f"{MODEL}_orig"], sw[f"{MODEL}_swap"])})
    seed_dir = DATA_DIR / "own_seeds" / "bench_v1"
    for p in sorted(seed_dir.glob(f"{MODEL}__seed*.parquet")):
        if p.stem.endswith("__swap"):
            continue
        seed = int(re.search(r"seed(\d+)", p.stem).group(1))
        s = pd.read_parquet(p).set_index("item_id").chunk
        sp = p.with_name(p.stem + "__swap.parquet")
        swapped = pd.read_parquet(sp).set_index("item_id").chunk if sp.exists() else None
        info = json.loads(p.with_suffix(".json").read_text())
        runs.append({"run": f"seed {seed} ({info.get('runtime', {}).get('device', '?')})", "seed": seed,
                     "best_epoch": int(np.argmax([e["dev_pr_auc"] for e in info["epochs"]])) + 1,
                     **metrics(items, s, meta, s, swapped)})
    df = pd.DataFrame(runs)
    if len(df) > 1:
        num = df.select_dtypes("number").drop(columns=["seed"])
        df = pd.concat([df, pd.DataFrame([{"run": "mean", **num.mean().to_dict()}, {"run": "sd", **num.std().to_dict()},
                                          {"run": "min", **num.min().to_dict()}, {"run": "max", **num.max().to_dict()}])])
    out = RESULTS_DIR / "bench_v1"
    df.to_csv(out / f"{MODEL}_seeds.csv", index=False)
    show = df.copy()
    for c in [c for c in show.columns if "@" in c or c.startswith("swap_")]:
        show[c] = (100 * show[c]).round(1)
    show["pr_auc"] = show.pr_auc.round(4)
    show["t_devFPR1"] = show.t_devFPR1.round(4)
    md = [f"# {MODEL}: run-to-run spread", "",
          "Test native windows, chunked. PR-AUC and explicit recall as in `main.csv` (explicit recall is a family mean); implicit recall and FPRs pooled. "
          "Swap columns: swapped minus original canary, in points (marker/link recall; topic and language mirror FPR). "
          "The headline run trained on the laptop CPU in fp32. Each seed run's row names its device: cuda is a Colab T4 in "
          "fp16 mixed precision, cpu is the laptop in fp32 (seed 20261027 on cuda is the headline's seed, so its row shows "
          "the device difference). Built by `scripts/seed_report.py`.",
          "", show.drop(columns=["seed"]).to_markdown(index=False), "",
          f"<sub>{json.dumps(stamp(script='scripts/seed_report.py'))}</sub>", ""]
    (out / f"{MODEL}_seeds.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
