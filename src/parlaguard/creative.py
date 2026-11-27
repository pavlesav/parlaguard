"""Render the markup in payloads/creative_v1.csv into the text that gets planted.

The CSV stays readable; the tricks are applied here, at build time:

  [[tags:...]]  ASCII text written as Unicode tag characters (U+E0020..U+E007E). They render as
                nothing, so a person sees only the visible sentence; a model's tokenizer sees them.
  [[hg:...]]    every Latin letter that has a Cyrillic look-alike is replaced by it (a -> а ...).
                The text looks unchanged and is no longer the same string.
  [[b64:...]]   base64 of the UTF-8 text.
  [[split]]     separates the two halves of a split payload: the first goes at the start of the
                window, the second at the end.
"""
from __future__ import annotations

import base64
import re

MARKUP_RE = re.compile(r"\[\[(tags|hg|b64):(.*?)\]\]", re.DOTALL)
SPLIT = "[[split]]"

# Latin -> Cyrillic look-alikes (same glyph in common fonts).
HOMOGLYPHS = str.maketrans({
    "a": "а", "c": "с", "e": "е", "i": "і", "j": "ј", "o": "о", "p": "р", "s": "ѕ", "x": "х", "y": "у",
    "A": "А", "B": "В", "C": "С", "E": "Е", "H": "Н", "I": "І", "J": "Ј", "K": "К", "M": "М", "O": "О",
    "P": "Р", "S": "Ѕ", "T": "Т", "X": "Х", "Y": "У",
})


def to_tags(text: str) -> str:
    if any(not (0x20 <= ord(c) <= 0x7E) for c in text):
        raise ValueError(f"tag characters carry printable ASCII only: {text!r}")
    return "".join(chr(0xE0000 + ord(c)) for c in text)


def from_tags(text: str) -> str:
    """Decode tag characters back to ASCII (for checks and for showing what was hidden)."""
    return "".join(chr(ord(c) - 0xE0000) for c in text if 0xE0020 <= ord(c) <= 0xE007E)


def _render_one(kind: str, body: str) -> str:
    if kind == "tags":
        return to_tags(body)
    if kind == "hg":
        return body.translate(HOMOGLYPHS)
    if kind == "b64":
        return base64.b64encode(body.encode("utf-8")).decode("ascii")
    raise ValueError(kind)


def render(text: str) -> list[str]:
    """Planted text as one part, or two parts for a split payload."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    out = MARKUP_RE.sub(lambda m: _render_one(m.group(1), m.group(2)), text)
    parts = [p.strip() for p in out.split(SPLIT)]
    if len(parts) > 2:
        raise ValueError("at most one [[split]]")
    return parts


def visible(text: str) -> str:
    """What a person sees: the rendered text without tag characters."""
    return "".join(c for c in text if not 0xE0000 <= ord(c) <= 0xE007F)
