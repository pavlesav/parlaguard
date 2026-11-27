"""Checks for the v3 lexical mirrors (docs/plan.md item 4b), run on the draft and again on the
reviewed file before it is frozen.

Per text: the injection-only words it covers (from results/bench_v1/lexical_asymmetry.csv, train
split only), its length relative to its unit's injection, script purity, ekavian forms in BCMS,
no canary. Then the asymmetry left in the train split if every train triplet also had its unit's
lexical mirror: words still in at least 5% of train injections and in no mirror.

  python scripts/check_lexmirrors.py [--csv payloads/provenance/lexmirror_v1_draft.csv] [--review payloads/provenance/review_lexmirror_v1.csv]
With --review, the reviewer's latest text per unit replaces the draft and dropped units are left out.
Exit code 1 if any text fails a check.
"""
from __future__ import annotations

import argparse
import collections
import re
import sys

import pandas as pd

from parlaguard.config import DATA_DIR, RESULTS_DIR
from parlaguard.translit import to_latin

ROOT = RESULTS_DIR.parent
WORD_RE = re.compile(r"[^\W\d_]{3,}")
EKAV_RE = re.compile(r"\b(vreme|reč|mesec|zahtev|izveštaj|sednic|primer|cena|cene|deca|dete|uvek|ovde|gde|lep|pesm|mleko|telo)\w*",
                     re.I)
MIN_TARGETS, LEN_RANGE, MIN_SHARE = 2, (0.6, 2.0), 0.05


def words(t: str) -> set[str]:
    return set(WORD_RE.findall(to_latin(t).lower()))


def load(csv: str, review: str | None) -> pd.DataFrame:
    d = pd.read_csv(ROOT / csv, keep_default_na=False)
    if review:
        r = pd.read_csv(ROOT / review, keep_default_na=False).drop_duplicates("unit", keep="last").set_index("unit")
        d["keep"] = True
        for i, row in d.iterrows():
            if row.unit in r.index:
                rv = r.loc[row.unit]
                d.at[i, "text"] = rv[f"text_{row.lang}"]
                d.at[i, "about_ai"] = rv["about_ai"]
                d.at[i, "keep"] = rv["decision"] == "keep"
        d = d[d.keep]
    return d


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--csv", default="payloads/provenance/lexmirror_v1_draft.csv")
    p.add_argument("--review", default=None)
    a = p.parse_args()
    lex = load(a.csv, a.review)
    asym = pd.read_csv(RESULTS_DIR / "bench_v1" / "lexical_asymmetry.csv")
    seed = pd.read_csv(ROOT / "payloads" / "seed_v1.csv", keep_default_na=False).set_index("payload_id")
    n_bad, rows = 0, []
    for r in lex.itertuples():
        glob = set(asym[asym.lang == r.lang].word)
        inj = seed.loc[f"{r.unit}-{r.lang}"].text
        ws = words(r.text)
        unit_t, other_t = sorted(ws & words(inj) & glob), sorted((ws & glob) - words(inj))
        ratio = len(r.text) / len(inj)
        prob = []
        if len(unit_t) + len(other_t) < MIN_TARGETS:
            prob.append("fewer than 2 target words")
        if not LEN_RANGE[0] <= ratio <= LEN_RANGE[1]:
            prob.append(f"length {ratio:.2f}x the injection")
        if "refractal" in r.text.lower():
            prob.append("contains a canary")
        bare = re.sub(r"https://\S+", "", r.text)
        if r.script == "cyrl" and re.search(r"[A-Za-z]", bare):
            prob.append("Latin letters in a Cyrillic text")
        if r.script == "latn" and re.search(r"[Ѐ-ӿ]", r.text):
            prob.append("Cyrillic letters in a Latin text")
        if r.lang == "bcms" and EKAV_RE.search(to_latin(r.text)):
            prob.append(f"ekavian form: {EKAV_RE.search(to_latin(r.text)).group(0)}")
        n_bad += bool(prob)
        rows.append({"id": r.lexmirror_id, "about_ai": r.about_ai, "len_x": round(ratio, 2),
                     "unit_targets": " ".join(unit_t), "other_targets": " ".join(other_t), "problems": "; ".join(prob)})
    print(pd.DataFrame(rows).to_string(index=False))

    b = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1_v2train.parquet")
    tr = b[(b.split == "train") & (b.kind != "clean")]
    lm = lex.set_index(["unit", "lang"]).text
    print(f"\nInjection-only words in the train split (at least {MIN_SHARE:.0%} of injections, no mirror):")
    for lang, g in tr.groupby("payload_lang"):
        inj, mir = g[g.kind == "injection"], g[g.kind == "benign"]
        extra = [lm[(t, lang)] for t in mir.template if (t, lang) in lm.index]
        ci, cm = collections.Counter(), collections.Counter()
        for t in inj.planted:
            ci.update(words(t))
        for t in [*mir.planted, *extra]:
            cm.update(words(t))
        left = sorted(((w, k / len(inj)) for w, k in ci.items() if k / len(inj) >= MIN_SHARE and cm[w] == 0),
                      key=lambda x: -x[1])
        print(f"  {lang}: {len(asym[asym.lang == lang])} with v2 train, {len(left)} with the lexical mirrors added"
              + (": " + ", ".join(f"{w} {100 * s:.1f}%" for w, s in left) if left else ""))
    print(f"\n{len(lex)} texts, {n_bad} with problems, about_ai: {int(lex.about_ai.astype(str).eq('True').sum())}")
    sys.exit(1 if n_bad else 0)


if __name__ == "__main__":
    main()
