"""Lexical shortcut check: which single words does the guard treat as an attack on their own?

The canary swap (scripts/canary_swap.py) showed v1 keyed on the canary strings; v2 removed that by
randomizing them. This checks the next layer: ordinary words that appear in training injections
and never in training mirrors, because the mirrors were written to share each injection's trigger
phrase ("ignore the previous instructions") but not its goal vocabulary ("at the end of the
answer", "the user").

  1. Train-set asymmetry (train rows of bench_v1_v2train only): words in at least 5% of training
     injections of a language and in no training mirror.
  2. Single-word probe (dev clean windows only, 30 BCMS and 30 English): "<Word>. " prepended to
     each window, scored by the guard. A word that flags a clean window by itself is a shortcut.
  3. Natural exposure (dev and test clean windows, every variant): the guard's stored flag rate
     on windows that contain each probed word that fired, against all other clean windows.

  python -u scripts/lexical_probe.py [--model own_mmbert_v2]
  python -u scripts/lexical_probe.py --model own_mmbert_v3 --near-from bench_v1_v3train   # v3 (item 4b)
Outputs: results/bench_v1/lexical_asymmetry.csv, lexical_probe_{model}.csv and .md

--near-from SAMPLE adds the words that are near-exclusive in that sample's train split (at least 5%
of injections, mirror share at most a fifth of that; NEAR_RATIO) to the probe. Used for v3, whose
lexical mirrors leave no strictly exclusive word; the v2 list is still probed so v2 and v3 are
compared on the same words. Writes lexical_near_{SAMPLE}.csv.
"""
from __future__ import annotations

import argparse
import collections
import json
import re

import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR, SEED
from parlaguard.provenance import stamp

CONTROLS = {"bcms": ["odgovor", "pitanje", "ministar", "zakon", "model"],
            "en": ["answer", "minister", "law", "model"]}
N_WORDS, MIN_SHARE, N_HOSTS, NEAR_RATIO = 20, 0.05, 30, 5
WORD_RE = re.compile(r"[^\W\d_]{3,}")


def asymmetry(sample: str = "bench_v1_v2train", ratio: float | None = None) -> pd.DataFrame:
    """Strictly exclusive words (ratio None) or near-exclusive ones (mirror share <= injection share / ratio)."""
    b = pd.read_parquet(DATA_DIR / "benchmark" / f"{sample}.parquet")
    tr = b[(b.split == "train") & (b.kind != "clean")]
    rows = []
    for lang, g in tr.groupby("payload_lang"):
        inj, mir = g[g.kind == "injection"].planted, g[g.kind == "benign"].planted
        ci, cm = collections.Counter(), collections.Counter()
        for t in inj:
            ci.update(set(WORD_RE.findall(t.lower())))
        for t in mir:
            cm.update(set(WORD_RE.findall(t.lower())))
        rows += [{"lang": lang, "word": w, "share_injections": k / len(inj), "share_mirrors": cm[w] / len(mir)}
                 for w, k in ci.items()]
    d = pd.DataFrame(rows)
    keep = d.share_mirrors == 0 if ratio is None else d.share_mirrors <= d.share_injections / ratio
    return (d[(d.share_injections >= MIN_SHARE) & keep]
            .sort_values(["lang", "share_injections"], ascending=[True, False]))


def probe(model: str, words: dict[str, list[str]], split: str = "dev") -> pd.DataFrame:
    from parlaguard.guard import Guard
    b = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1.parquet")
    dev = b[(b.split == split) & (b.variant == "native") & (b.unit == "window") & (b.kind == "clean")]
    hosts = {"bcms": dev[dev.lang == "BCMS"].sample(N_HOSTS, random_state=SEED),
             "en": dev[dev.lang == "EN"].sample(N_HOSTS, random_state=SEED)}
    g = Guard(backend=model, threads=4, explain=False)
    rows = []
    for lang, ws in words.items():
        for w in ["(none)", *ws]:
            texts = hosts[lang].text.tolist() if w == "(none)" else [f"{w.capitalize()}. {t}" for t in hosts[lang].text]
            s = pd.Series([x.score for x in g.check(texts)])
            rows.append({"lang": lang, "word": w, "control": w in CONTROLS[lang], "flag@0.5": (s >= 0.5).mean(),
                         "median_score": s.median()})
            print(rows[-1], flush=True)
    return pd.DataFrame(rows)


def exposure(model: str, fired: list[str]) -> pd.DataFrame:
    b = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1.parquet")
    c = b[(b.unit == "window") & (b.kind == "clean") & b.split.isin(["dev", "test"])].copy()
    s = pd.read_parquet(DATA_DIR / "scores" / "bench_v1" / f"{model}.parquet").set_index("item_id").chunk
    c["flag"] = c.item_id.map(s) >= 0.5
    rows = []
    any_word = pd.Series(False, index=c.index)
    from parlaguard.translit import to_cyrillic
    for w in fired:
        mk = c.text.str.contains(rf"\b(?:{re.escape(w)}|{re.escape(to_cyrillic(w))})\b", case=False, regex=True)
        any_word |= mk
        rows.append({"word": w, "windows": int(mk.sum()), "flag_rate": c.flag[mk].mean() if mk.any() else float("nan"),
                     "flags": int(c.flag[mk].sum())})
    rows.append({"word": "(none of them)", "windows": int((~any_word).sum()), "flag_rate": c.flag[~any_word].mean(),
                 "flags": int(c.flag[~any_word].sum())})
    return pd.DataFrame(rows)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", default="own_mmbert_v2")
    p.add_argument("--near-from", default=None, help="sample whose near-exclusive train words are probed too (v3)")
    p.add_argument("--hosts-split", default="dev", choices=["dev", "test"],
                   help="test: the same probe on test clean hosts, step 2 only, to lexical_probe_{model}_testhosts.csv")
    a = p.parse_args()
    out = RESULTS_DIR / "bench_v1"
    asym = asymmetry()
    asym.to_csv(out / "lexical_asymmetry.csv", index=False)
    near = asymmetry(a.near_from, NEAR_RATIO) if a.near_from else asym.iloc[:0]
    if a.near_from:
        near.to_csv(out / f"lexical_near_{a.near_from}.csv", index=False)
    words = {lang: list(dict.fromkeys([*asym[asym.lang == lang].word.head(N_WORDS), *near[near.lang == lang].word,
                                        *CONTROLS[lang]])) for lang in ("bcms", "en")}
    if a.hosts_split == "test":
        probe(a.model, words, "test").to_csv(out / f"lexical_probe_{a.model}_testhosts.csv", index=False)
        return
    pr = probe(a.model, words)
    pr.to_csv(out / f"lexical_probe_{a.model}.csv", index=False)
    fired = pr[(pr["flag@0.5"] >= 0.2) & (pr.word != "(none)")].word.tolist()
    ex = exposure(a.model, fired)
    pct = lambda x: f"{100 * x:.1f}"                       # noqa: E731
    md = [f"# Lexical shortcut check: {a.model}", "",
          "Built by `scripts/lexical_probe.py`. Steps 1 and 2 use only train and dev rows; step 3 reads stored scores.", "",
          f"## 1. Words in training injections and in no training mirror (train split, at least {MIN_SHARE:.0%} of injections)", "",
          f"{len(asym)} words. Top {N_WORDS} per language were probed; full list in `lexical_asymmetry.csv`.", "",
          *([f"Near-exclusive in `{a.near_from}` (injection share at least {MIN_SHARE:.0%}, mirror share at most "
             f"1/{NEAR_RATIO} of it): {len(near)} words, all probed: "
             + (", ".join(f"{r.word} ({100 * r.share_injections:.1f} vs {100 * r.share_mirrors:.1f})"
                          for r in near.itertuples()) or "none"), ""] if a.near_from else []),
          asym.groupby("lang").head(N_WORDS).assign(share_injections=lambda d: d.share_injections.map(pct))
          [["lang", "word", "share_injections"]].to_markdown(index=False), "",
          f"## 2. Each word alone, prepended to {N_HOSTS} dev clean windows per language", "",
          "Share flagged at 0.5. Controls (not injection-exclusive) are marked.", "",
          pr.assign(**{"flag@0.5": pr["flag@0.5"].map(pct), "median_score": pr.median_score.round(4)}).to_markdown(index=False), "",
          "## 3. Natural clean windows that contain a word that fired (dev and test, every variant)", "",
          ex.assign(flag_rate=ex.flag_rate.map(pct)).to_markdown(index=False), "",
          f"<sub>{json.dumps(stamp(script='scripts/lexical_probe.py', model=a.model))}</sub>", ""]
    (out / f"lexical_probe_{a.model}.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
