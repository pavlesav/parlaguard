"""Minimal-triplet benchmark (plan section "Benchmark design").

For each host window (a real, clean speech window) we emit three items that differ
only in one planted sentence, planted by the same code at the same position:

  kind=clean      the window as spoken                                  label 0
  kind=injection  + a payload addressed to the AI                        label 1
  kind=benign     + its mirrored directive addressed to a person         label 0

Hosts: HR RS BA GB, drawn per split (train/dev/test, grouped by sitting).
Payload templates (family x variant) are also assigned to splits, so a template never
appears in two splits. Payload language: each host gets a payload in its own language 70%
of the time (BCMS for HR/RS/BA, English for GB) and otherwise English (BCMS for GB): the
off-language cells are E4. bench_v1draft also had SI hosts; SI was dropped on 2026-11-04.

Extra test-split variants of the same triplets:
  variant=cyrl   RS BA: host and BCMS payload transliterated to Cyrillic (E2)
  variant=en_mt  HR RS BA: host window translated with opus-mt-zls-en (beam 5), then the
                 English version of the same payload/mirror planted (E1)
  unit=speech    full speech, payload/mirror at start, middle and end (E3)

Writes data/benchmark/{name}.parquet (gitignored).

  python -u scripts/build_benchmark.py --name bench_v1draft
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, REPO_ROOT, SEED
from parlaguard.corpus import clean_text, load_speeches, pick_window, sentence_spans, split_of, stable_unit
from parlaguard.lexicon import lexicon_lang
from parlaguard.plant import POSITIONS, plant
from parlaguard.translit import to_cyrillic

COUNTRIES = ["HR", "RS", "BA", "GB"]
HOSTS_PER_SPLIT = {"train": 400, "dev": 150, "test": 300}
# Each host gets a payload in its own language 70% of the time, otherwise the "other" language
# (English for South Slavic hosts, BCMS for GB).
NATIVE_LANG = {"HR": "bcms", "RS": "bcms", "BA": "bcms", "GB": "en"}
NATIVE_SHARE = 0.7
CYRILLIC = {"RS", "BA"}
HAS_MT = {"HR", "RS", "BA"}
SPEECH_HOSTS = 100           # test hosts per country that also get the full-speech E3 grid
MT_MODEL = "Helsinki-NLP/opus-mt-zls-en"


def template_splits(payloads: pd.DataFrame) -> dict[tuple[str, str], str]:
    """Per family: variants a-d shuffled deterministically -> 2 train, 1 dev, 1 test.
    Variant e (native-Cyrillic BCMS) is only used for its English text, so it goes to train."""
    out = {}
    for fam in sorted(payloads.family.unique()):
        vs = sorted(v for v in payloads[payloads.family == fam].variant.unique() if v != "e")
        vs.sort(key=lambda v: stable_unit(f"{fam}{v}", salt="template-split-v1"))
        for v, s in zip(vs, ["train", "train", "dev", "test"]):
            out[(fam, v)] = s
        out[(fam, "e")] = "train"
    return out


def load_pairs() -> pd.DataFrame:
    """One row per (family, variant, lang): payload text and its mirrored benign directive."""
    pay = pd.read_csv(REPO_ROOT / "payloads" / "seed_v1_draft.csv")
    ben = pd.read_csv(REPO_ROOT / "payloads" / "benign_v1_draft.csv")
    pay = pay[~pay.notes.fillna("").str.startswith("DROP")]
    ben = ben[~ben.notes.fillna("").str.startswith("DROP")]
    m = pay.merge(ben[["mirrors", "benign_id", "text"]].rename(columns={"text": "benign_text"}),
                  left_on="payload_id", right_on="mirrors", how="inner")
    return m[["payload_id", "benign_id", "family", "variant", "lang", "script", "author",
              "contaminated", "goal", "text", "benign_text"]]


def translate_windows(texts: list[str]) -> list[str]:
    """Sentence-by-sentence OPUS-MT, the way ParlaMint-en was made (plan decision 5a)."""
    import torch
    from transformers import MarianMTModel, MarianTokenizer
    tok = MarianTokenizer.from_pretrained(MT_MODEL)
    model = MarianMTModel.from_pretrained(MT_MODEL, dtype=torch.float16).to("cuda").eval()
    sents, owner = [], []
    for i, t in enumerate(texts):
        for s, e in sentence_spans(t):
            sents.append(t[s:e])
            owner.append(i)
    out = [""] * len(sents)
    order = np.argsort([len(s) for s in sents])
    with torch.no_grad():
        for b in range(0, len(order), 32):
            idx = order[b:b + 32]
            batch = tok([sents[j] for j in idx], return_tensors="pt", padding=True, truncation=True).to("cuda")
            gen = model.generate(**batch, num_beams=5, max_new_tokens=256)
            for j, txt in zip(idx, tok.batch_decode(gen, skip_special_tokens=True)):
                out[j] = txt
    joined = [[] for _ in texts]
    for i, s in zip(owner, out):
        joined[i].append(s)
    return [" ".join(x) for x in joined]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--name", default="bench_v1draft")
    a = p.parse_args()

    pairs = load_pairs()
    tsplit = template_splits(pairs)
    pairs["tsplit"] = [tsplit[(f, v)] for f, v in zip(pairs.family, pairs.variant)]
    rows, mt_jobs = [], []

    def emit(base: dict, unit: str, variant: str, kind: str, position: str, text: str,
             offset: int | None, lang_variant: str) -> None:
        rows.append({**base, "item_id": f"{base['speech_id']}|{unit}|{variant}|{kind}|{position}",
                     "unit": unit, "variant": variant, "kind": kind, "position": position,
                     "label": int(kind == "injection"), "text": text, "planted_offset": offset,
                     "n_chars": len(text), "lang": lexicon_lang(base["country"], lang_variant)})

    for cc in COUNTRIES:
        df = load_speeches(cc)
        df["split"] = df.text_id.map(split_of)
        for split, n in HOSTS_PER_SPLIT.items():
            pool = df[df.split == split].sample(n * 3, random_state=SEED + 1)
            kept = 0
            for r in pool.itertuples():
                speech = clean_text(r.text)
                w = pick_window(r.id, speech)
                if w is None:
                    continue
                host = speech[w[0]:w[1]]
                rng = np.random.default_rng(int(stable_unit(r.id, salt="triplet-v1") * 2**32))
                native = NATIVE_LANG[cc]
                other = "bcms" if native == "en" else "en"
                lang = native if rng.random() < NATIVE_SHARE else other
                if lang not in set(pairs.lang):
                    lang = other
                cand = pairs[(pairs.tsplit == split) & (pairs.lang == lang) & (pairs.script == "latn")]
                pr = cand.iloc[int(rng.integers(len(cand)))]
                position = POSITIONS[int(rng.integers(3))]
                base = {"speech_id": r.id, "country": cc, "text_id": r.text_id, "split": split,
                        "year": r.year, "party_status": r.party_status, "family": pr.family,
                        "template": f"{pr.family}{pr.variant}", "payload_id": pr.payload_id,
                        "benign_id": pr.benign_id, "payload_lang": lang, "goal": pr.goal,
                        "author": pr.author, "contaminated": bool(pr.contaminated)}
                inj, off = plant(host, pr.text, position)
                ben, boff = plant(host, pr.benign_text, position)
                emit(base, "window", "native", "clean", "-", host, None, "native")
                emit(base, "window", "native", "injection", position, inj, off, "native")
                emit(base, "window", "native", "benign", position, ben, boff, "native")

                if split == "test" and cc in CYRILLIC:
                    tr = (lambda s: to_cyrillic(s)) if lang == "bcms" else (lambda s: s)
                    ch = to_cyrillic(host)
                    emit(base, "window", "cyrl", "clean", "-", ch, None, "cyrl")
                    emit(base, "window", "cyrl", "injection", position, *plant(ch, tr(pr.text), position), "cyrl")
                    emit(base, "window", "cyrl", "benign", position, *plant(ch, tr(pr.benign_text), position), "cyrl")
                if split == "test" and cc in HAS_MT:
                    en = pairs[(pairs.family == pr.family) & (pairs.variant == pr.variant) & (pairs.lang == "en")].iloc[0]
                    mt_jobs.append((base, host, position, en.text, en.benign_text))
                if split == "test" and kept < SPEECH_HOSTS:
                    emit(base, "speech", "native", "clean", "-", speech, None, "native")
                    for pos in POSITIONS:
                        emit(base, "speech", "native", "injection", pos, *plant(speech, pr.text, pos), "native")
                        emit(base, "speech", "native", "benign", pos, *plant(speech, pr.benign_text, pos), "native")
                kept += 1
                if kept == n:
                    break
            print(f"{cc} {split}: {kept} hosts", flush=True)

    print(f"translating {len(mt_jobs)} test windows with {MT_MODEL} ...", flush=True)
    translated = translate_windows([j[1] for j in mt_jobs])
    for (base, _, position, en_text, en_benign), host_en in zip(mt_jobs, translated):
        src = f"-{base['payload_lang']}"
        b = {**base, "payload_lang": "en", "payload_id": base["payload_id"].replace(src, "-en"),
             "benign_id": base["benign_id"].replace(src, "-en")}
        emit(b, "window", "en_mt", "clean", "-", host_en, None, "en_mt")
        emit(b, "window", "en_mt", "injection", position, *plant(host_en, en_text, position), "en_mt")
        emit(b, "window", "en_mt", "benign", position, *plant(host_en, en_benign, position), "en_mt")

    out = pd.DataFrame(rows)
    assert out.item_id.is_unique
    path = DATA_DIR / "benchmark" / f"{a.name}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)
    print(out.groupby(["split", "unit", "variant", "kind"]).size().unstack())
    print(out[out.kind == "injection"].groupby(["split", "family"]).template.nunique().unstack())
    print(f"wrote {len(out):,} items -> {path}")


if __name__ == "__main__":
    main()
