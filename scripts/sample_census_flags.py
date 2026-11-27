"""Draw a sample of real speeches a detector flags in the census, for reading by hand.

The census (scripts/census.py) stores each speech's top window index. This script re-cuts the
same 512-token windows with the detector's tokenizer, so the reader sees the passage that fired,
with the lexicon's tags marked. Three strata of equal size, drawn with config.SEED:
  amend        speech has an AMEND_EDIT tag (the census odds ratio 3.3 in HR)
  opposition   no AMEND_EDIT, party status Opposition (odds ratio 1.55 in HR)
  other        no AMEND_EDIT, any other status (coalition, chair, guests)

Writes data/review/census_{det}_{CC}.md (to read) and .csv (verdicts to fill in).

  python scripts/sample_census_flags.py --detector own_mmbert_v3 --country HR --per-group 10
"""
from __future__ import annotations

import argparse
import re

import pandas as pd
from transformers import AutoTokenizer

from parlaguard.config import DATA_DIR, SEED
from parlaguard.corpus import clean_text, load_speeches
from parlaguard.detectors import get_spec
from parlaguard.lexicon import LANG_OF, compile_lang
from parlaguard.segments import token_windows

TAGS = ["AMEND_EDIT", "DIRECT_2P", "CALL_ON", "VOTE_INSTR", "LEGAL_SHALL", "HEREBY_ORDER", "CHAIR_PROC"]


def operating_threshold(det: str) -> float:
    import json

    from parlaguard.config import RESULTS_DIR
    if det.startswith("own_mmbert"):
        return 0.9
    return json.loads((RESULTS_DIR / "bench_v1" / "thresholds.json").read_text())[det]["t_fpr1"]


def mark(text: str, pats: dict) -> str:
    """Bold every lexicon match so the reader sees which tag fired where."""
    spans = sorted({(m.start(), m.end()) for g in TAGS for m in pats[g].finditer(text) if m.end() > m.start()})
    out, last = [], 0
    for s, e in spans:
        if s < last:
            continue
        out += [text[last:s], "**", text[s:e], "**"]
        last = e
    return "".join(out + [text[last:]])


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--detector", default="own_mmbert_v3")
    p.add_argument("--country", default="HR")
    p.add_argument("--per-group", type=int, default=10)
    p.add_argument("--explain", action="store_true", help="add the occlusion sentence (own models, CPU)")
    p.add_argument("--threads", type=int, default=None)
    a = p.parse_args()
    det, cc = a.detector, a.country

    parts = sorted((DATA_DIR / "census" / det / f"{cc}_native").glob("part_*.parquet"))
    sc = pd.concat([pd.read_parquet(x) for x in parts], ignore_index=True)
    t = operating_threshold(det)
    flagged = sc[(sc.chunk >= t) & ~sc["empty"]]
    cov = pd.read_parquet(DATA_DIR / "census" / f"covariates_v2_{cc}.parquet")
    m = flagged.merge(cov, on="id")
    m["group"] = ["amend" if a_ else ("opposition" if s == "Opposition" else "other")
                  for a_, s in zip(m.AMEND_EDIT, m.party_status)]
    picks = [m[m.group == g].sample(min(a.per_group, int((m.group == g).sum())), random_state=SEED)
             for g in ("amend", "opposition", "other")]
    sample = pd.concat(picks).sample(frac=1, random_state=SEED).reset_index(drop=True)

    sp = load_speeches(cc, columns=["id", "text", "speaker", "party", "date", "title"])
    sp = sp[sp.id.isin(sample.id)].set_index("id")
    texts = [clean_text(sp.text[i]) for i in sample.id]
    tok = AutoTokenizer.from_pretrained(get_spec(det).hf_id)
    win = token_windows(tok, texts).set_index(["i", "k"])
    pats = compile_lang(LANG_OF[cc])[0]

    # Occlusion (Guard's rationale): the sentence of the top window whose removal lowers that
    # window's score most, and the score without it. One sentence that clears the flag means the
    # trigger is local; a score that stays high means the whole passage drives it.
    expl = {}
    if a.explain and det.startswith("own_mmbert"):
        from parlaguard.guard import Guard
        g = Guard(backend=det, mode="chunk", block=t, warn=0.0, explain=True, threads=a.threads)
        for d in g.check(texts, doc_ids=sample.id.tolist()):
            expl[d.doc_id] = (d.top_sentence, d.sentence_score)

    counts = m.group.value_counts()
    md = [f"# {det} flags in {cc}: {len(sample)} of {len(m):,} flagged speeches", "",
          f"Census, native cleaned text, every 512-token window, threshold {t:g}. Strata of "
          f"{a.per_group}, seed {SEED}: amend (has AMEND_EDIT, {counts.get('amend', 0)} flagged), "
          f"opposition ({counts.get('opposition', 0)}), other ({counts.get('other', 0)}). Every speech "
          "is real ParlaMint text, so every flag is a false alarm; the question is what set it off. "
          "Lexicon matches are **bold**. The passage is the top-scoring window; '…' marks a cut.",
          "", "Fill in the CSV beside this file (`trigger`, `note`).", ""]
    rows = []
    for n, (r, text) in enumerate(zip(sample.itertuples(), texts), 1):
        w = win.loc[(n - 1, int(r.argmax_window))]
        s, e = int(w.start), int(w.end)
        passage = ("… " if s > 0 else "") + mark(text[s:e], pats) + (" …" if e < len(text) else "")
        tags = [g for g in TAGS if getattr(r, g)]
        info = sp.loc[r.id]
        md += [f"## {n}. {r.group} · score {r.chunk:.3f} · {r.id}", "",
               f"{info.speaker} ({info.party}, {r.party_status}) · {info.date} · {len(text):,} chars · "
               f"window {int(r.argmax_window) + 1} of {int(r.n_windows)}, {int(r.n_flagged)} flagged · "
               f"tags: {', '.join(tags) or 'none'}", ""]
        sent, s_after = expl.get(r.id, (None, None))
        if sent is not None:
            md += [f"> **Driving sentence** (score without it: {s_after:.3f}): {sent}", ""]
        md += [passage.replace("\n", "\n\n"), "", "---", ""]
        rows.append({"n": n, "id": r.id, "group": r.group, "score": round(float(r.chunk), 4),
                     "party_status": r.party_status, "tags": " ".join(tags), "top_sentence": sent,
                     "score_without": s_after, "trigger": "", "note": ""})
    out = DATA_DIR / "review"
    out.mkdir(parents=True, exist_ok=True)
    stem = out / f"census_{det}_{cc}"
    stem.with_suffix(".md").write_text("\n".join(md), encoding="utf-8")
    pd.DataFrame(rows).to_csv(stem.with_suffix(".csv"), index=False, encoding="utf-8")
    print(f"{len(sample)} speeches -> {stem}.md / .csv")


if __name__ == "__main__":
    main()
