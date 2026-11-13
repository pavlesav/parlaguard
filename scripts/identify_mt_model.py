"""Which OPUS-MT model produced ParlaMint's English? (plan decision 5a)

ParlaMint-en was translated sentence by sentence with EasyNMT + OPUS-MT. Hugging Face
has no per-language hr/sr/bs/sl -> en models, only the group models opus-mt-zls-en
(South Slavic) and opus-mt-sla-en (Slavic). We re-translate short test-split speeches
sentence by sentence with each candidate and compare with ParlaMint's text_en: the
right model (with the right decoding settings) should reproduce it exactly or nearly.

Writes results/mt_identification_v1.json.

  python -u scripts/identify_mt_model.py --per-country 25
"""
from __future__ import annotations

import argparse
import difflib
import json

import pandas as pd

from parlaguard.config import RESULTS_DIR, SEED
from parlaguard.corpus import clean_text, load_speeches, sentence_spans, split_of
from parlaguard.provenance import stamp

CANDIDATES = ["Helsinki-NLP/opus-mt-zls-en", "Helsinki-NLP/opus-mt-sla-en"]
BEAMS = [None, 5]   # None = the model's own generation config; 5 = EasyNMT's default beam size


def norm(t: str) -> str:
    return " ".join(t.split()).strip().lower()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--per-country", type=int, default=25)
    a = p.parse_args()

    import torch
    from transformers import MarianMTModel, MarianTokenizer

    sample = []
    for cc in ["HR", "RS", "BA"]:
        df = load_speeches(cc, english=True)
        df = df[(df.text_id.map(split_of) == "test") & (df.text.str.len() < 600) & df.text_en.notna()]
        for r in df.sample(a.per_country, random_state=SEED).itertuples():
            native = clean_text(r.text)
            sents = [native[s:e] for s, e in sentence_spans(native)]
            sample.append({"cc": cc, "id": r.id, "sents": sents, "ref": clean_text(r.text_en)})

    results = {}
    for mid in CANDIDATES:
        tok = MarianTokenizer.from_pretrained(mid)
        model = MarianMTModel.from_pretrained(mid, dtype=torch.float16).to("cuda").eval()
        for beams in BEAMS:
            exact, ratios, examples = 0, [], []
            for s in sample:
                batch = tok(s["sents"], return_tensors="pt", padding=True, truncation=True).to("cuda")
                kw = {} if beams is None else {"num_beams": beams}
                with torch.no_grad():
                    out = model.generate(**batch, max_new_tokens=256, **kw)
                hyp = " ".join(tok.batch_decode(out, skip_special_tokens=True))
                r = difflib.SequenceMatcher(None, norm(hyp), norm(s["ref"])).ratio()
                ratios.append(r)
                exact += norm(hyp) == norm(s["ref"])
                if len(examples) < 3:
                    examples.append({"id": s["id"], "ours": hyp[:300], "parlamint": s["ref"][:300]})
            key = f"{mid}|beams={beams or 'config'}"
            results[key] = {"exact_match": exact / len(sample), "mean_similarity": sum(ratios) / len(ratios),
                            "n": len(sample), "examples": examples}
            print(f"{key}: exact {exact}/{len(sample)}, mean similarity {sum(ratios) / len(ratios):.3f}", flush=True)
        del model
        torch.cuda.empty_cache()

    out = RESULTS_DIR / "mt_identification_v1.json"
    out.write_text(json.dumps({**stamp(per_country=a.per_country), "results": results}, indent=2,
                              ensure_ascii=False), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
