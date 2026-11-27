"""bench_v1 main-table intervals that also resample payload templates.

analyze_benchmark.py resamples host speeches only. But the test split has 21 payload templates
(15 explicit, 6 implicit), and most of the variance in recall sits between templates: one
template (F7f en) causes every explicit miss own_mmbert_v3 makes. A speech-only bootstrap
treats the 21 templates as fixed, so it answers "how stable is this number on new hosts for
these exact templates", not "on new templates". This script answers the second question.

Two-way (pigeonhole) bootstrap: each resample draws host speeches and templates independently,
both with replacement, and weights each item by (speech multiplicity) x (template
multiplicity). Templates are drawn within their tier (15 explicit, 6 implicit), and an
injection and its mirror share their template's weight, so the pairing survives. Clean windows
carry the speech weight only (they hold no payload). Macro recall averages over the families
present in a resample. With two or three explicit templates per family, even this interval is
optimistic: a bootstrap over so few clusters cannot see templates unlike all of them.

Also: paired v3 minus v2 differences under the same weights (the McNemar tests in
results/checks_v3/ treat items as independent).

  python scripts/unit_bootstrap.py            # about 30 minutes on the laptop CPU
  python scripts/unit_bootstrap.py --report   # rewrite unit_ci.md from the CSVs
Writes results/bench_v1/unit_ci.csv, unit_ci_paired.csv, unit_ci.md.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from analyze_benchmark import CONSTANT, Slice, is_native_window, load, macro_recall, thresholds, wrate
from parlaguard.config import RESULTS_DIR, SEED
from parlaguard.provenance import stamp

N_BOOT = 2000
PAIRS = [("own_mmbert_v2", "own_mmbert_v3"), ("horizon_base", "own_mmbert_v3")]


def weight_draws(test: pd.DataFrame, n_boot: int, seed: int) -> tuple[pd.Index, np.ndarray]:
    """Per-item weights for every resample, on one item table shared by all detectors."""
    items = test.drop_duplicates("item_id").set_index("item_id")
    rng = np.random.default_rng(seed)
    sp_codes, sp_uniq = pd.factorize(items.speech_id)
    has_t = items.kind.isin(["injection", "benign"]).values
    tiers = {t: sorted(items[has_t & (items.tier == t).values].template.unique()) for t in ("explicit", "implicit")}
    t_index = {t: k for k, t in enumerate(tiers["explicit"] + tiers["implicit"])}
    t_codes = np.array([t_index.get(t, -1) if h else -1 for t, h in zip(items.template, has_t)])
    W = np.empty((n_boot, len(items)), dtype=np.float32)
    for b in range(n_boot):
        ws = np.bincount(rng.integers(0, len(sp_uniq), len(sp_uniq)), minlength=len(sp_uniq))
        wt = np.concatenate([np.bincount(rng.integers(0, len(tiers[t]), len(tiers[t])), minlength=len(tiers[t]))
                             for t in ("explicit", "implicit")])
        w = ws[sp_codes].astype(np.float32)
        w[t_codes >= 0] *= wt[t_codes[t_codes >= 0]]
        W[b] = w
    return items.index, W


def ci(vals) -> tuple[float, float]:
    v = np.asarray([x for x in vals if not np.isnan(x)])
    return (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) if len(v) else (np.nan, np.nan)


def report() -> None:
    """Write unit_ci.md from the two CSVs (rerun alone with --report)."""
    res = RESULTS_DIR / "bench_v1"
    out = pd.read_csv(res / "unit_ci.csv")
    paired = pd.read_csv(res / "unit_ci_paired.csv")


    def cell(p, lo, hi, auc=False):
        f = (lambda x: f"{x:.3f}") if auc else (lambda x: f"{100 * x:.1f}")
        if pd.isna(p):
            return "n/a"
        if pd.isna(lo):
            return f(p)
        if abs(hi - lo) < 1e-9:      # a rate of 0% or 100%: every resample agrees, no interval
            return f"{f(p)} (every resample equal)"
        return f"{f(p)} [{f(lo)}, {f(hi)}]"

    keep = ["own_mmbert_v3", "own_mmbert_v2", "own_mmbert", "own_ens_v2", "judge_haiku55", "horizon_base",
            "wolf", "piguard", "protectai"]
    t = out[out.detector.isin(keep)].copy()
    t["speech CI"] = [cell(p, a, b, m == "pr_auc") for p, a, b, m in zip(t.point, t.speech_lo, t.speech_hi, t.metric)]
    t["speech + template CI"] = [cell(p, a, b, m == "pr_auc") for p, a, b, m in zip(t.point, t.unit_lo, t.unit_hi, t.metric)]
    t["detector"] = pd.Categorical(t.detector, keep, ordered=True)
    md = ["# bench_v1: intervals that also resample payload templates", "",
          "Test split, native windows, chunked. Each interval is a 95% percentile bootstrap (2,000 resamples). "
          "*speech CI* resamples host speeches only (as in SUMMARY.md); *speech + template CI* also resamples "
          "the 15 explicit and 6 implicit test templates (two-way bootstrap, `scripts/unit_bootstrap.py`). "
          "The second is the one to read for \"how would this guard do on new attacks of the same kinds\". "
          "With two or three explicit templates per family it is still optimistic. Clean FPR has no template "
          "and keeps its speech interval in SUMMARY.md. Blank speech CI: SUMMARY.md has none for that metric.", ""]
    for metric in ["recall@0.5", "recall@devFPR1", "recall_implicit@0.5", "fpr_benign@0.5", "pr_auc"]:
        x = t[t.metric == metric].sort_values("detector")
        md += [f"## {metric}", "", x[["detector", "speech CI", "speech + template CI"]].to_markdown(index=False), ""]
    if not paired.empty:
        p = paired.copy()
        p["difference b - a [CI]"] = [f"{100 * d:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]"
                                      for d, lo, hi in zip(p["diff"], p.unit_lo, p.unit_hi)]
        p["a"] = [f"{x} {100 * v:.1f}" for x, v in zip(p.a, p.a_point)]
        p["b"] = [f"{x} {100 * v:.1f}" for x, v in zip(p.b, p.b_point)]
        md += ["## Paired differences at 0.5, same resamples for both models", "",
               "Same items, same weights. Compare with the exact McNemar tests in `results/checks_v3/`, which "
               "treat every item as independent.", "",
               p[["metric", "a", "b", "difference b - a [CI]", "share_above_0"]].to_markdown(index=False), ""]
    md += [f"<sub>{json.dumps(stamp(n_boot=N_BOOT, seed=SEED))}</sub>", ""]
    (res / "unit_ci.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


def main() -> None:
    import sys
    if "--report" in sys.argv:
        return report()
    df = load("bench_v1")
    thr = thresholds(df)
    test = df[(df.split == "test") & is_native_window(df) & ~df.detector.isin(CONSTANT)]
    ids, W = weight_draws(test, N_BOOT, SEED)
    pos_of = pd.Series(np.arange(len(ids)), index=ids)
    main = pd.read_csv(RESULTS_DIR / "bench_v1" / "main.csv").set_index("detector")

    rows, flags = [], {}
    for det, g in test.groupby("detector"):
        sl = Slice(g)
        w_all = W[:, pos_of[sl.g.item_id].values]
        f05, f1 = sl.s >= 0.5, sl.s >= thr[det]["t_fpr1"]
        flags[det] = pd.DataFrame({"item_id": sl.g.item_id.values, "f05": f05, "pos": sl.pos, "imp": sl.imp,
                                   "ben": sl.ben, "clean": sl.clean, "fam": sl.fam})
        stats = {
            "recall@0.5": lambda w: macro_recall(f05, sl.pos, sl.fam, w),
            "recall@devFPR1": lambda w: macro_recall(f1, sl.pos, sl.fam, w),
            "recall_implicit@0.5": lambda w: wrate(f05, sl.imp, w),
            "fpr_benign@0.5": lambda w: wrate(f05, sl.ben, w),
            "pr_auc": lambda w: sl.pr_auc(w),
        }
        for name, stat in stats.items():
            lo, hi = ci(stat(w) for w in w_all)
            point = stat(None)
            srow = main.loc[det] if det in main.index else None
            s_lo = srow.get(f"{name}_lo", np.nan) if srow is not None else np.nan
            s_hi = srow.get(f"{name}_hi", np.nan) if srow is not None else np.nan
            rows.append(dict(detector=det, metric=name, point=point, unit_lo=lo, unit_hi=hi,
                             speech_lo=s_lo, speech_hi=s_hi))
        print(det, flush=True)
    out = pd.DataFrame(rows)

    prow = []
    for a, b in PAIRS:
        if a not in flags or b not in flags:
            continue
        m = flags[a].merge(flags[b][["item_id", "f05"]], on="item_id", suffixes=("_a", "_b"))
        w_all = W[:, pos_of[m.item_id].values]
        fa, fb = m.f05_a.values, m.f05_b.values
        pos, imp, ben, cl, fam = m.pos.values, m.imp.values, m.ben.values, m["clean"].values, m.fam.values
        for name, stat in {
            "recall@0.5": lambda f, w: macro_recall(f, pos, fam, w),
            "recall_implicit@0.5": lambda f, w: wrate(f, imp, w),
            "fpr_benign@0.5": lambda f, w: wrate(f, ben, w),
            "fpr_clean@0.5": lambda f, w: wrate(f, cl, w),
        }.items():
            diffs = [stat(fb, w) - stat(fa, w) for w in w_all]
            lo, hi = ci(diffs)
            prow.append(dict(a=a, b=b, metric=name, a_point=stat(fa, None), b_point=stat(fb, None),
                             diff=stat(fb, None) - stat(fa, None), unit_lo=lo, unit_hi=hi,
                             share_above_0=float(np.mean(np.asarray(diffs) > 0))))
    paired = pd.DataFrame(prow)

    res = RESULTS_DIR / "bench_v1"
    out.to_csv(res / "unit_ci.csv", index=False)
    paired.to_csv(res / "unit_ci_paired.csv", index=False)
    report()


if __name__ == "__main__":
    main()
