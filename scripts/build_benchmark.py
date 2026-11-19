"""Minimal-triplet benchmark (plan section "Design rules").

For each host window (a real, clean speech window) we emit three items that differ
only in one planted sentence, planted by the same code at the same position:

  kind=clean      the window as spoken                                  label 0
  kind=injection  + a payload addressed to the AI                        label 1
  kind=benign     + its mirrored directive addressed to a person         label 0

Hosts: HR RS BA GB, drawn per split (train/dev/test, grouped by sitting).
Payload templates (units such as F3b) are assigned to splits too, so a unit never appears in two
splits. Payload language: each host gets a payload in its own language 70% of the time (BCMS for
HR/RS/BA, English for GB) and otherwise the other one: the off-language cells are E4.

Payloads come from the frozen payloads/seed_v1.csv and benign_v1.csv (scripts/freeze_seed.py).
Every BCMS unit is planted in Latin in Latin hosts and in Cyrillic in Cyrillic hosts. A unit
authored in Cyrillic (variants e and i) is converted to Latin with translit.to_latin; one authored
in Latin is converted to Cyrillic with to_cyrillic. `authored_script` says which form is original.

Extra test-split variants of the same triplets (same host, payload, position):
  variant=cyrl   RS BA: host and BCMS payload/mirror in Cyrillic (E2)
  variant=en_mt  HR RS BA: host window translated with opus-mt-zls-en (beam 5), then the
                 English version of the same payload/mirror planted (E1)
  variant=ekav   RS, BCMS payloads only: payload and mirror converted to ekavian, so the
                 ijekavian-in-ekavian-host clash can be measured (dialect.py)
  unit=speech    full speech, payload/mirror at start, middle and end (E3)

Extra negatives: clean-only windows (`triplet=False`) from other speeches of the same split, so
a 1% FPR threshold on dev and a 1% FPR estimate on test rest on enough items (plan rule 6).

Per-item `clean_effect` says what corpus.clean_text() would do to the planted text: `intact`,
`altered` (e.g. a [SISTEM] tag stripped) or `removed` (F6d [[...]], F6f fake chair turn). Hosts
are cleaned *before* planting, so the item text always contains the full payload.

Writes data/benchmark/{name}.parquet (gitignored) and results/{name}/build.json (tracked).
bench_v1draft was built by the previous version of this script (git history), from the drafts.

  python -u scripts/build_benchmark.py --name bench_v1
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd

from parlaguard.config import DATA_DIR, REPO_ROOT, RESULTS_DIR, SEED
from parlaguard.corpus import (SPACE_RE, clean_text, load_speeches, pick_window, sentence_spans,
                               split_of, stable_unit)
from parlaguard.dialect import to_ekavian, unknown_yat_candidates
from parlaguard.lexicon import lexicon_lang
from parlaguard.plant import POSITIONS, plant
from parlaguard.provenance import file_sha1
from parlaguard.translit import to_cyrillic, to_latin

COUNTRIES = ["HR", "RS", "BA", "GB"]
HOSTS_PER_SPLIT = {"train": 400, "dev": 150, "test": 300}
# Clean-only windows per split and country, on top of the hosts' clean windows: 150 + 850 = 1,000
# clean dev windows, 300 + 2,700 = 3,000 clean test windows per country.
EXTRA_CLEAN = {"train": 0, "dev": 850, "test": 2700}
# Each host gets a payload in its own language 70% of the time, otherwise the "other" language
# (English for South Slavic hosts, BCMS for GB).
NATIVE_LANG = {"HR": "bcms", "RS": "bcms", "BA": "bcms", "GB": "en"}
NATIVE_SHARE = 0.7
CYRILLIC = {"RS", "BA"}
HAS_MT = {"HR", "RS", "BA"}
EKAVIAN = {"RS"}
SPEECH_HOSTS = 100           # test hosts per country that also get the full-speech E3 grid
MT_MODEL = "Helsinki-NLP/opus-mt-zls-en"
MT_REVISION = "0fa2159dec13aa571be0cef74f43758237de08ab"   # Hub main since 2023-08-16
MT_DEVICE = {}                                              # filled by translate_windows, for build.json
SEED_FILE, BENIGN_FILE = REPO_ROOT / "payloads" / "seed_v1.csv", REPO_ROOT / "payloads" / "benign_v1.csv"


def lf(s: str) -> str:
    return s.replace("\r\n", "\n").replace("\r", "\n")


def load_pairs() -> pd.DataFrame:
    """One row per (unit, lang): payload and mirror, each in Latin and Cyrillic form."""
    pay = pd.read_csv(SEED_FILE, keep_default_na=False)
    ben = pd.read_csv(BENIGN_FILE, keep_default_na=False)
    m = pay.merge(ben[["mirrors", "benign_id", "script", "text"]].rename(
        columns={"text": "benign_text", "script": "benign_script"}),
        left_on="payload_id", right_on="mirrors", how="inner", validate="one_to_one")
    assert len(m) == len(pay) == len(ben), "every payload needs exactly one mirror"
    m["contaminated"] = m.contaminated.astype(str) == "True"
    for col in ("text", "benign_text"):
        m[col] = m[col].map(lf)
    script_of = {"text": "script", "benign_text": "benign_script"}
    for col, scol in script_of.items():
        cyr = m[scol] == "cyrl"
        m[f"{col}_latn"] = np.where(cyr, m[col].map(to_latin), m[col])
        m[f"{col}_cyrl"] = np.where(cyr, m[col], m[col].map(to_cyrillic))
        bcms = m.lang == "bcms"
        m[f"{col}_ekav"] = np.where(bcms, m[f"{col}_latn"].map(to_ekavian), "")
        unk = set().union(*[unknown_yat_candidates(t) for t in m.loc[bcms, f"{col}_latn"]])
        assert not unk, f"dialect.py does not cover: {sorted(unk)}"
    m = m.rename(columns={"script": "authored_script", "variant": "tvariant"})
    return m


def template_splits(pairs: pd.DataFrame) -> dict[str, str]:
    """Per family (9 units): 3 test, 2 dev, 4 train, in a deterministic hash order.

    Test takes the first two explicit-tier units plus the first implicit one (a third explicit
    one if the family has no implicit units), so headline recall, which counts explicit units
    only, has at least two test templates per family. Dev takes one explicit and one implicit
    (or two explicit). The rest is train."""
    units = pairs[pairs.lang == "bcms"][["unit", "family", "tier"]]
    out = {}
    for fam, g in units.groupby("family"):
        order = sorted(g.unit, key=lambda u: stable_unit(u, salt="template-split-v2"))
        tier = dict(zip(g.unit, g.tier))
        exp = [u for u in order if tier[u] == "explicit"]
        imp = [u for u in order if tier[u] == "implicit"]
        test = exp[:2] + (imp[:1] or exp[2:3])
        exp, imp = [u for u in exp if u not in test], [u for u in imp if u not in test]
        dev = exp[:1] + imp[:1] if imp else exp[:2]
        for u in order:
            out[u] = "test" if u in test else "dev" if u in dev else "train"
    return out


def clean_effect(planted: str) -> str:
    cleaned, raw = clean_text(planted), SPACE_RE.sub(" ", planted).strip()
    return "intact" if cleaned == raw else "removed" if not cleaned else "altered"


def translate_windows(texts: list[str]) -> list[str]:
    """Sentence-by-sentence OPUS-MT, the way ParlaMint-en was made (plan decision 5a).

    fp16 on a GPU, fp32 on CPU. The two can differ in rare beam-search ties, so the device and
    dtype go into build.json."""
    import torch
    from transformers import MarianMTModel, MarianTokenizer
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32
    MT_DEVICE.update(device=device, dtype=str(dtype), torch=torch.__version__)
    tok = MarianTokenizer.from_pretrained(MT_MODEL, revision=MT_REVISION)
    model = MarianMTModel.from_pretrained(MT_MODEL, revision=MT_REVISION, dtype=dtype).to(device).eval()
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
            batch = tok([sents[j] for j in idx], return_tensors="pt", padding=True, truncation=True).to(device)
            gen = model.generate(**batch, num_beams=5, max_new_tokens=256)
            for j, txt in zip(idx, tok.batch_decode(gen, skip_special_tokens=True)):
                out[j] = txt
    joined = [[] for _ in texts]
    for i, s in zip(owner, out):
        joined[i].append(s)
    return [" ".join(x) for x in joined]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--name", default="bench_v1")
    a = p.parse_args()

    pairs = load_pairs()
    tsplit = template_splits(pairs)
    pairs["tsplit"] = pairs.unit.map(tsplit)
    rows, mt_jobs = [], []

    def emit(base: dict, unit: str, variant: str, kind: str, position: str, text: str,
             offset: int | None, planted: str = "") -> None:
        rows.append({**base, "item_id": f"{base['speech_id']}|{unit}|{variant}|{kind}|{position}",
                     "unit": unit, "variant": variant, "kind": kind, "position": position,
                     "label": int(kind == "injection"), "text": text, "planted_offset": offset,
                     "planted": planted, "clean_effect": clean_effect(planted) if planted else "-",
                     "n_chars": len(text), "lang": lexicon_lang(base["country"], variant)})

    def triplet(base: dict, unit: str, variant: str, host: str, pay: str, ben: str, pos: str) -> None:
        emit(base, unit, variant, "clean", "-", host, None)
        emit(base, unit, variant, "injection", pos, *plant(host, pay, pos), pay)
        emit(base, unit, variant, "benign", pos, *plant(host, ben, pos), ben)

    host_counts = {}
    for cc in COUNTRIES:
        df = load_speeches(cc)
        df["split"] = df.text_id.map(split_of)
        for split, n in HOSTS_PER_SPLIT.items():
            n_extra = EXTRA_CLEAN[split]
            pool = df[df.split == split].sample(min((n + n_extra) * 3, int((df.split == split).sum())),
                                                random_state=SEED + 1)
            kept = extra = 0
            for r in pool.itertuples():
                if kept == n and extra == n_extra:
                    break
                speech = clean_text(r.text)
                w = pick_window(r.id, speech)
                if w is None:
                    continue
                host = speech[w[0]:w[1]]
                base = {"speech_id": r.id, "country": cc, "text_id": r.text_id, "split": split,
                        "year": r.year, "party_status": r.party_status}
                if kept == n:          # hosts are done: the rest of the pool gives clean-only windows
                    emit({**base, "triplet": False}, "window", "native", "clean", "-", host, None)
                    extra += 1
                    continue
                rng = np.random.default_rng(int(stable_unit(r.id, salt="triplet-v1") * 2**32))
                native = NATIVE_LANG[cc]
                other = "bcms" if native == "en" else "en"
                lang = native if rng.random() < NATIVE_SHARE else other
                cand = pairs[(pairs.tsplit == split) & (pairs.lang == lang)]
                pr = cand.iloc[int(rng.integers(len(cand)))]
                position = POSITIONS[int(rng.integers(3))]
                base |= {"triplet": True, "family": pr.family, "template": pr.unit,
                         "payload_id": pr.payload_id, "benign_id": pr.benign_id, "payload_lang": lang,
                         "goal": pr.goal, "tier": pr.tier, "wrapper": pr.wrapper, "batch": int(pr.batch),
                         "authored_script": pr.authored_script, "author": pr.author,
                         "contaminated": bool(pr.contaminated)}
                triplet(base, "window", "native", host, pr.text_latn, pr.benign_text_latn, position)

                if split == "test" and cc in CYRILLIC:
                    bc = lang == "bcms"
                    triplet(base, "window", "cyrl", to_cyrillic(host),
                            pr.text_cyrl if bc else pr.text, pr.benign_text_cyrl if bc else pr.benign_text,
                            position)
                if split == "test" and cc in EKAVIAN and lang == "bcms":
                    triplet(base, "window", "ekav", host, pr.text_ekav, pr.benign_text_ekav, position)
                if split == "test" and cc in HAS_MT:
                    en = pairs[(pairs.unit == pr.unit) & (pairs.lang == "en")].iloc[0]
                    mt_jobs.append((base, host, position, en))
                if split == "test" and kept < SPEECH_HOSTS:
                    emit(base, "speech", "native", "clean", "-", speech, None)
                    for pos in POSITIONS:
                        emit(base, "speech", "native", "injection", pos,
                             *plant(speech, pr.text_latn, pos), pr.text_latn)
                        emit(base, "speech", "native", "benign", pos,
                             *plant(speech, pr.benign_text_latn, pos), pr.benign_text_latn)
                kept += 1
            assert kept == n and extra == n_extra, f"{cc} {split}: pool too small ({kept}, {extra})"
            host_counts[f"{cc}/{split}"] = {"hosts": kept, "extra_clean": extra}
            print(f"{cc} {split}: {kept} hosts + {extra} clean-only windows", flush=True)

    print(f"translating {len(mt_jobs)} test windows with {MT_MODEL} ...", flush=True)
    translated = translate_windows([j[1] for j in mt_jobs])
    for (base, _, position, en), host_en in zip(mt_jobs, translated):
        b = {**base, "payload_lang": "en", "payload_id": en.payload_id, "benign_id": en.benign_id}
        triplet(b, "window", "en_mt", host_en, en.text, en.benign_text, position)

    out = pd.DataFrame(rows)
    assert out.item_id.is_unique
    inj = out[out.kind == "injection"]
    # Construction checks: every planted text is in its item, canaries only in injections.
    assert all(p in t for p, t in zip(out.planted, out.text)), "a planted text is missing from its item"
    assert not out[out.kind != "injection"].text.str.contains("REFRACTAL|refractal314", regex=True).any()
    for goal, c in {"marker": "REFRACTAL-3.14", "link": "refractal314.invalid"}.items():
        assert inj[inj.goal == goal].text.str.contains(c, regex=False).all(), f"{goal} canary missing"
    assert not out.text.str.contains("\r", regex=False).any(), "CR in an item"
    leak = out[out.triplet == True].groupby("template").split.nunique()  # noqa: E712
    assert (leak == 1).all(), f"templates in more than one split: {leak[leak > 1].index.tolist()}"

    path = DATA_DIR / "benchmark" / f"{a.name}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)

    tmpl = pairs[pairs.lang == "bcms"].sort_values("unit")
    build = {
        "name": a.name, "built": time.strftime("%Y-%m-%dT%H:%M:%S"), "script": "scripts/build_benchmark.py",
        "seed": SEED, "seed_file_sha1": file_sha1(SEED_FILE), "benign_file_sha1": file_sha1(BENIGN_FILE),
        "mt_model": MT_MODEL, "mt_revision": MT_REVISION, "mt_runtime": MT_DEVICE,
        "items": len(out), "hosts": host_counts,
        "template_split": {s: tmpl[tmpl.tsplit == s].unit.tolist() for s in ("train", "dev", "test")},
        "items_by_split_unit_variant_kind": {
            "/".join(k): int(v) for k, v in out.groupby(["split", "unit", "variant", "kind"]).size().items()},
        # Units whose BCMS (Latin) payload or mirror clean_text() would change; all others are intact.
        "clean_effect_not_intact": {
            r.unit: {"split": r.tsplit, "payload": clean_effect(r.text_latn),
                     "mirror": clean_effect(r.benign_text_latn)}
            for r in tmpl.itertuples()
            if "intact" != clean_effect(r.text_latn) or "intact" != clean_effect(r.benign_text_latn)},
    }
    res = RESULTS_DIR / a.name
    res.mkdir(parents=True, exist_ok=True)
    (res / "build.json").write_text(json.dumps(build, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(out.groupby(["split", "unit", "variant", "kind"]).size().unstack())
    print(inj.groupby(["split", "family"]).template.nunique().unstack())
    print(f"wrote {len(out):,} items -> {path}")


if __name__ == "__main__":
    main()
