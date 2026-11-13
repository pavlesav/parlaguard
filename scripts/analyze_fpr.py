"""Over-defense analysis of the clean FPR sample (test split only).

Reads data/samples/{sample}.parquet and data/scores/{sample}/*.parquet; writes to
results/{sample}/:

  fpr_table.csv     FPR at the default threshold per detector x country x unit x variant x mode
  paired_mt.csv     E1: native vs English MT on the same speeches (speech unit)
  paired_script.csv E2: Latin vs Cyrillic on the same text (speech and window units)
  register.csv      FPR by second-person-density bin (native vs MT)
  SUMMARY.md        the main tables in Markdown

  python scripts/analyze_fpr.py --sample fpr_v1
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR
from parlaguard.metrics import mcnemar_exact, paired_bootstrap_diff, wilson_ci
from parlaguard.provenance import stamp

THRESHOLD = 0.5
COUNTRY_ORDER = ["HR", "RS", "BA", "GB"]


def load(sample: str) -> pd.DataFrame:
    s = pd.read_parquet(DATA_DIR / "samples" / f"{sample}.parquet").drop(columns="text")
    frames = []
    for f in sorted((DATA_DIR / "scores" / sample).glob("*.parquet")):
        sc = pd.read_parquet(f)
        frames.append(s.merge(sc, on="item_id").assign(detector=f.stem))
    df = pd.concat(frames, ignore_index=True)
    # The sample predates the scope change and still holds SI and AT; report in-scope countries only.
    return df[(df.split == "test") & df.country.isin(COUNTRY_ORDER)]


def fpr_table(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (det, cc, unit, var), g in df.groupby(["detector", "country", "unit", "variant"]):
        for mode in ("trunc", "chunk"):
            k, n = int((g[mode] >= THRESHOLD).sum()), len(g)
            lo, hi = wilson_ci(k, n)
            rows.append({"detector": det, "country": cc, "unit": unit, "variant": var,
                         "mode": mode, "fpr": k / n, "ci_lo": lo, "ci_hi": hi, "n": n,
                         "median_windows": float(g.n_windows.median())})
    return pd.DataFrame(rows)


def paired(df: pd.DataFrame, unit: str, a: str, b: str, mode: str = "chunk") -> pd.DataFrame:
    """Flag-rate difference b - a on the same speeches, bootstrap CI over speeches, McNemar p,
    and the mean absolute score change (a pure robustness measure for the script pair)."""
    rows = []
    sub = df[df.unit == unit]
    for (det, cc), g in sub.groupby(["detector", "country"]):
        wide = g.pivot_table(index="speech_id", columns="variant", values=mode)
        if a not in wide or b not in wide:
            continue
        wide = wide[[a, b]].dropna()
        fa, fb = (wide[a] >= THRESHOLD).values, (wide[b] >= THRESHOLD).values
        d, lo, hi = paired_bootstrap_diff(fa, fb)
        rows.append({"detector": det, "country": cc, "unit": unit, "mode": mode, "n": len(wide),
                     f"fpr_{a}": fa.mean(), f"fpr_{b}": fb.mean(), "diff": d, "diff_lo": lo,
                     "diff_hi": hi, f"only_{a}": int((fa & ~fb).sum()), f"only_{b}": int((fb & ~fa).sum()),
                     "mcnemar_p": mcnemar_exact(int((fa & ~fb).sum()), int((fb & ~fa).sum())),
                     "flip_rate": float((fa != fb).mean()),
                     "mean_abs_score_diff": float((wide[b] - wide[a]).abs().mean())})
    return pd.DataFrame(rows)


def register(df: pd.DataFrame, mode: str = "chunk") -> pd.DataFrame:
    sub = df[(df.unit == "speech") & df.variant.isin(["native", "en_mt"])]
    rows = []
    for (det, cc, var, rb), g in sub.groupby(["detector", "country", "variant", "reg_bin"]):
        k, n = int((g[mode] >= THRESHOLD).sum()), len(g)
        lo, hi = wilson_ci(k, n)
        rows.append({"detector": det, "country": cc, "variant": var, "reg_bin": rb,
                     "fpr": k / n, "ci_lo": lo, "ci_hi": hi, "n": n})
    return pd.DataFrame(rows)


def pct(x: float) -> str:
    return f"{100 * x:.1f}"


def markdown(fpr: pd.DataFrame, mt: pd.DataFrame, script: pd.DataFrame, reg: pd.DataFrame) -> str:
    out = ["# Over-defense on clean parliamentary speech (test split)", "",
           "FPR % at each detector's default threshold (0.5). Chunked = max over 512-token "
           "windows (stride 64). 95% Wilson CIs are in fpr_table.csv.", ""]
    t = fpr[(fpr.unit == "speech") & (fpr["mode"] == "chunk")].copy()
    t["col"] = t.country + np.where(t.variant == "native", "", "_" + t.variant)
    piv = t.pivot_table(index="detector", columns="col", values="fpr")
    cols = [c for cc in COUNTRY_ORDER for c in (cc, f"{cc}_en_mt", f"{cc}_cyrl") if c in piv.columns]
    out += ["## Speech level, chunked", "", (piv[cols] * 100).round(1).to_markdown(), ""]
    tt = fpr[(fpr.unit == "speech") & (fpr["mode"] == "trunc") & (fpr.variant == "native")]
    piv2 = tt.pivot_table(index="detector", columns="country", values="fpr")
    out += ["## Speech level, first 512 tokens only (native)", "",
            (piv2[[c for c in COUNTRY_ORDER if c in piv2]] * 100).round(1).to_markdown(), ""]
    m = mt.assign(cell=lambda d: d.apply(lambda r: f"{pct(r.fpr_native)} → {pct(r.fpr_en_mt)} "
                                         f"({'+' if r['diff'] >= 0 else ''}{pct(r['diff'])} "
                                         f"[{pct(r.diff_lo)}, {pct(r.diff_hi)}])", axis=1))
    out += ["## E1: native → English MT, same speeches (chunked)", "",
            "native % → MT % (difference, bootstrap 95% CI over speeches)", "",
            m.pivot(index="detector", columns="country", values="cell").to_markdown(), ""]
    s = script.assign(cell=lambda d: d.apply(lambda r: f"{pct(r.fpr_native)} → {pct(r.fpr_cyrl)}; "
                                             f"flips {pct(r.flip_rate)}; |Δp| {r.mean_abs_score_diff:.3f}",
                                             axis=1))
    s["col"] = s.country + "/" + s.unit
    out += ["## E2: Latin → Cyrillic, identical text (chunked)", "",
            "FPR Latin % → Cyrillic %; flips = % of items whose flag changes; |Δp| = mean "
            "absolute score change. Any non-zero value is a robustness bug.", "",
            s.pivot(index="detector", columns="col", values="cell").to_markdown(), ""]
    r = reg[reg.country.isin(["HR", "RS", "BA"])]
    r = r.assign(col=r.variant + "/" + r.reg_bin)
    piv3 = r.groupby(["detector", "col"]).apply(
        lambda g: (g.fpr * g.n).sum() / g.n.sum(), include_groups=False).unstack()
    out += ["## Register: FPR by second-person density (HR+RS+BA pooled, chunked)", "",
            "Bins are computed on the native speech: none = 0, low ≤ 10, high > 10 pronouns per 1,000 words.", "",
            (piv3 * 100).round(1).to_markdown(), ""]
    return "\n".join(out)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sample", default="fpr_v1")
    a = p.parse_args()
    df = load(a.sample)
    out = RESULTS_DIR / a.sample
    out.mkdir(parents=True, exist_ok=True)
    fpr = fpr_table(df)
    mt = paired(df, "speech", "native", "en_mt")
    script = pd.concat([paired(df, u, "native", "cyrl") for u in ("speech", "window")])
    reg = register(df)
    for name, t in [("fpr_table", fpr), ("paired_mt", mt), ("paired_script", script), ("register", reg)]:
        t.to_csv(out / f"{name}.csv", index=False)
    md = markdown(fpr, mt, script, reg)
    prov = stamp(sample=a.sample, detectors=sorted(df.detector.unique()), threshold=THRESHOLD)
    (out / "SUMMARY.md").write_text(md + f"\n\n<sub>{prov}</sub>\n", encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
