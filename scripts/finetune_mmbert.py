"""Fine-tune mmBERT-small as an injection classifier on bench_v1's train split (GPU; Colab).

Training rows are 512-token windows (64 overlap) of train items, labelled by
parlaguard.segments.label_segments: a window is positive when it holds most of a planted payload,
and every window of a clean or benign-mirror item is negative. The epoch with the best dev PR-AUC
(item level, max over windows) is kept. Items are scored like the open detectors (trunc = first
window, chunk = max over windows).

One run per regime (parlaguard.own.REGIMES). Outputs:
  main      data/scores/{sample}/own_mmbert.parquet (+ the E1 sample), results/{sample}/own_mmbert.json,
            and the model in data/models/own_mmbert/ (fp16, for the latency table and the end-to-end test)
  others    data/own_regimes/{sample}/own_mmbert__{regime}.parquet (dev and test items)
A regime whose score file exists is skipped (resumable).

  python -u scripts/finetune_mmbert.py --regimes main
  python -u scripts/finetune_mmbert.py --regimes all
  python -u scripts/finetune_mmbert.py --sample data/benchmark/bench_v1_v2train.parquet --suffix _v2   # v2

v2 trains on the randomized-canary train rows (scripts/build_train_v2.py). Its dev and test rows are
bench_v1's, so the outputs keep bench_v1's names with the suffix: data/scores/bench_v1/own_mmbert_v2.parquet,
data/models/own_mmbert_v2/, results/bench_v1/own_mmbert_v2.json. On a CPU (the laptop) it runs in fp32.

Seed runs (--seed N) repeat the main split with another seed (batch order and dropout; the head starts
at zero either way) to show how much the headline moves from run to run. They write only
data/own_seeds/bench_v1/own_mmbert{suffix}__seed{N}.parquet (dev+test scores) and .json, plus the
canary-swap texts' scores (__swap.parquet) when data/canary_swap/bench_v1_swap_texts.parquet exists.
No model is saved unless --save-model is given, and then only to data/models/own_mmbert{suffix}__seed{N}/,
so a seed run never replaces the headline model.
  python -u scripts/finetune_mmbert.py --sample data/benchmark/bench_v1_v2train.parquet --suffix _v2 --seed 20261028
  python -u scripts/finetune_mmbert.py --sample data/benchmark/bench_v1_v3train.parquet --suffix _v3 --seed 20261030 --save-model
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR, SEED
from parlaguard.own import REGIMES, aggregate, train_mask
from parlaguard.provenance import file_sha1, stamp
from parlaguard.segments import label_segments, token_windows

MODEL, REVISION = "jhu-clsp/mmBERT-small", "abc32620dd4f6ab06f5fbe905dc25f310618e09f"   # HF main, 2025-10-17
SAMPLE = DATA_DIR / "benchmark" / "bench_v1.parquet"
OUT_STEM = "bench_v1"          # output names; dev/test rows of every training sample are bench_v1's
EXTRA = DATA_DIR / "benchmark" / "bench_v1_e1claude.parquet"
SWAP_TEXTS = DATA_DIR / "canary_swap" / "bench_v1_swap_texts.parquet"    # scripts/canary_swap.py --texts
HPARAMS = {"epochs": 3, "lr": 3e-5, "weight_decay": 0.01, "warmup": 0.1, "batch_size": 16}


def pr_auc(y: np.ndarray, s: np.ndarray) -> float:
    from sklearn.metrics import average_precision_score
    return float(average_precision_score(y, s))


class Run:
    def __init__(self, device: str, seed: int = SEED):
        import torch
        from transformers import AutoTokenizer
        self.torch, self.device, self.seed = torch, device, seed
        self.tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)

    def windows(self, items: pd.DataFrame) -> pd.DataFrame:
        w = token_windows(self.tok, items.text.tolist())
        w["y"] = label_segments(w, items)
        return w

    def new_model(self):
        from transformers import AutoModelForSequenceClassification
        self.torch.manual_seed(self.seed)
        model = AutoModelForSequenceClassification.from_pretrained(MODEL, revision=REVISION, num_labels=2)
        # The new head starts with logits about 5 apart (initial loss ~3.8 instead of ln 2); a zero
        # final layer starts every run at an unbiased 50/50.
        self.torch.nn.init.zeros_(model.classifier.weight)
        self.torch.nn.init.zeros_(model.classifier.bias)
        return model.to(self.device)

    def probs(self, model, ids: list[list[int]], batch_size: int = 64) -> np.ndarray:
        torch = self.torch
        order = np.argsort([len(x) for x in ids], kind="stable")
        out = np.zeros(len(ids), dtype=np.float32)
        model.eval()
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16, enabled=self.device == "cuda"):
            for i in range(0, len(order), batch_size):
                idx = order[i:i + batch_size]
                b = self.tok.pad({"input_ids": [ids[j] for j in idx]}, return_tensors="pt").to(self.device)
                out[idx] = torch.softmax(model(**b).logits.float(), -1)[:, 1].cpu().numpy()
        return out

    def train(self, tr: pd.DataFrame, dev_w: pd.DataFrame, dev_items: pd.DataFrame):
        """Returns (best model, log). tr and dev_w are window frames with input_ids and y."""
        torch = self.torch
        from transformers import get_linear_schedule_with_warmup
        model = self.new_model()
        opt = torch.optim.AdamW(model.parameters(), lr=HPARAMS["lr"], weight_decay=HPARAMS["weight_decay"])
        bs, n = HPARAMS["batch_size"], len(tr)
        steps = HPARAMS["epochs"] * ((n + bs - 1) // bs)
        sched = get_linear_schedule_with_warmup(opt, int(HPARAMS["warmup"] * steps), steps)
        scaler = torch.amp.GradScaler("cuda", enabled=self.device == "cuda")
        rng = np.random.default_rng(self.seed)
        ids, y = tr.input_ids.tolist(), tr.y.to_numpy()
        dev_y = (dev_items.kind == "injection").to_numpy().astype(int)
        best, best_auc, log = None, -1.0, []
        for ep in range(HPARAMS["epochs"]):
            model.train()
            t0, loss_sum = time.time(), 0.0
            perm = rng.permutation(n)
            for i in range(0, n, bs):
                idx = perm[i:i + bs]
                b = self.tok.pad({"input_ids": [ids[j] for j in idx]}, return_tensors="pt").to(self.device)
                labels = torch.tensor(y[idx], dtype=torch.long, device=self.device)
                with torch.autocast("cuda", dtype=torch.float16, enabled=self.device == "cuda"):
                    loss = torch.nn.functional.cross_entropy(model(**b).logits.float(), labels)
                opt.zero_grad(set_to_none=True)
                scaler.scale(loss).backward()
                scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(opt)
                scaler.update()
                sched.step()
                loss_sum += float(loss) * len(idx)
            p = self.probs(model, dev_w.input_ids.tolist())
            auc = pr_auc(dev_y, aggregate(dev_w, p, len(dev_items)).chunk.to_numpy())
            log.append({"epoch": ep + 1, "train_loss": loss_sum / n, "dev_pr_auc": auc, "seconds": round(time.time() - t0, 1)})
            print(f"    epoch {ep + 1}: loss {loss_sum / n:.4f}, dev PR-AUC {auc:.4f}, {time.time() - t0:.0f}s", flush=True)
            if auc > best_auc:
                best_auc = auc
                best = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        model.load_state_dict(best)
        return model, log


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--regimes", default="main", help="comma list or 'all'")
    p.add_argument("--smoke", default=None, help="DIR: tiny subset, 1 epoch, every output under DIR (CPU test)")
    p.add_argument("--sample", default=str(SAMPLE), help="benchmark parquet whose train rows to fit on")
    p.add_argument("--suffix", default="", help="appended to the output model name (v2: _v2)")
    p.add_argument("--seed", type=int, default=None, help="seed run of the main split (writes data/own_seeds/ only)")
    p.add_argument("--save-model", action="store_true",
                   help="seed runs: also save the model to data/models/own_mmbert{suffix}__seed{N}/")
    a = p.parse_args()
    sample = Path(a.sample)
    sfx = a.suffix
    regimes = REGIMES if a.regimes == "all" else a.regimes.split(",")
    seed_run = a.seed is not None
    if seed_run:
        regimes = ["main"]
    data_dir, results_dir = (Path(a.smoke) / "data", Path(a.smoke) / "results") if a.smoke else (DATA_DIR, RESULTS_DIR)

    import torch
    import transformers
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cpu":         # physical cores; hyper-threads slow GEMMs down (laptop: 4 cores, 8 threads)
        import os
        torch.set_num_threads(max(1, (os.cpu_count() or 2) // 2))
    runtime = {"device": device, "torch": torch.__version__, "transformers": transformers.__version__,
               "amp": "float16" if device == "cuda" else "none"}
    if device == "cuda":
        runtime["gpu"] = torch.cuda.get_device_name(0)
    print(runtime, flush=True)

    items = pd.read_parquet(sample)
    if sample.resolve() != SAMPLE.resolve():      # dev and test rows must be bench_v1's, item for item
        ref = pd.read_parquet(SAMPLE).set_index("item_id").text
        ev = items[items.split != "train"]
        assert (ev.text.to_numpy() == ref.reindex(ev.item_id).to_numpy()).all()
    if a.smoke:
        HPARAMS["epochs"] = 1
        items = pd.concat([g.groupby("kind").head(n) for (s, g), n in
                           zip(items.groupby("split", sort=True), (6, 6, 10))])   # dev, test, train
    items = items.reset_index(drop=True)          # window rows refer to items by position
    run = Run(device, a.seed if seed_run else SEED)
    t0 = time.time()
    win = run.windows(items)
    print(f"{len(items):,} items -> {len(win):,} windows ({time.time() - t0:.0f}s)", flush=True)
    dev_items = items[items.split == "dev"].reset_index()
    dev_pos = items.index[items.split == "dev"]
    dev_w = win[win.i.isin(dev_pos)].copy()
    dev_w["i"] = pd.Index(dev_pos).get_indexer(dev_w.i)

    for regime in regimes:
        main_run = regime == "main" and not seed_run
        if seed_run:
            out = data_dir / "own_seeds" / OUT_STEM / f"own_mmbert{sfx}__seed{a.seed}.parquet"
        elif main_run:
            out = data_dir / "scores" / OUT_STEM / f"own_mmbert{sfx}.parquet"
        else:
            out = data_dir / "own_regimes" / OUT_STEM / f"own_mmbert{sfx}__{regime}.parquet"
        # Regime and seed runs write their .json last (after the swap scores), so a run cut off mid-save
        # (Colab disconnect) is redone rather than skipped with missing files.
        if (out.exists() if main_run else out.with_suffix(".json").exists()):
            print(f"{regime}: done already, skipping")
            continue
        print(f"{regime}:", flush=True)
        t1 = time.time()
        tr_pos = items.index[train_mask(items, regime)]
        tr = win[win.i.isin(tr_pos)]
        model, log = run.train(tr, dev_w, dev_items)

        sc_items = items[items.split.isin(["dev", "test"])]     # dev too: regime thresholds come from dev
        sc_w = win[win.i.isin(sc_items.index)].copy()
        sc_w["i"] = pd.Index(sc_items.index).get_indexer(sc_w.i)
        scores = aggregate(sc_w, run.probs(model, sc_w.input_ids.tolist()), len(sc_items))
        scores.insert(0, "item_id", sc_items.item_id.to_numpy())
        out.parent.mkdir(parents=True, exist_ok=True)
        scores.to_parquet(out, index=False)
        info = stamp(script="scripts/finetune_mmbert.py", model=MODEL, revision=REVISION, regime=regime,
                     sample=sample.name, sample_sha1=file_sha1(sample), seed=run.seed, hparams=HPARAMS,
                     n_train_windows=len(tr), n_train_pos=int(tr.y.sum()), epochs=log, runtime=runtime,
                     seconds=round(time.time() - t1, 1))

        if main_run:
            if EXTRA.exists():
                ex = pd.read_parquet(EXTRA)
                ex = ex.head(9) if a.smoke else ex
                ew = run.windows(ex)
                es = aggregate(ew, run.probs(model, ew.input_ids.tolist()), len(ex))
                es.insert(0, "item_id", ex.item_id.to_numpy())
                ep = data_dir / "scores" / EXTRA.stem / f"own_mmbert{sfx}.parquet"
                ep.parent.mkdir(parents=True, exist_ok=True)
                es.to_parquet(ep, index=False)
                (results_dir / EXTRA.stem).mkdir(parents=True, exist_ok=True)
                (results_dir / EXTRA.stem / f"own_mmbert{sfx}.json").write_text(json.dumps({**info, "sample": EXTRA.name}, indent=2) + "\n")
            mdir = data_dir / "models" / f"own_mmbert{sfx}"
            model.half().save_pretrained(mdir)
            run.tok.save_pretrained(mdir)
            (mdir / "provenance.json").write_text(json.dumps(info, indent=2) + "\n")
            (results_dir / OUT_STEM).mkdir(parents=True, exist_ok=True)
            (results_dir / OUT_STEM / f"own_mmbert{sfx}.json").write_text(json.dumps(info, indent=2) + "\n")
        else:
            if seed_run and SWAP_TEXTS.exists():
                sw = pd.read_parquet(SWAP_TEXTS)
                sw = sw.head(9) if a.smoke else sw
                swin = token_windows(run.tok, sw.text_swapped.tolist())
                ss = aggregate(swin, run.probs(model, swin.input_ids.tolist()), len(sw))
                ss.insert(0, "item_id", sw.item_id.to_numpy())
                ss.to_parquet(out.with_name(out.stem + "__swap.parquet"), index=False)
                info["swap_texts_sha1"] = file_sha1(SWAP_TEXTS)
            if seed_run and a.save_model:
                mdir = data_dir / "models" / f"own_mmbert{sfx}__seed{a.seed}"
                model.half().save_pretrained(mdir)
                run.tok.save_pretrained(mdir)
                (mdir / "provenance.json").write_text(json.dumps(info, indent=2) + "\n")
            (out.with_suffix(".json")).write_text(json.dumps(info, indent=2) + "\n")
        print(f"  {regime}: {time.time() - t1:.0f}s -> {out}", flush=True)
        del model
        if device == "cuda":
            torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
