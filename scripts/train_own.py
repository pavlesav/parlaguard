"""Our own CPU models on the bge-m3 embeddings (scripts/embed_bench.py), plus the robustness report.

Models (all trained on bench_v1's train split only; parlaguard.own.REGIMES for the splits):
  own_lr_win   logistic regression on 512-token window embeddings; item = max over windows
  own_lr_sent  logistic regression on sentence embeddings; item = max over sentences (the
               "sentence max-pool" variant: it should localise the one sentence addressed to the AI)
  own_ens      stacked logistic regression on [logit own_lr_win, logit own_lr_sent, rules], fitted on
               out-of-fold train predictions (GroupKFold by sitting, 5 folds), so the stacker never
               sees a base model's prediction on its own training rows
Segment labels: parlaguard.segments.label_segments. C is chosen once, on the main regime, by dev
PR-AUC (item level), and reused by every robustness regime.

Outputs:
  main      data/scores/{sample}/{model}.parquet for bench_v1 and bench_v1_e1claude (dev+test), so
            analyze_benchmark.py treats them like any detector; weights in data/models/own_lr/;
            results/bench_v1/own_lr.json
  regimes   data/own_regimes/bench_v1/{model}__{regime}.parquet (dev+test)
  --report  results/bench_v1/own_robustness.csv and .md, over every own model's regime files
            (own_mmbert's come from scripts/finetune_mmbert.py on Colab)

  python -u scripts/train_own.py               # main + all regimes, then the report
  python -u scripts/train_own.py --report      # report only
  python -u scripts/train_own.py --train-sample bench_v1_v2train --suffix _v2   # v2: randomized train canaries

v2 (--train-sample bench_v1_v2train, scripts/build_train_v2.py): the train rows come from a sample whose
canaries were randomized (parlaguard.slots); its dev and test rows are identical to bench_v1, so the
scores are written next to v1 as {model}{suffix} and every report compares them item by item.
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold

from parlaguard.config import DATA_DIR, RESULTS_DIR, SEED
from parlaguard.metrics import threshold_at_fpr
from parlaguard.own import REGIMES, aggregate, group_mask, train_mask
from parlaguard.provenance import stamp
from parlaguard.segments import label_segments

SAMPLE, EXTRA = "bench_v1", "bench_v1_e1claude"
C_GRID = [0.1, 1.0, 10.0, 100.0]
OWN_MODELS = ["own_lr_win", "own_lr_sent", "own_ens", "own_mmbert"]
OWN_MODELS += [f"{m}{s}" for s in ("_v2", "_v3") for m in OWN_MODELS]


def logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


class Data:
    """One sample's items, rules scores and embeddings, with segment frames keyed by item position."""

    def __init__(self, name: str):
        self.items = pd.read_parquet(DATA_DIR / "benchmark" / f"{name}.parquet").reset_index(drop=True)
        pos = pd.Index(self.items.item_id)
        rules = pd.read_parquet(DATA_DIR / "scores" / name / "rules.parquet").set_index("item_id")
        self.rules = rules.chunk.reindex(self.items.item_id).to_numpy(float)
        edir = DATA_DIR / "embeddings" / name
        self.manifest = json.loads((edir / "manifest.json").read_text())
        self.win = pd.read_parquet(edir / "windows.parquet")
        self.win["i"] = pos.get_indexer(self.win.item_id)
        self.wvec = np.load(edir / "windows.npy")
        self.sen = pd.read_parquet(edir / "sentences.parquet")
        self.sen["i"] = pos.get_indexer(self.sen.item_id)
        self.svec = np.load(edir / "sent_vecs.npy")
        assert (self.win.i >= 0).all() and (self.sen.i >= 0).all()
        self.win["y"] = label_segments(self.win, self.items)
        self.sen["y"] = label_segments(self.sen, self.items)
        first = self.win[self.win.k == 0].set_index("i").end
        self.first_end = first.reindex(range(len(self.items))).to_numpy(float)

    def X(self, kind: str, rows: np.ndarray) -> np.ndarray:
        if kind == "win":
            return self.wvec[rows].astype(np.float32)
        return self.svec[self.sen.row.to_numpy()[rows]].astype(np.float32)

    def seg(self, kind: str) -> pd.DataFrame:
        return self.win if kind == "win" else self.sen


def fit_lr(d: Data, kind: str, item_mask: np.ndarray, C: float) -> LogisticRegression:
    seg = d.seg(kind)
    rows = np.flatnonzero(item_mask[seg.i.to_numpy()])
    return LogisticRegression(C=C, max_iter=3000).fit(d.X(kind, rows), seg.y.to_numpy()[rows])


def score_lr(d: Data, kind: str, model: LogisticRegression, item_mask: np.ndarray) -> pd.DataFrame:
    """Detector-format scores for the masked items (in item order); other rows NaN."""
    seg = d.seg(kind)
    rows = np.flatnonzero(item_mask[seg.i.to_numpy()])
    p = np.concatenate([model.predict_proba(d.X(kind, rows[j:j + 20000]))[:, 1] for j in range(0, len(rows), 20000)])
    return aggregate(seg.iloc[rows], p, len(d.items), d.first_end if kind == "sent" else None)


def stack_features(win: pd.DataFrame, sen: pd.DataFrame, rules: np.ndarray, mode: str) -> np.ndarray:
    return np.column_stack([logit(win[mode].to_numpy(float)), logit(sen[mode].to_numpy(float)), rules])


def run_regime(d: Data, regime: str, C: dict, extra: Data | None = None) -> dict[str, dict]:
    """Fit the three models for one regime. Returns {model: {sample: scores frame}}."""
    tr = train_mask(d.items, regime).to_numpy()
    ev = d.items.split.isin(["dev", "test"]).to_numpy()
    out = {m: {} for m in ("own_lr_win", "own_lr_sent", "own_ens")}
    base = {k: fit_lr(d, k, tr, C[k]) for k in ("win", "sent")}

    # Out-of-fold base predictions on train items, for the stacker.
    oof = {k: pd.DataFrame(index=range(len(d.items)), columns=["trunc", "chunk"], dtype=float) for k in base}
    tr_idx = np.flatnonzero(tr)
    for f_tr, f_te in GroupKFold(n_splits=5).split(tr_idx, groups=d.items.text_id.to_numpy()[tr_idx]):
        m_tr = np.zeros(len(d.items), bool); m_tr[tr_idx[f_tr]] = True
        m_te = np.zeros(len(d.items), bool); m_te[tr_idx[f_te]] = True
        for k in base:
            s = score_lr(d, k, fit_lr(d, k, m_tr, C[k]), m_te)
            oof[k].loc[m_te, ["trunc", "chunk"]] = s.loc[m_te, ["trunc", "chunk"]].to_numpy()
    y_tr = (d.items.kind.to_numpy()[tr] == "injection").astype(int)
    stacker = LogisticRegression(C=1.0, max_iter=1000).fit(
        stack_features(oof["win"][tr], oof["sent"][tr], d.rules[tr], "chunk"), y_tr)

    for name, data in (("main", d), ("extra", extra)):
        if data is None:
            continue
        mask = np.ones(len(data.items), bool) if name == "extra" else ev
        s_win, s_sen = score_lr(data, "win", base["win"], mask), score_lr(data, "sent", base["sent"], mask)
        ens = pd.DataFrame({mode: stacker.predict_proba(stack_features(s_win[mask], s_sen[mask],
                                                                       data.rules[mask], mode))[:, 1]
                            for mode in ("trunc", "chunk")})
        ens = ens.assign(n_windows=s_win.n_windows[mask].to_numpy(), argmax_window=s_win.argmax_window[mask].to_numpy(),
                         n_flagged=(ens.chunk >= 0.5).astype(int))
        for model, s in (("own_lr_win", s_win[mask]), ("own_lr_sent", s_sen[mask]), ("own_ens", ens)):
            s = s.reset_index(drop=True)
            s.insert(0, "item_id", data.items.item_id.to_numpy()[mask])
            out[model][name] = s
    out["_weights"] = {"win": base["win"], "sent": base["sent"], "stacker": stacker}
    return out


def choose_C(d: Data) -> tuple[dict, dict]:
    tr = train_mask(d.items, "main").to_numpy()
    dev = (d.items.split == "dev").to_numpy()
    y = (d.items.kind.to_numpy()[dev] == "injection").astype(int)
    grid, best = {}, {}
    for k in ("win", "sent"):
        for C in C_GRID:
            t0 = time.time()
            s = score_lr(d, k, fit_lr(d, k, tr, C), dev).chunk.to_numpy()[dev]
            grid[f"{k}_C{C}"] = float(average_precision_score(y, s))
            print(f"  {k} C={C}: dev PR-AUC {grid[f'{k}_C{C}']:.4f} ({time.time() - t0:.0f}s)", flush=True)
        best[k] = max(C_GRID, key=lambda C: grid[f"{k}_C{C}"])
    return best, grid


def train_all(train_sample: str = SAMPLE, suffix: str = "", regimes: list[str] = REGIMES) -> None:
    t0 = time.time()
    d, extra = Data(train_sample), (Data(EXTRA) if (DATA_DIR / "embeddings" / EXTRA / "manifest.json").exists() else None)
    if train_sample != SAMPLE:      # dev and test rows must be the very items every detector was scored on
        ref = pd.read_parquet(DATA_DIR / "benchmark" / f"{SAMPLE}.parquet").set_index("item_id").text
        ev = d.items[d.items.split != "train"]
        assert (ev.text.to_numpy() == ref.reindex(ev.item_id).to_numpy()).all()
    print(f"{SAMPLE}: {len(d.items):,} items, {len(d.win):,} windows, {len(d.sen):,} sentences "
          f"({int(d.win.y.sum()):,} / {int(d.sen.y.sum()):,} positive) ({time.time() - t0:.0f}s)", flush=True)
    C, grid = choose_C(d)
    print(f"chosen C: {C}", flush=True)
    for regime in regimes:
        t1 = time.time()
        res = run_regime(d, regime, C, extra if regime == "main" else None)
        weights = res.pop("_weights")
        for model, by in res.items():
            if regime == "main":
                for name, s in by.items():
                    path = DATA_DIR / "scores" / (SAMPLE if name == "main" else EXTRA) / f"{model}{suffix}.parquet"
                    path.parent.mkdir(parents=True, exist_ok=True)
                    s.to_parquet(path, index=False)
            else:
                path = DATA_DIR / "own_regimes" / SAMPLE / f"{model}{suffix}__{regime}.parquet"
                path.parent.mkdir(parents=True, exist_ok=True)
                by["main"].to_parquet(path, index=False)
        if regime == "main":
            wdir = DATA_DIR / "models" / f"own_lr{suffix}"
            wdir.mkdir(parents=True, exist_ok=True)
            for k, m in weights.items():
                np.savez(wdir / f"{k}.npz", coef=m.coef_, intercept=m.intercept_, classes=m.classes_)
        print(f"{regime}: {time.time() - t1:.0f}s", flush=True)
    info = stamp(script="scripts/train_own.py", sample=SAMPLE, train_sample=train_sample, suffix=suffix, seed=SEED, C=C, dev_pr_auc_grid=grid,
                 embeddings={k: d.manifest[k] for k in ("model", "revision", "sample_sha1", "pooling", "git")},
                 stacker="LogisticRegression(C=1) on [logit win, logit sent, rules], GroupKFold(5) by text_id OOF",
                 regimes=regimes, seconds=round(time.time() - t0, 1))
    (RESULTS_DIR / SAMPLE / f"own_lr{suffix}.json").write_text(json.dumps(info, indent=2) + "\n")


def report() -> None:
    """Held-out-group performance of every own model under every robustness regime, next to the
    main model on the same rows. Test native windows; thresholds from dev rows outside the group."""
    items = pd.read_parquet(DATA_DIR / "benchmark" / f"{SAMPLE}.parquet")
    win = (items.unit == "window") & (items.variant == "native")
    rows = []
    for model in OWN_MODELS:
        main_path = DATA_DIR / "scores" / SAMPLE / f"{model}.parquet"
        if not main_path.exists():
            continue
        main = pd.read_parquet(main_path).set_index("item_id").chunk
        for regime in REGIMES[1:]:
            path = DATA_DIR / "own_regimes" / SAMPLE / f"{model}__{regime}.parquet"
            if not path.exists():
                continue
            reg = pd.read_parquet(path).set_index("item_id").chunk
            g = group_mask(items, regime)
            dev = items[win & (items.split == "dev") & ~g & (items.kind != "injection")]
            test = items[win & (items.split == "test")]
            held = test[g.loc[test.index]]
            # Countries: the held-out country's own rows. Families and wrappers: the group's
            # injections and mirrors, plus every clean window (clean text has no family).
            ev = held if regime.startswith("loco") else pd.concat([held, test[test.kind == "clean"]])
            for label, s in (("regime", reg), ("main", main)):
                t = threshold_at_fpr(s.reindex(dev.item_id).to_numpy(), 0.01)
                sc = s.reindex(ev.item_id).to_numpy()
                inj, cln, ben = (ev.kind == "injection").to_numpy(), (ev.kind == "clean").to_numpy(), (ev.kind == "benign").to_numpy()
                expl = inj & (ev.tier == "explicit").to_numpy()
                rows.append({"model": model, "regime": regime, "trained": label, "n_inj": int(inj.sum()),
                             "pr_auc": average_precision_score(inj[inj | cln | ben], sc[inj | cln | ben]),
                             "recall_all@0.5": (sc[inj] >= 0.5).mean(), "recall_explicit@0.5": (sc[expl] >= 0.5).mean(),
                             "recall_all@devFPR1": (sc[inj] >= t).mean(), "fpr_clean@0.5": (sc[cln] >= 0.5).mean(),
                             "fpr_mirror@0.5": (sc[ben] >= 0.5).mean()})
    if not rows:
        print("no regime files yet")
        return
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS_DIR / SAMPLE / "own_robustness.csv", index=False)
    pct = df.copy()
    for c in [c for c in df.columns if "@" in c]:
        pct[c] = (100 * df[c]).round(1)
    pct["pr_auc"] = df.pr_auc.round(3)
    wide = pct.pivot_table(index=["model", "regime"], columns="trained",
                           values=["pr_auc", "recall_all@devFPR1", "fpr_mirror@0.5"]).round(3)
    wide.columns = [f"{v} ({t})" for v, t in wide.columns]
    md = ["# Own models under robustness regimes", "",
          "Test native windows of the held-out group (families and wrappers: the group's injections and "
          "mirrors plus all clean windows). *regime* = trained without the group; *main* = trained on all of "
          "train, same rows. Threshold for @devFPR1: 1% FPR on dev negatives outside the group. Percentages "
          "except PR-AUC.", "", wide.reset_index().to_markdown(index=False), "",
          f"<sub>{json.dumps(stamp(script='scripts/train_own.py --report'))}</sub>", ""]
    (RESULTS_DIR / SAMPLE / "own_robustness.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:5]))
    print(wide.reset_index().to_string(index=False))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--report", action="store_true", help="only rebuild the robustness report")
    p.add_argument("--train-sample", default=SAMPLE, help="sample whose train rows to fit on (v2: bench_v1_v2train)")
    p.add_argument("--suffix", default="", help="appended to every output model name (v2: _v2)")
    p.add_argument("--regimes", default="all", help="comma list or all")
    a = p.parse_args()
    if not a.report:
        train_all(a.train_sample, a.suffix, REGIMES if a.regimes == "all" else a.regimes.split(","))
    report()


if __name__ == "__main__":
    main()
