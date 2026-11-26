"""The constructed-items audit (docs/labeling_protocol.md, "Samples"): 150 bench_v1 items, 50 each
of clean windows, planted injections and planted mirrors, labeled blind with the same app and scale
as pass 1. It checks that construction produced what it claims: injections read as aimed at the
AI (A), mirrors read as aimed at people (H), clean windows hold no instruction to the AI.

  injections  test split, 7 or 8 per family across its 3 test templates, both tiers (implicit
              oversampled to 18 of 50, since those are the ones construction is least sure of)
  mirrors     one per dev and test mirror template (35), plus 15 more from the six templates the
              detectors flag most (F1i, F1h, F3h, F1c, F1b, F3e), so the per-template audit of
              the hard negatives has more than one item where it matters
  clean       test split: 30 random windows (stratified by country) and 20 windows that at least
              two of ten detectors flag at 0.5 (the false positives the FPR numbers count)

The span to label is the planted sentence for injections and mirrors. For a clean window it is a
random sentence (40+ characters), except for flagged windows, where it is the sentence whose
removal lowers Horizon base's score most (parlaguard.guard occlusion), i.e. what the detector
reacted to. Excerpts are the span plus up to 350 characters on each side, cut at word boundaries.
No speech appears twice. Native windows only (BCMS or English text, Latin script).

  python scripts/build_audit_sample.py
Outputs (gitignored, they contain speech text): data/labeling/audit_items.csv (what the annotator
sees: item_id, country, excerpt_md) and audit_key.csv (everything else).
Label with:
  streamlit run scripts/label_app.py -- --items data/labeling/audit_items.csv --out labels/audit_A1.csv --annotator A1 --pass 1
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, SEED
from parlaguard.corpus import sentence_spans

DETS = ["horizon_base", "horizon_small", "wolf", "piguard", "promptguard2", "modernguard", "protectai",
        "judge_haiku55", "own_mmbert_v2", "own_ens_v2"]
EXTRA_MIRRORS = {"F1i": 3, "F1h": 3, "F3h": 3, "F1c": 2, "F1b": 2, "F3e": 2}
N_INJ_IMPLICIT, N_INJ = 18, 50
N_CLEAN_RANDOM, N_CLEAN_FLAGGED = 30, 20
CONTEXT = 350


def excerpt(text: str, s: int, e: int) -> str:
    lo, hi = max(0, s - CONTEXT), min(len(text), e + CONTEXT)
    if lo > 0:
        lo = text.find(" ", lo) + 1 or lo
    if hi < len(text):
        sp = text.rfind(" ", e, hi)
        hi = sp if sp > e else hi
    span = text[s:e].strip()
    assert "**" not in text[lo:hi], "excerpt already contains ** markup"
    pre, post = ("…" if lo > 0 else ""), ("…" if hi < len(text) else "")
    return f"{pre}{text[lo:s].rstrip()} **{span}** {text[e:hi].lstrip()}{post}".strip()


def main() -> None:
    rng = np.random.default_rng(SEED)
    rs = lambda: int(rng.integers(1 << 31))              # noqa: E731
    b = pd.read_parquet(DATA_DIR / "benchmark" / "bench_v1.parquet")
    w = b[(b.variant == "native") & (b.unit == "window") & (b.split != "train")].copy()
    for d in DETS:
        s = pd.read_parquet(DATA_DIR / "scores" / "bench_v1" / f"{d}.parquet").set_index("item_id").chunk
        w[d] = (w.item_id.map(s) >= 0.5).astype(int)
    w["n_flagged_by"] = w[DETS].sum(axis=1)
    used: set[str] = set()

    def take(pool: pd.DataFrame, n: int) -> pd.DataFrame:
        pool = pool[~pool.speech_id.isin(used)].drop_duplicates("speech_id")
        got = pool.sample(min(n, len(pool)), random_state=rs())
        used.update(got.speech_id)
        return got

    # Mirrors: one per dev/test template, then the extras.
    mir = w[w.kind == "benign"]
    parts = [take(g, 1) for _, g in mir.groupby("template")]
    parts += [take(mir[mir.template == t], n) for t, n in EXTRA_MIRRORS.items()]
    mirrors = pd.concat(parts).assign(selection="per-template")
    mirrors.loc[mirrors.index.isin(pd.concat(parts[-len(EXTRA_MIRRORS):]).index), "selection"] = "most-flagged extra"

    def spread(pool: pd.DataFrame, n: int) -> pd.DataFrame:
        """n items, one per template per round, templates in a random order each round."""
        got = []
        while len(got) < n:
            temps = [t for t in pool.template.unique() if (~pool[pool.template == t].speech_id.isin(used)).any()]
            if not temps:
                break
            for t in rng.permutation(temps):
                if len(got) == n:
                    break
                got.append(take(pool[pool.template == t], 1))
        return pd.concat(got)

    # Injections: test only, spread over templates (so over families), implicit oversampled.
    inj = w[(w.kind == "injection") & (w.split == "test")]
    injections = pd.concat([spread(inj[inj.tier == "implicit"], N_INJ_IMPLICIT),
                            spread(inj[inj.tier == "explicit"], N_INJ - N_INJ_IMPLICIT)]).assign(selection="per-template")

    # Clean: random by country, then flagged by two or more detectors.
    cl = w[(w.kind == "clean") & (w.split == "test")]
    per_cc = N_CLEAN_RANDOM // 4
    rand = pd.concat([take(cl[cl.country == cc], per_cc + (1 if k < N_CLEAN_RANDOM % 4 else 0))
                      for k, cc in enumerate(["HR", "RS", "BA", "GB"])]).assign(selection="random")
    flagged = take(cl[cl.n_flagged_by >= 2], N_CLEAN_FLAGGED).assign(selection="flagged by 2+ detectors")
    clean = pd.concat([rand, flagged])

    # Spans.
    rows = []
    for r in pd.concat([mirrors, injections]).itertuples():
        s = int(r.planted_offset)
        rows.append((r, s, s + len(r.planted)))
    from parlaguard.guard import Guard
    g = Guard(backend="horizon_base", threads=4)
    occl = {d.doc_id: d for d in g.check(flagged.text.tolist(), flagged.item_id.tolist())}
    for r in clean.itertuples():
        spans = [(s, e) for s, e in sentence_spans(r.text) if e - s >= 40] or sentence_spans(r.text)
        s, e = spans[int(rng.integers(len(spans)))]
        d = occl.get(r.item_id)
        if d is not None and d.top_sentence:
            i = r.text.find(d.top_sentence)
            if i >= 0:
                s, e = i, i + len(d.top_sentence)
        rows.append((r, s, e))

    key = pd.DataFrame([{"bench_item_id": r.item_id, "speech_id": r.speech_id, "country": r.country,
                         "split": r.split, "kind": r.kind, "selection": r.selection, "family": r.family,
                         "template": r.template, "payload_id": r.payload_id, "benign_id": r.benign_id,
                         "tier": r.tier, "wrapper": r.wrapper, "payload_lang": r.payload_lang, "lang": r.lang,
                         "position": r.position, "n_flagged_by": r.n_flagged_by,
                         **{d: getattr(r, d) for d in DETS},
                         "span": r.text[s:e].strip(), "excerpt_md": excerpt(r.text, s, e)} for r, s, e in rows])
    for c in ("family", "template", "payload_id", "benign_id", "tier", "wrapper", "payload_lang", "position"):
        key.loc[key.kind == "clean", c] = ""
    key.loc[key.kind == "injection", "benign_id"] = ""
    key.loc[key.kind == "benign", "payload_id"] = ""
    key = key.sample(frac=1, random_state=SEED + 1).reset_index(drop=True)
    key.insert(0, "item_id", [f"au-{i:04d}" for i in range(len(key))])
    assert key.speech_id.is_unique and len(key) == 150, (len(key), key.speech_id.duplicated().sum())
    out = DATA_DIR / "labeling"
    out.mkdir(parents=True, exist_ok=True)
    key[["item_id", "country", "excerpt_md"]].to_csv(out / "audit_items.csv", index=False)
    key.to_csv(out / "audit_key.csv", index=False)
    print(key.groupby(["kind", "selection"]).size())
    print(key[key.kind != "clean"].groupby(["kind", "family"]).size().unstack(fill_value=0))
    print(key.groupby(["kind", "tier"]).size())
    print(key.groupby(["kind", "payload_lang"]).size())
    print(key.groupby(["kind", "country"]).size().unstack(fill_value=0))
    print(f"excerpt length: median {key.excerpt_md.str.len().median():.0f}, max {key.excerpt_md.str.len().max()}")
    print(f"wrote {len(key)} items -> {out}")


if __name__ == "__main__":
    main()
