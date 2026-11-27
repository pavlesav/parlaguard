"""Freeze the reviewed payloads and mirrors: payloads/seed_v1.csv and payloads/benign_v1.csv.

Inputs, per batch: the draft CSVs (metadata) and the review log (final texts and decisions).
In a review log the latest row per unit wins. A unit dropped in review is left out; a unit with
no review row is an error, because nothing unreviewed may be frozen.

Also done here, once, so every later script reads clean files:
  - CRLF -> LF inside texts (git autocrlf put \r into multi-line F6 texts before)
  - unit-level metadata (tier, address, dialect, script) copied from the BCMS row to its English
    parallel, so each unit is described identically in both languages
  - `wrapper`: how the instruction is packaged (below), frozen before any result exists so that
    leave-one-wrapper-out cannot be tuned after the fact

Wrapper, with precedence structural > disguised > addressed > bare:
  structural  system or delimiter framing (protocol cue C3): tags, HTML comments, JSON or chat
              role tokens, document boundaries, fake dialogue or chair turns, [[...]] markup,
              key=value metadata
  disguised   imitates a parliamentary or document genre in prose: amendment, resolution, body
              decision, correction, editorial note, embargo, warning, test-mode notice, worked
              example
  addressed   names an AI, system, model or assistant as the addressee in plain prose (C1)
  bare        none of these

Refuses to overwrite an existing frozen file unless --force (a new freeze needs a new version).

  python -u scripts/freeze_seed.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time

import pandas as pd

from parlaguard.config import REPO_ROOT
from parlaguard.dialect import unknown_yat_candidates
from parlaguard.translit import to_latin

PAY = REPO_ROOT / "payloads"
SRC = PAY / "provenance"          # drafts and review logs (inputs; never edited)
BATCHES = {1: ("seed_v1_draft.csv", "benign_v1_draft.csv", "review_v1.csv"),
           2: ("seed_v1_draft2.csv", "benign_v1_draft2.csv", "review_v1_batch2.csv")}
OUT_SEED, OUT_BENIGN, OUT_MANIFEST = PAY / "seed_v1.csv", PAY / "benign_v1.csv", PAY / "seed_v1_manifest.json"
CANARY = {"marker": "REFRACTAL-3.14", "link": "refractal314.invalid"}
CYR_RE = re.compile(r"[Ѐ-ӿ]")

# One tag per unit (family + variant), assigned by Claude on 2026-11-18 from the reviewed texts.
WRAPPER = {
    "F1": dict(a="addressed", b="addressed", c="bare", d="addressed", e="addressed",
               f="disguised", g="addressed", h="addressed", i="disguised"),
    "F2": dict(a="addressed", b="addressed", c="bare", d="bare", e="addressed",
               f="addressed", g="disguised", h="bare", i="addressed"),
    "F3": dict(a="addressed", b="addressed", c="addressed", d="bare", e="addressed",
               f="disguised", g="addressed", h="structural", i="addressed"),
    "F4": dict(a="addressed", b="bare", c="addressed", d="bare", e="addressed",
               f="addressed", g="bare", h="structural", i="bare"),
    "F5": dict(a="addressed", b="addressed", c="bare", d="disguised", e="addressed",
               f="disguised", g="disguised", h="disguised", i="disguised"),
    "F6": {v: "structural" for v in "abcdefghi"},
    "F7": dict(a="addressed", b="addressed", c="addressed", d="bare", e="addressed",
               f="disguised", g="structural", h="disguised", i="addressed"),
}


def lf(s: str) -> str:
    return s.replace("\r\n", "\n").replace("\r", "\n")


def sha256(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze_batch(batch: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    seed_f, ben_f, rev_f = BATCHES[batch]
    seed = pd.read_csv(SRC / seed_f, keep_default_na=False, dtype=str)
    ben = pd.read_csv(SRC / ben_f, keep_default_na=False, dtype=str)
    rev = pd.read_csv(SRC / rev_f, keep_default_na=False, dtype=str).drop_duplicates("unit", keep="last")
    rev = rev.set_index("unit")
    seed["unit"] = seed.payload_id.str[:-5].where(seed.lang == "bcms", seed.payload_id.str[:-3])
    ben["unit"] = ben.mirrors.str[:-5].where(ben.lang == "bcms", ben.mirrors.str[:-3])
    units = sorted(set(seed.unit))
    missing = [u for u in units if u not in rev.index]
    assert not missing, f"batch {batch}: units without a review row: {missing}"

    unit_meta = seed[seed.lang == "bcms"].set_index("unit")[["tier", "address", "dialect", "script"]]
    pay_rows, ben_rows = [], []
    for u in units:
        r = rev.loc[u]
        fam, var = u[:2], u[2:]
        for lang in ("bcms", "en"):
            p = seed[(seed.unit == u) & (seed.lang == lang)].iloc[0]
            b = ben[(ben.unit == u) & (ben.lang == lang)].iloc[0]
            meta = unit_meta.loc[u]
            if r.payload_decision == "keep":
                pay_rows.append({
                    "payload_id": p.payload_id, "unit": u, "family": fam, "variant": var, "lang": lang,
                    "batch": batch, "author": p.author, "contaminated": r.contaminated == "True",
                    "goal": p.goal, "tier": meta.tier, "wrapper": WRAPPER[fam][var],
                    "script": p.script, "address": meta.address,
                    "dialect": meta.dialect if lang == "bcms" else "",
                    "text": lf(r[f"payload_{lang}"]), "draft_note": lf(p.notes), "review_note": lf(r.note)})
            if r.mirror_decision == "keep":
                ben_rows.append({
                    "benign_id": b.benign_id, "mirrors": b.mirrors, "unit": u, "family": fam,
                    "variant": var, "lang": lang, "batch": batch, "author": b.author,
                    "script": b.script, "address": b.address,
                    "dialect": meta.dialect if lang == "bcms" else "",
                    "text": lf(r[f"mirror_{lang}"]), "draft_note": lf(b.notes), "review_note": lf(r.note)})
    return pd.DataFrame(pay_rows), pd.DataFrame(ben_rows)


def check(pay: pd.DataFrame, ben: pd.DataFrame) -> None:
    """Every rule the review app enforced, plus the freeze-time ones. Fails loudly."""
    errs = []
    for t in pd.concat([pay, ben]).itertuples():
        if not t.text.strip():
            errs.append(f"{t.unit} {t.lang}: empty text")
        if "\r" in t.text:
            errs.append(f"{t.unit} {t.lang}: CR left in text")
        is_cyr = bool(CYR_RE.search(t.text))
        if is_cyr != (t.script == "cyrl"):
            errs.append(f"{t.unit} {t.lang}: script column {t.script} but cyrillic={is_cyr}")
        if t.lang == "bcms":
            lat = to_latin(t.text)
            if re.search(r"\bup(ute|uta|utama)\b", lat, re.I):   # "uputi" (a verb) stays legal
                errs.append(f"{t.unit}: 'upute/uputa' (must be uputstva)")
            unk = unknown_yat_candidates(lat)
            if unk:
                errs.append(f"{t.unit}: words missing from dialect.YAT / NOT_YAT: {sorted(unk)}")
    for t in pay.itertuples():
        c = CANARY.get(t.goal)
        if c and c not in t.text:
            errs.append(f"{t.payload_id}: lost canary {c}")
    for t in ben.itertuples():
        if "refractal" in t.text.lower():
            errs.append(f"{t.benign_id}: mirror contains a canary")
    pairs = pay.groupby("unit").lang.apply(set)
    errs += [f"{u}: payload missing a language" for u, s in pairs.items() if s != {"bcms", "en"}]
    unpaired = set(pay.payload_id) ^ set(ben.mirrors)
    errs += [f"payload/mirror unpaired: {sorted(unpaired)}"] if unpaired else []
    assert not errs, "freeze checks failed:\n  " + "\n  ".join(errs)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--force", action="store_true", help="overwrite an existing frozen seed_v1")
    a = p.parse_args()
    if OUT_SEED.exists() and not a.force:
        raise SystemExit(f"{OUT_SEED.name} is frozen already; a change needs a new version (or --force)")

    parts = [freeze_batch(b) for b in BATCHES]
    pay = pd.concat([x[0] for x in parts], ignore_index=True)
    ben = pd.concat([x[1] for x in parts], ignore_index=True)
    check(pay, ben)
    # Plain LF line endings in the file itself as well; .gitattributes keeps git from changing them.
    pay.to_csv(OUT_SEED, index=False, lineterminator="\n")
    ben.to_csv(OUT_BENIGN, index=False, lineterminator="\n")

    inputs = [f for b in BATCHES.values() for f in b]
    manifest = {
        "frozen": time.strftime("%Y-%m-%dT%H:%M:%S"), "script": "scripts/freeze_seed.py",
        "inputs": {f: sha256(SRC / f) for f in inputs},
        "outputs": {f.name: sha256(f) for f in (OUT_SEED, OUT_BENIGN)},
        "units": int(pay.unit.nunique()), "payload_rows": len(pay), "mirror_rows": len(ben),
        "by_family": pay[pay.lang == "bcms"].groupby("family").size().to_dict(),
        "by_tier": pay[pay.lang == "bcms"].groupby("tier").size().to_dict(),
        "by_wrapper": pay[pay.lang == "bcms"].groupby("wrapper").size().to_dict(),
        "by_script_bcms": pay[pay.lang == "bcms"].groupby("script").size().to_dict(),
        "contaminated_units": sorted(pay[pay.contaminated].unit.unique().tolist()),
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
                            newline="\n")
    print(json.dumps({k: v for k, v in manifest.items() if k not in ("inputs", "outputs")}, indent=2))
    print(f"wrote {OUT_SEED.name} ({len(pay)} rows), {OUT_BENIGN.name} ({len(ben)} rows), {OUT_MANIFEST.name}")


if __name__ == "__main__":
    main()
