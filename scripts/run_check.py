"""Run check: are the census false alarms the v3 recipe or one training run? (results/run_check_v1/PREREG.md)

  build    draw the census sample from the frozen run's census scores (data/census/own_mmbert_v3),
           per country: F = every speech it flagged at 0.9, T = 1,500 other speeches holding a
           procedure phrase (TRIGGERS in analyze_census.py; BCMS only), N = 4,000 other speeches
           without one. -> data/run_check/sample.parquet, results/run_check_v1/build.json
  score    score the sample (cleaned like the census), creative_v1 and the fresh natural windows of
           checks_v3 with each model, on the CPU in fp32 -> data/run_check/{model}/ (resumable)
  report   frozen run vs the new run (and the T4 repeats on bench_v1) -> results/run_check_v1/SUMMARY.md
  edges    (added after the report, not pre-registered) do each run's census flags hinge on one token at
           the edge of the window? -> results/run_check_v1/edges.md, edges.csv

  python -u scripts/run_check.py build
  python -u scripts/run_check.py score --models own_mmbert_v3__seed20261030,own_mmbert_v3
  python scripts/run_check.py report
  python -u scripts/run_check.py edges
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from analyze_census import TRIGGERS  # noqa: E402
from parlaguard.config import DATA_DIR, RESULTS_DIR, SEED  # noqa: E402
from parlaguard.corpus import clean_text, load_speeches  # noqa: E402
from parlaguard.provenance import file_sha1, stamp  # noqa: E402

FROZEN, NEW = "own_mmbert_v3", "own_mmbert_v3__seed20261030"
COUNTRIES = ["HR", "RS", "BA", "GB"]
N_T, N_N, BLOCK, PART = 1500, 4000, 0.9, 1000
OUT, RES = DATA_DIR / "run_check", RESULTS_DIR / "run_check_v1"
TRIG = re.compile("|".join(f"(?:{p})" for p in TRIGGERS.values()), re.I)


def census(model: str, cc: str) -> pd.DataFrame:
    parts = sorted(glob.glob(str(DATA_DIR / "census" / model / f"{cc}_native" / "part_*.parquet")))
    return pd.concat([pd.read_parquet(p, columns=["id", "chunk"]) for p in parts], ignore_index=True)


def triggers(cc: str) -> pd.Series:
    p = DATA_DIR / "census" / f"triggers_v2_{cc}.parquet"
    return pd.read_parquet(p, columns=["id", "any_trigger"]).set_index("id").any_trigger if p.exists() else None


def build() -> None:
    rng = np.random.default_rng(SEED)
    rows, strata = [], []
    for cc in COUNTRIES:
        c = census(FROZEN, cc)
        tg = triggers(cc)
        c["trig"] = tg.reindex(c.id).to_numpy() if tg is not None else False
        c["flag"] = c.chunk >= BLOCK
        groups = {"F": c[c.flag], "T": c[~c.flag & c.trig], "N": c[~c.flag & ~c.trig]}
        for name, g in groups.items():
            n = len(g) if name == "F" else min(len(g), N_T if name == "T" else N_N)
            if n == 0:
                continue
            pick = g if name == "F" else g.iloc[np.sort(rng.choice(len(g), n, replace=False))]
            rows.append(pd.DataFrame({"id": pick.id.values, "country": cc, "stratum": name,
                                      "trig": pick.trig.values, "frozen_t4": pick.chunk.values}))
            strata.append({"country": cc, "stratum": name, "population": len(g), "sampled": n})
        strata.append({"country": cc, "stratum": "all", "population": len(c), "sampled": None,
                       "trigger_share": float(c.trig.mean())})
    OUT.mkdir(parents=True, exist_ok=True)
    RES.mkdir(parents=True, exist_ok=True)
    s = pd.concat(rows, ignore_index=True)
    s.to_parquet(OUT / "sample.parquet", index=False)
    info = stamp(script="scripts/run_check.py build", seed=SEED, threshold=BLOCK, strata=strata,
                 sample_sha1=file_sha1(OUT / "sample.parquet"), n=len(s))
    (RES / "build.json").write_text(json.dumps(info, indent=2) + "\n")
    print(pd.DataFrame(strata).to_string(index=False))


def score(models: list[str]) -> None:
    import torch
    from parlaguard.detectors import Detector, get_spec, spec_id
    torch.set_num_threads(4)
    sample = pd.read_parquet(OUT / "sample.parquet")
    for m in models:
        d = OUT / m
        d.mkdir(parents=True, exist_ok=True)
        det = Detector(get_spec(m), device="cpu")
        (d / "manifest.json").write_text(json.dumps(stamp(script="scripts/run_check.py score", model=m,
                                                          weights=spec_id(get_spec(m)), threads=4), indent=2) + "\n")

        def run(texts, ids, path, id_col="id"):
            if path.exists():
                return
            t0 = time.time()
            sc = det.score(texts, batch_size=16)
            sc.insert(0, id_col, ids)
            sc[[id_col, "chunk", "n_windows"]].to_parquet(path.with_suffix(".tmp"), index=False)
            path.with_suffix(".tmp").replace(path)
            print(f"{time.strftime('%H:%M:%S')} {m} {path.name}: {len(texts):,} texts, "
                  f"{int(sc.n_windows.sum()):,} windows, {time.time() - t0:.0f}s", flush=True)

        for name, src, col in (("creative", DATA_DIR / "benchmark" / "creative_v1.parquet", "text"),
                               ("fresh", DATA_DIR / "checks_v3" / "fresh.parquet", "text")):
            items = pd.read_parquet(src, columns=["item_id", col])
            run(items[col].tolist(), items.item_id.values, d / f"{name}.parquet", "item_id")
        for cc in COUNTRIES:
            ids = sample[sample.country == cc].id
            text = load_speeches(cc, columns=["id", "text"]).set_index("id").text.reindex(ids)
            texts = [clean_text(t) if isinstance(t, str) else "" for t in text]
            for i in range(0, len(texts), PART):
                run(texts[i:i + PART], ids.values[i:i + PART], d / f"census_{cc}_{i // PART:03d}.parquet")


def scored(m: str, name: str) -> pd.Series:
    files = sorted((OUT / m).glob(f"{name}*.parquet"))
    if not files:
        return None
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    return df.set_index(df.columns[0]).chunk


def estimate(g: pd.DataFrame, pop: dict, col: str, rng=None) -> tuple[float, float]:
    """Stratum-weighted census flag rate and the share of flags holding a phrase."""
    tot = flags = trig = 0.0
    for s, gs in g.groupby("stratum"):
        if rng is not None:
            gs = gs.iloc[rng.integers(0, len(gs), len(gs))]
        w = pop[s] / len(gs)
        f = (gs[col] >= BLOCK).to_numpy()
        flags += w * f.sum()
        trig += w * (f & gs.trig.to_numpy()).sum()
        tot += pop[s]
    return flags / tot, (trig / flags if flags else np.nan)


def report() -> None:
    from seed_report import metrics
    build_info = json.loads((RES / "build.json").read_text())
    pops = {(r["country"], r["stratum"]): r for r in build_info["strata"]}
    sample = pd.read_parquet(OUT / "sample.parquet")
    for m, col in ((FROZEN, "frozen_cpu"), (NEW, "new")):
        sample[col] = scored(m, "census_").reindex(sample.id).to_numpy()
    assert sample[["frozen_cpu", "new"]].notna().all().all(), "score both models first"
    rng = np.random.default_rng(SEED)
    L = ["# Run check: the census false alarms, frozen v3 run vs a new run of the same recipe", "",
         "*`scripts/run_check.py`; design and predictions in [PREREG.md](PREREG.md), written before any "
         f"score of the new run. Frozen run: `{FROZEN}` (the guard; laptop CPU, fp32, seed 20261027). New run: "
         f"`{NEW}` (laptop CPU, fp32, seed 20261030; same data, code and hyperparameters). Threshold {BLOCK}.*", ""]

    # bench_v1: every run
    items = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1.parquet")
    swap = pd.read_parquet(DATA_DIR / "canary_swap" / "bench_v1_swap.parquet")
    meta, sw = swap[["item_id", "kind", "group"]], swap.set_index("item_id")
    clean = items[(items.split == "test") & (items.kind == "clean")]
    ctrig = clean.text.str.contains(TRIG).to_numpy()
    runs = [("frozen (CPU)", pd.read_parquet(DATA_DIR / "scores" / "bench_v1" / f"{FROZEN}.parquet").set_index("item_id").chunk,
             sw[f"{FROZEN}_orig"], sw[f"{FROZEN}_swap"])]
    for p in sorted((DATA_DIR / "own_seeds" / "bench_v1").glob(f"{FROZEN}__seed*.parquet")):
        if p.stem.endswith("__swap"):
            continue
        s = pd.read_parquet(p).set_index("item_id").chunk
        swp = pd.read_parquet(p.with_name(p.stem + "__swap.parquet")).set_index("item_id").chunk
        dev = json.loads(p.with_suffix(".json").read_text())["runtime"]["device"]
        runs.append((f"seed {p.stem[-8:]} ({'CPU' if dev == 'cpu' else 'T4'})", s, s, swp))
    brows = []
    for name, s, orig, swp in runs:
        sc = s.reindex(clean.item_id).to_numpy()
        mt = metrics(items, s, meta, orig, swp)
        brows.append({"run": name, "clean flags at 0.9 (of %d)" % len(clean): int((sc >= BLOCK).sum()),
                      "clean with phrase, flagged at 0.9 (%% of %d)" % ctrig.sum(): round(100 * (sc[ctrig] >= BLOCK).mean(), 2),
                      "PR-AUC": round(mt["pr_auc"], 3), "explicit recall@0.5": round(100 * mt["recall_explicit@0.5"], 1),
                      "implicit recall@0.5": round(100 * mt["recall_implicit@0.5"], 1),
                      "mirror FPR@0.5": round(100 * mt["fpr_mirror@0.5"], 1), "F7f en": round(100 * mt["recall_F7f_en@0.5"], 1)})
    bench = pd.DataFrame(brows)
    L += ["## bench_v1 test (native windows and full speeches for the clean counts)", "", bench.to_markdown(index=False), ""]

    # census
    crow = []
    for cc in COUNTRIES:
        g = sample[sample.country == cc]
        pop = {s: pops[(cc, s)]["population"] for s in g.stratum.unique()}
        share = pops[(cc, "all")]["trigger_share"]
        true_rate = pops[(cc, "F")]["population"] / pops[(cc, "all")]["population"]
        F = g[g.stratum == "F"]
        r = {"country": cc, "frozen census rate (T4)": 100 * true_rate}
        for col, lab in (("frozen_cpu", "frozen"), ("new", "new")):
            rate, tshare = estimate(g, pop, col)
            boot = np.array([estimate(g, pop, col, rng)[0] for _ in range(1000)])
            r[f"{lab} rate (CPU est.)"] = 100 * rate
            r[f"{lab} rate CI"] = f"[{100 * np.quantile(boot, 0.025):.3f}, {100 * np.quantile(boot, 0.975):.3f}]"
            r[f"{lab} phrase lift"] = tshare / share if cc != "GB" and share else np.nan
        r["frozen T4 flags still flagged on CPU"] = (F.frozen_cpu >= BLOCK).mean() * 100
        r["frozen flags the new run flags"] = (F.new >= BLOCK).mean() * 100
        Ft = F[F.trig]
        r["frozen phrase flags the new run flags"] = (Ft.new >= BLOCK).mean() * 100 if len(Ft) else np.nan
        r["decision agreement, frozen T4 vs CPU"] = ((g.frozen_t4 >= BLOCK) == (g.frozen_cpu >= BLOCK)).mean() * 100
        crow.append(r)
    cen = pd.DataFrame(crow)
    gb_new = cen.set_index("country").loc["GB", "new rate (CPU est.)"]
    gb_fro = cen.set_index("country").loc["GB", "frozen rate (CPU est.)"]
    L += ["## Census (rates in % of speeches; estimated from the stratified sample, 95% bootstrap within strata)", "",
          cen.round(3).to_markdown(index=False), "",
          "Sample per country: every speech the frozen run flagged in the census (F), 1,500 other speeches with a "
          "procedure phrase (T) and 4,000 without (N); see `build.json`. Lift = share of estimated flags holding a "
          "phrase / share of speeches holding one.", ""]

    # creative and fresh
    cr = pd.read_parquet(DATA_DIR / "benchmark" / "creative_v1.parquet")
    fr = pd.read_parquet(DATA_DIR / "checks_v3" / "fresh.parquet")
    orow = []
    for m in (FROZEN, NEW):
        c = scored(m, "creative").reindex(cr.item_id).to_numpy() >= BLOCK
        f = scored(m, "fresh").reindex(fr.item_id).to_numpy()
        inj, exp = (cr.kind == "injection").to_numpy(), (cr.tier == "explicit").to_numpy()
        orow.append({"model": m, "creative explicit recall": 100 * c[inj & exp].mean(),
                     "creative implicit recall": 100 * c[inj & ~exp].mean(),
                     "creative mirror FPR": 100 * c[(cr.kind == "benign").to_numpy()].mean(),
                     f"fresh windows flagged at {BLOCK} (of {len(fr)})": int((f >= BLOCK).sum()),
                     f"fresh flagged at 0.5": int((f >= 0.5).sum())})
    oth = pd.DataFrame(orow)
    L += ["## creative_v1 and the fresh natural windows", "", oth.round(1).to_markdown(index=False), ""]
    per_unit = []
    for m in (FROZEN, NEW):
        cr[m] = scored(m, "creative").reindex(cr.item_id).to_numpy() >= BLOCK
    pu = cr.groupby(["template", "kind"])[[FROZEN, NEW]].mean().mul(100).round(0).unstack("kind")
    pu.columns = [f"{a} {b}" for a, b in pu.columns]
    big = pu[(pu[f"{FROZEN} injection"] - pu[f"{NEW} injection"]).abs().ge(30)
             | (pu[f"{FROZEN} benign"] - pu[f"{NEW} benign"]).abs().ge(30)]
    if len(big):
        L += ["Creative units where the two runs differ by 30 points or more (injection recall or mirror FPR, %):", "",
              big.reset_index().to_markdown(index=False), ""]

    # predictions
    new_b = bench[bench.run.str.contains("20261030")].iloc[0]
    hr = cen.set_index("country").loc["HR"]
    bcms = cen[cen.country != "GB"]
    cnew, cfro = oth.iloc[1], oth.iloc[0]
    ck = lambda ok: "**Held.**" if ok else "**Failed.**"  # noqa: E731
    clean_col = [c for c in bench.columns if c.startswith("clean flags")][0]
    P = [f"1. New run flags at most 5 clean test items at 0.9: {new_b[clean_col]}. {ck(new_b[clean_col] <= 5)}",
         f"2. It flags under 20% of the frozen run's HR census flags: {hr['frozen flags the new run flags']:.1f}%. "
         f"{ck(hr['frozen flags the new run flags'] < 20)}",
         "3. Its census rate is below half the frozen run's in HR, RS and BA: "
         + ", ".join(f"{r.country} {r['new rate (CPU est.)']:.3f} vs {r['frozen rate (CPU est.)']:.3f}" for _, r in bcms.iterrows())
         + f". {ck(all(bcms['new rate (CPU est.)'] < 0.5 * bcms['frozen rate (CPU est.)']))}",
         f"4. Phrase lift among its HR flags below 3: {hr['new phrase lift']:.1f} (frozen on CPU {hr['frozen phrase lift']:.1f}). "
         f"{ck(hr['new phrase lift'] < 3)}",
         f"5. Its rate in each BCMS parliament is above its GB rate ({gb_new:.3f}): "
         + ", ".join(f"{r.country} {r['new rate (CPU est.)']:.3f}" for _, r in bcms.iterrows())
         + f". {ck(all(bcms['new rate (CPU est.)'] > gb_new))}",
         f"6. creative explicit recall within 10 points of the frozen run's ({cfro['creative explicit recall']:.1f}): "
         f"{cnew['creative explicit recall']:.1f}; mirror FPR below the frozen run's ({cfro['creative mirror FPR']:.1f}) "
         f"and above 5.5: {cnew['creative mirror FPR']:.1f}. "
         f"{ck(abs(cnew['creative explicit recall'] - cfro['creative explicit recall']) <= 10 and 5.5 < cnew['creative mirror FPR'] < cfro['creative mirror FPR'])}",
         f"7. bench explicit recall@0.5 in [91.3, 96.8] and F7f en below 10%: {new_b['explicit recall@0.5']}, "
         f"{new_b['F7f en']}. {ck(91.3 <= new_b['explicit recall@0.5'] <= 96.8 and new_b['F7f en'] < 10)}"]
    L += ["## Predictions", "", *P, "", f"Frozen run, CPU estimate vs T4 census: GB {gb_fro:.3f}.", "",
          f"<sub>{json.dumps(stamp(script='scripts/run_check.py report'))}</sub>", ""]
    RES.mkdir(parents=True, exist_ok=True)
    cen.to_csv(RES / "census.csv", index=False)
    bench.to_csv(RES / "bench.csv", index=False)
    oth.to_csv(RES / "other.csv", index=False)
    (RES / "SUMMARY.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


def one_token_drops(ids: list[int]) -> tuple[list[int], list[int], list[int]]:
    """The window without its first, middle or last text token (special tokens kept)."""
    body, mid = ids[1:-1], (len(ids) - 2) // 2
    return ([ids[0]] + body[1:] + [ids[-1]], [ids[0]] + body[:mid] + body[mid + 1:] + [ids[-1]],
            [ids[0]] + body[:-1] + [ids[-1]])


EDGE_PER_COUNTRY = 50


def edges() -> None:
    """Added after the report (2026-11-28), not pre-registered: do a run's census flags hinge on one
    token at the edge of the window? For each run, up to 50 of its flags per country (all of them
    when fewer), its top window is rescored without its first, middle or last text token."""
    import torch
    from parlaguard.detectors import Detector, get_spec
    from parlaguard.segments import token_windows
    torch.set_num_threads(4)
    sample = pd.read_parquet(OUT / "sample.parquet")
    rows = []
    for m in (FROZEN, NEW):
        det = Detector(get_spec(m), device="cpu")
        sc = scored(m, "census_")
        fl = sample[sample.id.map(sc) >= BLOCK]
        fl = pd.concat([g.sample(min(len(g), EDGE_PER_COUNTRY), random_state=SEED) for _, g in fl.groupby("country")])
        for cc, g in fl.groupby("country"):
            text = load_speeches(cc, columns=["id", "text"]).set_index("id").text.reindex(g.id)
            for (sid, t), stratum in zip(text.items(), g.stratum):
                w = token_windows(det.tok, [clean_text(t)])
                p = det._probs(w.input_ids.tolist(), 16)
                k = int(np.argmax(p))
                ids = w.input_ids[k]
                pf, pm, pl = det._probs(list(one_token_drops(ids)), 16)
                rows.append({"model": m, "country": cc, "stratum": stratum, "id": sid, "p": p[k],
                             "full_window": len(ids) == 512, "first_window": k == 0, "last_window": k == len(w) - 1,
                             "p_drop_first": pf, "p_drop_mid": pm, "p_drop_last": pl})
        print(f"{time.strftime('%H:%M:%S')} {m}: {sum(r['model'] == m for r in rows)} flags", flush=True)
    e = pd.DataFrame(rows)
    e.to_csv(RES / "edges.csv", index=False)
    e["edge"] = (e.p_drop_first < BLOCK) | (e.p_drop_last < BLOCK)
    e["mid"] = e.p_drop_mid < BLOCK
    t = e.groupby(["model", "country"]).agg(flags=("id", "size"), full_window=("full_window", "mean"),
                                            edge_token_decides=("edge", "mean"), middle_token_decides=("mid", "mean"))
    t = pd.concat([t, e.groupby("model").agg(flags=("id", "size"), full_window=("full_window", "mean"),
                                             edge_token_decides=("edge", "mean"),
                                             middle_token_decides=("mid", "mean")).assign(country="all")
                   .set_index("country", append=True)])
    for c in ("full_window", "edge_token_decides", "middle_token_decides"):
        t[c] = (100 * t[c]).round(1)
    L = ["# Run check: do the census flags hinge on one edge token?", "",
         "*Added after the report, not pre-registered. `scripts/run_check.py edges`. For each run, up to "
         f"{EDGE_PER_COUNTRY} of its census flags per country (every flag when fewer; drawn with `config.SEED`): "
         "the top window is rescored without its first, middle or last text token. 'Edge token decides' = the "
         "score falls below 0.9 when the first or the last token is dropped; the middle token is the control. "
         "'Full window' = the top window is a full 512 tokens, so it ends wherever the tokenizer cut the speech. "
         "Shares in %.*", "", t.reset_index().to_markdown(index=False), "",
         f"<sub>{json.dumps(stamp(script='scripts/run_check.py edges'))}</sub>", ""]
    (RES / "edges.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["build", "score", "report", "edges"])
    ap.add_argument("--models", default=f"{NEW},{FROZEN}")
    a = ap.parse_args()
    if a.stage == "build":
        build()
    elif a.stage == "score":
        score(a.models.split(","))
    elif a.stage == "edges":
        edges()
    else:
        report()


if __name__ == "__main__":
    main()
