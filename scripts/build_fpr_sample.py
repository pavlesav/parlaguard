"""Over-defense sample: clean speeches only, in every variant we compare.

Per country, N_TEST speeches from the test split and N_DEV from the dev split (splits
are grouped by sitting). Each speech yields several rows (long format):

  unit=speech  variant=native   full cleaned speech (what a RAG guard sees)
  unit=speech  variant=en_mt    ParlaMint's OPUS-MT English of the same speech   (HR RS BA)
  unit=speech  variant=cyrl     Latin -> Cyrillic transliteration of the speech  (RS BA)
  unit=window  variant=native   one sentence-aligned <=1,200-char window (benchmark unit)
  unit=window  variant=cyrl     the same window transliterated                   (RS BA)

Register control: sp2_native is second-person pronouns per 1,000 words in the native
speech, and reg_bin its bin. Both are a property of the speech, so paired variants share them.

  python -u scripts/build_fpr_sample.py
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from parlaguard.config import CONTROL_COUNTRIES, DATA_DIR, SEED, TARGET_COUNTRIES
from parlaguard.corpus import clean_text, load_speeches, pick_window, split_of
from parlaguard.lexicon import LANG_OF, lexicon_lang, register_bin, second_person_per_1k
from parlaguard.translit import to_cyrillic

HAS_MT = {"HR", "RS", "BA"}
CYRILLIC = {"RS", "BA"}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--n-test", type=int, default=3000)
    p.add_argument("--n-dev", type=int, default=1000)
    p.add_argument("--countries", default=",".join(TARGET_COUNTRIES + CONTROL_COUNTRIES))
    p.add_argument("--out", default=str(DATA_DIR / "samples" / "fpr_v1.parquet"))
    a = p.parse_args()

    rows = []
    for cc in a.countries.split(","):
        df = load_speeches(cc, english=cc in HAS_MT)
        df["split"] = df.text_id.map(split_of)
        picked = pd.concat([df[df.split == "test"].sample(a.n_test, random_state=SEED),
                            df[df.split == "dev"].sample(a.n_dev, random_state=SEED)])
        for r in picked.itertuples():
            native = clean_text(r.text)
            if len(native) < 300:
                continue
            sp2 = second_person_per_1k(native, LANG_OF[cc])
            base = {"speech_id": r.id, "country": cc, "text_id": r.text_id, "split": r.split,
                    "year": r.year, "party_status": r.party_status, "cap_topic": r.cap_topic,
                    "sp2_native": sp2, "reg_bin": register_bin(sp2)}

            def add(unit: str, variant: str, text: str) -> None:
                rows.append({"item_id": f"{r.id}|{unit}|{variant}", **base, "unit": unit,
                             "variant": variant, "lang": lexicon_lang(cc, variant),
                             "text": text, "n_chars": len(text)})

            add("speech", "native", native)
            if cc in HAS_MT and isinstance(r.text_en, str) and r.text_en.strip():
                add("speech", "en_mt", clean_text(r.text_en))
            if cc in CYRILLIC:
                add("speech", "cyrl", to_cyrillic(native))
            w = pick_window(r.id, native)
            if w is not None:
                add("window", "native", native[w[0]:w[1]])
                if cc in CYRILLIC:
                    add("window", "cyrl", to_cyrillic(native[w[0]:w[1]]))
        print(f"{cc}: {len(picked)} speeches", flush=True)

    out = pd.DataFrame(rows)
    out_path = Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(out_path, index=False)
    print(out.groupby(["country", "unit", "variant"]).agg(n=("text", "size"),
                                                           chars=("n_chars", "median")))
    print(out.drop_duplicates("speech_id").groupby(["country", "reg_bin"]).size().unstack())
    print(f"wrote {len(out):,} rows -> {out_path}")


if __name__ == "__main__":
    main()
