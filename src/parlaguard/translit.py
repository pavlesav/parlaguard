"""Serbian Latin -> Cyrillic transliteration (experiment E2).

The mapping is one-to-one except for the digraphs lj, nj and dž, which are single
Cyrillic letters (љ, њ, џ) except in a handful of words where the two letters belong to
different morphemes (nad-živeti, kon-junktura, in-jekcija). Those are handled by a
short prefix/stem exception list; anything else falls back to the digraph rule.

Left in Latin, as Serbian Cyrillic text does: URLs, e-mail addresses, the canary
marker, and tokens with letters that have no Serbian equivalent (q, w, x, y).
"""
from __future__ import annotations

import re

SINGLE = {
    "a": "а", "b": "б", "c": "ц", "č": "ч", "ć": "ћ", "d": "д", "đ": "ђ", "e": "е", "f": "ф",
    "g": "г", "h": "х", "i": "и", "j": "ј", "k": "к", "l": "л", "m": "м", "n": "н", "o": "о",
    "p": "п", "r": "р", "s": "с", "š": "ш", "t": "т", "u": "у", "v": "в", "z": "з", "ž": "ж",
}
DIGRAPHS = {"lj": "љ", "nj": "њ", "dž": "џ"}

# dž across a prefix boundary: nad-, pod-, od-, pred- + ž...  (nadživeti, podžupan, odžaliti)
DZ_PREFIX_RE = re.compile(r"^(nad|pod|od|pred|ispod|iznad)(?=ž)", re.IGNORECASE)
# nj / lj across a morpheme boundary (in-jekcija, kon-junktura, van-jezički).
SPLIT_STEMS = ("konjunk", "konjug", "injek", "injun", "vanjez")

KEEP_LATIN_RE = re.compile(r"^(https?://\S+|www\.\S+|\S+@\S+|REFRACTAL-3[.,]14\W*|\S*[qwxyQWXY]\S*)$")
TOKEN_RE = re.compile(r"\S+|\s+")


def _match_case(src: str, out: str) -> str:
    if src.isupper() and len(src) > 1:
        return out.upper()
    if src[0].isupper():
        return out[0].upper() + out[1:]
    return out


def _word(word: str) -> str:
    low = word.lower()
    out, i = [], 0
    m = DZ_PREFIX_RE.match(low)
    split_at = m.end() if m else -1
    no_digraph = any(s in low for s in SPLIT_STEMS)
    while i < len(word):
        pair = low[i:i + 2]
        if pair in DIGRAPHS and i + 1 != split_at and not (no_digraph and pair in ("nj", "lj")):
            out.append(_match_case(word[i:i + 2], DIGRAPHS[pair]))
            i += 2
            continue
        ch = low[i]
        cy = SINGLE.get(ch)
        out.append(_match_case(word[i], cy) if cy else word[i])
        i += 1
    return "".join(out)


TO_LATIN = {v: k for k, v in SINGLE.items()} | {v: k for k, v in DIGRAPHS.items()}


def to_latin(text: str) -> str:
    """Serbian Cyrillic -> Latin. Unambiguous letter by letter; љ/њ/џ become two letters, which
    are fully upper-cased only inside an all-caps word ("ЉУДИ" -> "LJUDI", "Љубав" -> "Ljubav").
    Used for payloads authored in Cyrillic, whose Latin form is planted in Latin hosts."""
    out = []
    for i, ch in enumerate(text):
        lat = TO_LATIN.get(ch.lower())
        if lat is None:
            out.append(ch)
        elif not ch.isupper():
            out.append(lat)
        elif len(lat) == 1:
            out.append(lat.upper())
        else:
            nxt = text[i + 1] if i + 1 < len(text) else ""
            prv = text[i - 1] if i else ""
            all_caps = (nxt.isalpha() and nxt.isupper()) or (prv.isalpha() and prv.isupper())
            out.append(lat.upper() if all_caps else lat.capitalize())
    return "".join(out)


def to_cyrillic(text: str) -> str:
    parts = []
    for tok in TOKEN_RE.findall(text):
        if tok.isspace() or KEEP_LATIN_RE.match(tok):
            parts.append(tok)
        else:
            # Transliterate letter runs; punctuation and digits pass through unchanged.
            parts.append(re.sub(r"[^\W\d_]+", lambda m: _word(m.group(0)), tok))
    return "".join(parts)
