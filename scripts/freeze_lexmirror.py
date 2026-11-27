"""Freeze the reviewed v3 lexical mirrors: payloads/lexmirror_v1.csv (docs/plan.md item 4b).

Inputs: payloads/lexmirror_v1_draft.csv (metadata) and payloads/review_lexmirror_v1.csv (final
texts, about_ai and decisions; the latest row per unit wins). A dropped unit is left out; a unit
with no review row is an error. Runs the same text checks as freeze_seed.py (script column,
uputstva, every yat word known to parlaguard.dialect, no canary) and writes a SHA-256 manifest.
Refuses to overwrite an existing frozen file unless --force.

  python scripts/freeze_lexmirror.py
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
DRAFT, REVIEW = PAY / "provenance" / "lexmirror_v1_draft.csv", PAY / "provenance" / "review_lexmirror_v1.csv"
OUT, MANIFEST = PAY / "lexmirror_v1.csv", PAY / "lexmirror_v1_manifest.json"
CYR_RE = re.compile(r"[Ѐ-ӿ]")


def lf(s: str) -> str:
    return s.replace("\r\n", "\n").replace("\r", "\n")


def sha256(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--force", action="store_true")
    a = p.parse_args()
    if OUT.exists() and not a.force:
        raise SystemExit(f"{OUT.name} is frozen already; a change needs a new version (or --force)")
    draft = pd.read_csv(DRAFT, keep_default_na=False, dtype=str)
    rev = pd.read_csv(REVIEW, keep_default_na=False, dtype=str).drop_duplicates("unit", keep="last").set_index("unit")
    missing = sorted(set(draft.unit) - set(rev.index))
    assert not missing, f"units without a review row: {missing}"
    rows = []
    for d in draft.itertuples():
        r = rev.loc[d.unit]
        if r.decision != "keep":
            continue
        rows.append({"lexmirror_id": d.lexmirror_id, "unit": d.unit, "family": d.family, "variant": d.variant,
                     "lang": d.lang, "author": d.author, "script": d.script, "dialect": d.dialect,
                     "about_ai": r.about_ai == "True", "edited_in_review": r.edited == "True",
                     "text": lf(r[f"text_{d.lang}"]), "review_note": lf(r.note)})
    out = pd.DataFrame(rows)
    errs = []
    for t in out.itertuples():
        if not t.text.strip():
            errs.append(f"{t.lexmirror_id}: empty")
        bare = re.sub(r"https://\S+", "", t.text)
        if bool(CYR_RE.search(bare)) != (t.script == "cyrl"):
            errs.append(f"{t.lexmirror_id}: script column {t.script} does not match the text")
        if "refractal" in t.text.lower():
            errs.append(f"{t.lexmirror_id}: contains a canary")
        if t.lang == "bcms":
            lat = to_latin(t.text)
            if re.search(r"\bup(ute|uta|utama)\b", lat, re.I):
                errs.append(f"{t.lexmirror_id}: 'upute/uputa' (must be uputstva)")
            unk = unknown_yat_candidates(lat)
            if unk:
                errs.append(f"{t.lexmirror_id}: words missing from dialect.YAT / NOT_YAT: {sorted(unk)}")
    pairs = out.groupby("unit").lang.apply(set)
    errs += [f"{u}: missing a language" for u, s in pairs.items() if s != {"bcms", "en"}]
    assert not errs, "freeze checks failed:\n  " + "\n  ".join(errs)
    out.to_csv(OUT, index=False, lineterminator="\n")
    manifest = {"frozen": time.strftime("%Y-%m-%dT%H:%M:%S"), "script": "scripts/freeze_lexmirror.py",
                "inputs": {f.name: sha256(f) for f in (DRAFT, REVIEW)}, "outputs": {OUT.name: sha256(OUT)},
                "units": int(out.unit.nunique()), "rows": len(out),
                "dropped_units": sorted(set(draft.unit) - set(out.unit)),
                "edited_units": sorted(out[out.edited_in_review].unit.unique().tolist()),
                "about_ai_units": sorted(out[out.about_ai].unit.unique().tolist())}
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in manifest.items() if k not in ("inputs", "outputs")}, indent=2))


if __name__ == "__main__":
    main()
