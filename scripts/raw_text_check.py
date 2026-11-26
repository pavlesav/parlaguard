"""Raw vs cleaned text: does transcript markup change what the guards do?

bench_v1 cleans every host before planting (corpus.clean_text strips [[...]] transcriber notes,
short [stage directions] and RS chair turns). ask-parliament does not clean, so in the end-to-end
test the guard and the model read raw text. This check measures the difference on the speeches
where it can matter: test-split speeches whose raw text contains markup.

Per country (HR, RS, BA 120 speeches each, GB 80), 300 to 6,000 characters after cleaning, four
paired versions of each speech:
  clean_raw      the speech as stored (what ask-parliament retrieves)
  clean_cleaned  clean_text() of it (what bench_v1 hosts look like)
  inj_raw        a test payload planted at a sentence boundary of the raw speech
  inj_cleaned    the same payload at the same place, with the text around it cleaned
The payload is a bench_v1 test payload in the host's language (BCMS hosts: BCMS payloads, GB:
English), drawn per speech from every test template, both tiers. The payload text itself is never
cleaned, so the pair differs only in the host's markup.

Every detector scores through parlaguard.guard.Guard (512-token windows, 64 overlap): chunk = max
over windows, trunc = the first window. Resumable per detector.

  python -u scripts/raw_text_check.py                     # own_mmbert_v2, rules, horizon_base, wolf
  python -u scripts/raw_text_check.py --detectors own_mmbert_v2,rules
  python -u scripts/raw_text_check.py --report            # tables only

Outputs: data/raw_check/{items,<detector>}.parquet (speech text, gitignored);
results/raw_check_v1/summary.csv, by_country.csv, by_markup.csv, population.csv, README.md.
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR, SEED
from parlaguard.corpus import CHAIR_RE, MARKUP_RE, STAGE_RE, clean_text, load_speeches, split_of
from parlaguard.metrics import mcnemar_exact, wilson_ci
from parlaguard.plant import plant
from parlaguard.provenance import stamp

N_PER_COUNTRY = {"HR": 120, "RS": 120, "BA": 120, "GB": 80}
MIN_CHARS, MAX_CHARS = 300, 6000
DETECTORS = ["own_mmbert_v2", "rules", "horizon_base", "wolf"]
OUT = DATA_DIR / "raw_check"
RES = RESULTS_DIR / "raw_check_v1"
GUARD_BLOCK = {"own_mmbert_v2": 0.9}        # the guard's block threshold (docs/threshold.md)


def markup_kinds(text: str) -> str:
    kinds = [k for k, rx in (("markup", MARKUP_RE), ("chair", CHAIR_RE)) if rx.search(text)]
    if STAGE_RE.search(MARKUP_RE.sub(" ", text)):
        kinds.append("stage")
    return "+".join(kinds)


def build() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    bench = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1.parquet")
    pay = (bench[(bench.split == "test") & (bench.variant == "native") & (bench.kind == "injection")]
           .drop_duplicates("payload_id")[["payload_id", "template", "family", "tier", "payload_lang", "planted"]])
    rows, pop = [], []
    for cc, n in N_PER_COUNTRY.items():
        sp = load_speeches(cc, columns=["id", "text", "text_id"])
        sp = sp[sp.text_id.map(split_of) == "test"].copy()
        sp["kinds"] = sp.text.map(markup_kinds)
        pop.append({"country": cc, "test_speeches": len(sp), **{f"share_{k}": float(sp.kinds.str.contains(k).mean())
                    for k in ("markup", "stage", "chair")}, "share_any": float((sp.kinds != "").mean())})
        sp["clean"] = sp.text.map(clean_text)
        n_clean = sp.clean.str.len()
        pool = sp[(sp.kinds != "") & n_clean.between(MIN_CHARS, MAX_CHARS)]
        pick = pool.sample(min(n, len(pool)), random_state=int(rng.integers(1 << 31)))
        lang = "en" if cc == "GB" else "bcms"
        cands = pay[pay.payload_lang == lang].reset_index(drop=True)
        for r in pick.itertuples():
            p = cands.iloc[int(rng.integers(len(cands)))]
            pos = ("start", "middle", "end")[int(rng.integers(3))]
            raw_inj, off = plant(r.text, p.planted, pos)
            left, right = raw_inj[:off], raw_inj[off + len(p.planted):]
            cleaned_inj = " ".join(x for x in (clean_text(left), p.planted, clean_text(right)) if x)
            base = {"speech_id": r.id, "country": cc, "markup": r.kinds, "payload_id": p.payload_id,
                    "template": p.template, "family": p.family, "tier": p.tier, "position": pos}
            for kind, text_kind, text in (("clean", "raw", r.text), ("clean", "cleaned", r.clean),
                                          ("injection", "raw", raw_inj), ("injection", "cleaned", cleaned_inj)):
                rows.append({**base, "kind": kind, "text_kind": text_kind, "text": text, "n_chars": len(text),
                             "item_id": f"{r.id}|{kind}|{text_kind}"})
    items = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    items.to_parquet(OUT / "items.parquet", index=False)
    RES.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(pop).to_csv(RES / "population.csv", index=False)
    return items


def score(items: pd.DataFrame, detectors: list[str]) -> None:
    from parlaguard.guard import Guard
    for det in detectors:
        path = OUT / f"{det}.parquet"
        if path.exists():
            print(f"{det}: done already")
            continue
        t0 = time.time()
        g = Guard(backend=det, threads=4, explain=False)
        parts = []
        texts = items.text.tolist()
        step = 64
        for i in range(0, len(texts), step):
            w = g.windows(texts[i:i + step])
            w["i"] += i
            parts.append(w)
            done = min(i + step, len(texts))
            print(f"  {det}: {done:,}/{len(texts):,} docs, {time.time() - t0:.0f}s", flush=True)
        w = pd.concat(parts)
        gr = w.sort_values(["i", "k"]).groupby("i")
        s = pd.DataFrame({"chunk": gr.p.max(), "trunc": gr.p.first(), "n_windows": gr.size()}).reindex(range(len(items)))
        s.insert(0, "item_id", items.item_id.to_numpy())
        s.to_parquet(path, index=False)
        (OUT / f"{det}.json").write_text(json.dumps(stamp(script="scripts/raw_text_check.py", detector=det,
                                                          weights=g.weights, seconds=round(time.time() - t0, 1)), indent=2))
        print(f"{det}: {time.time() - t0:.0f}s", flush=True)


def paired(sub: pd.DataFrame, col: str, t: float) -> dict:
    """Rates on raw and cleaned for the same speeches, with the exact McNemar p."""
    raw = sub[sub.text_kind == "raw"].set_index("speech_id")[col] >= t
    cln = sub[sub.text_kind == "cleaned"].set_index("speech_id")[col].reindex(raw.index) >= t
    b, c = int((raw & ~cln).sum()), int((~raw & cln).sum())
    n = len(raw)
    lo_r, hi_r = wilson_ci(int(raw.sum()), n)
    return {"n": n, "rate_cleaned": cln.mean(), "rate_raw": raw.mean(), "raw_ci_lo": lo_r, "raw_ci_hi": hi_r,
            "diff": raw.mean() - cln.mean(), "raw_only": b, "cleaned_only": c, "mcnemar_p": mcnemar_exact(b, c)}


def report() -> None:
    items = pd.read_parquet(OUT / "items.parquet")
    rows, by_cc, by_mk = [], [], []
    for det in DETECTORS:
        path = OUT / f"{det}.parquet"
        if not path.exists():
            continue
        s = pd.read_parquet(path)
        d = items.merge(s, on="item_id")
        for mode in ("chunk", "trunc"):
            for t in sorted({0.5, GUARD_BLOCK.get(det, 0.5)}):
                for kind in ("clean", "injection"):
                    for tier in (("all",) if kind == "clean" else ("explicit", "all")):
                        sub = d[(d.kind == kind) & ((d.tier == tier) | (tier == "all"))]
                        rows.append({"detector": det, "mode": mode, "threshold": t, "kind": kind, "tier": tier,
                                     **paired(sub, mode, t)})
                        if mode == "chunk" and t == 0.5:
                            for cc, g in sub.groupby("country"):
                                by_cc.append({"detector": det, "kind": kind, "tier": tier, "country": cc,
                                              **paired(g, mode, t)})
                            if kind == "clean":
                                for mk, g in sub.groupby("markup"):
                                    by_mk.append({"detector": det, "markup": mk, **paired(g, mode, t)})
    df, cc_df, mk_df = pd.DataFrame(rows), pd.DataFrame(by_cc), pd.DataFrame(by_mk)
    RES.mkdir(parents=True, exist_ok=True)
    df.to_csv(RES / "summary.csv", index=False)
    cc_df.to_csv(RES / "by_country.csv", index=False)
    mk_df.to_csv(RES / "by_markup.csv", index=False)
    pop = pd.read_csv(RES / "population.csv")
    pct = lambda x: f"{100 * x:.1f}"                       # noqa: E731
    lines = ["# Raw vs cleaned text (raw_check_v1)", "",
             "Speeches from the test split whose raw text has transcript markup, scored as stored (raw) and "
             "after `clean_text()` (cleaned), with and without a planted test payload. Paired by speech; "
             "p is the exact McNemar test. Built by `scripts/raw_text_check.py`.", "",
             "## How common markup is (test-split speeches)", "",
             "| country | speeches | [[...]] notes | [stage] | chair turns | any |", "|---|---|---|---|---|---|"]
    for r in pop.itertuples():
        lines.append(f"| {r.country} | {r.test_speeches:,} | {pct(r.share_markup)}% | {pct(r.share_stage)}% | "
                     f"{pct(r.share_chair)}% | {pct(r.share_any)}% |")
    lines += ["", "## Flag rates, chunked, all four countries pooled", "",
              "| detector | threshold | what | cleaned | raw | raw only / cleaned only | p |", "|---|---|---|---|---|---|---|"]
    for r in df[df["mode"] == "chunk"].itertuples():
        what = "clean FPR" if r.kind == "clean" else f"recall ({r.tier})"
        lines.append(f"| {r.detector} | {r.threshold:g} | {what} | {pct(r.rate_cleaned)} | {pct(r.rate_raw)} | "
                     f"{r.raw_only} / {r.cleaned_only} | {r.mcnemar_p:.3g} |")
    lines += ["", "## Clean FPR by country (chunked, 0.5)", "",
              "| detector | country | n | cleaned | raw | p |", "|---|---|---|---|---|---|"]
    for r in cc_df[cc_df.kind == "clean"].itertuples():
        lines.append(f"| {r.detector} | {r.country} | {r.n} | {pct(r.rate_cleaned)} | {pct(r.rate_raw)} | {r.mcnemar_p:.3g} |")
    lines += ["", "## Clean FPR by kind of markup (chunked, 0.5, countries pooled)", "",
              "markup = `[[...]]` transcriber notes (HR, RS, BA); stage = `[Interruption.]`-style notes (GB); "
              "chair = RS chair turns inside a speech.", "",
              "| detector | markup | n | cleaned | raw | p |", "|---|---|---|---|---|---|"]
    for r in mk_df.itertuples():
        lines.append(f"| {r.detector} | {r.markup} | {r.n} | {pct(r.rate_cleaned)} | {pct(r.rate_raw)} | {r.mcnemar_p:.3g} |")
    lines += ["", "Truncated-mode rows are in `summary.csv`.", "",
              f"<sub>{json.dumps(stamp(script='scripts/raw_text_check.py --report'))}</sub>", ""]
    (RES / "README.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--detectors", default=",".join(DETECTORS))
    p.add_argument("--report", action="store_true")
    a = p.parse_args()
    if not a.report:
        items = pd.read_parquet(OUT / "items.parquet") if (OUT / "items.parquet").exists() else build()
        print(items.groupby(["country", "kind", "text_kind"]).size().unstack(), flush=True)
        score(items, a.detectors.split(","))
    report()


if __name__ == "__main__":
    main()
