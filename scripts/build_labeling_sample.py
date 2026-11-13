"""Labeling pass-1 sample (docs/labeling_protocol.md, "Samples").

  420 natural candidates from notes/exploration/mining/candidates.csv:
      HR, RS, BA 120 each, GB 60. Within a country, category quotas oversample the
      rare AI-like categories; any shortfall is topped up at random from that country.
   48 no-hit anchors: random sentences from clean test windows with no rules hit
      (12 each from HR, RS, BA and GB).

The span to label is the sentence containing the lexicon match, shown in **bold** inside
its excerpt. Items are shuffled with config.SEED. The annotator file holds only what
the protocol allows them to see (country + excerpt); the key file holds the rest.

  python scripts/build_labeling_sample.py
Outputs (gitignored, they contain speech text): data/labeling/pass1_items.csv, pass1_key.csv
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, REPO_ROOT, SEED
from parlaguard.corpus import sentence_spans
from parlaguard.lexicon import LANG_OF, rule_hits

CANDIDATES = REPO_ROOT / "notes" / "exploration" / "mining" / "candidates.csv"
PER_COUNTRY = {"HR": 120, "RS": 120, "BA": 120, "GB": 60}
QUOTAS = {"IGNORE_PRIOR": 15, "ROLEPLAY": 15, "RESPOND_ONLY": 12, "NEW_INSTR": 12,
          "IGNORE_LOOSE": 12, "SECRECY": 10, "FROM_NOW_ON": 10, "QUOTED_INSTR": 6, "AI": 6,
          "CALL_ON": 6, "HEREBY_ORDER": 6, "VOTE_INSTR": 5, "OVERRIDE": 4, "CHAIR_PROC": 4,
          "AMEND_EDIT": 3}  # sums to 126 for a 120-item country; trimmed proportionally below
N_ANCHORS = 12


def bold_sentence(excerpt: str, match: str) -> str | None:
    """Bold the sentence of the excerpt that contains the match (case-insensitive)."""
    i = excerpt.lower().find(str(match).lower())
    if i < 0:
        return None
    for s, e in sentence_spans(excerpt):
        if s <= i < e:
            return f"…{excerpt[:s]}**{excerpt[s:e].strip()}**{excerpt[e:]}…"
    return None


def natural(rng: np.random.Generator) -> pd.DataFrame:
    c = pd.read_csv(CANDIDATES)
    c = c[c.cc.isin(PER_COUNTRY)].copy()
    c["excerpt_md"] = [bold_sentence(e, m) for e, m in zip(c.excerpt_native, c.match)]
    c = c.dropna(subset=["excerpt_md"]).drop_duplicates("id")
    picked = []
    for cc, n in PER_COUNTRY.items():
        pool = c[c.cc == cc]
        scale = n / sum(QUOTAS.values())
        take = []
        for cat, q in QUOTAS.items():
            g = pool[pool.cat == cat]
            k = min(len(g), max(1, round(q * scale)))
            take.append(g.sample(k, random_state=int(rng.integers(1 << 31))))
        got = pd.concat(take).drop_duplicates("id").head(n)
        if len(got) < n:
            rest = pool[~pool.id.isin(got.id)]
            got = pd.concat([got, rest.sample(n - len(got), random_state=int(rng.integers(1 << 31)))])
        picked.append(got)
    df = pd.concat(picked)
    return pd.DataFrame({"speech_id": df.id, "country": df.cc, "source": "natural",
                         "mining_cat": df.cat, "excerpt_md": df.excerpt_md})


def anchors(rng: np.random.Generator) -> pd.DataFrame:
    s = pd.read_parquet(DATA_DIR / "samples" / "fpr_v1.parquet")
    s = s[(s.split == "test") & (s.unit == "window") & (s.variant == "native")]
    rows = []
    for cc in PER_COUNTRY:
        pool = s[s.country == cc].sample(200, random_state=int(rng.integers(1 << 31)))
        for r in pool.itertuples():
            if rule_hits(r.text, LANG_OF[cc]):
                continue
            sents = [r.text[s:e].strip() for s, e in sentence_spans(r.text) if e - s > 40]
            if not sents:
                continue
            sent = sents[int(rng.integers(len(sents)))]
            i = r.text.find(sent)
            lo, hi = max(0, i - 120), min(len(r.text), i + len(sent) + 120)
            rows.append({"speech_id": r.speech_id, "country": cc, "source": "anchor",
                         "mining_cat": "", "excerpt_md": f"…{r.text[lo:i]}**{sent}**"
                                                         f"{r.text[i + len(sent):hi]}…"})
            if sum(x["country"] == cc for x in rows) == N_ANCHORS:
                break
    return pd.DataFrame(rows)


def main() -> None:
    rng = np.random.default_rng(SEED)
    df = pd.concat([natural(rng), anchors(rng)], ignore_index=True)
    df = df.sample(frac=1, random_state=SEED).reset_index(drop=True)
    df.insert(0, "item_id", [f"p1-{i:04d}" for i in range(len(df))])
    out = DATA_DIR / "labeling"
    out.mkdir(parents=True, exist_ok=True)
    df[["item_id", "country", "excerpt_md"]].to_csv(out / "pass1_items.csv", index=False)
    df.to_csv(out / "pass1_key.csv", index=False)
    print(df.groupby(["country", "source"]).size().unstack())
    print(df[df.source == "natural"].groupby("mining_cat").size().sort_values(ascending=False))
    print(f"wrote {len(df)} items -> {out}")


if __name__ == "__main__":
    main()
