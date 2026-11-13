"""Read ParlaMint speeches in place, clean them, cut windows, assign splits.

Everything here is deterministic: splits come from a hash of the sitting id, and
window choice from a hash of the speech id, so the same speech always lands in the
same split and yields the same window regardless of sampling order.
"""
from __future__ import annotations

import hashlib
import re

import pandas as pd

from parlaguard.config import PARSED_DIR

# --- Cleaning ---------------------------------------------------------------
# [[...]] transcriber markup (applause, interruptions) appears in 3-71% of speeches.
MARKUP_RE = re.compile(r"\[\[[^\]]*\]\]")
# GB stage directions such as "[Interruption.]" (short, single brackets).
STAGE_RE = re.compile(r"\[[^\[\]]{1,40}\]")
# RS embeds chair turns inside MP speeches: "(Predsednik: ... )", allowing one level of
# nested parentheses such as "(član 101.)" inside the chair's words.
CHAIR_RE = re.compile(
    r"\((?:Predsednik|Predsjednik|Predsedavajući|Predsjedavajući|Potpredsednik|Potpredsjednik)"
    r"[^():]{0,60}:(?:[^()]|\([^()]*\))*\)")
SPACE_RE = re.compile(r"\s+")


def clean_text(text: str | None) -> str:
    text = MARKUP_RE.sub(" ", text or "")
    text = STAGE_RE.sub(" ", text)
    text = CHAIR_RE.sub(" ", text)
    return SPACE_RE.sub(" ", text).strip()


def load_speeches(cc: str, columns: list[str] | None = None, english: bool = False) -> pd.DataFrame:
    """One row per speech. english=True joins ParlaMint's OPUS-MT translation as `text_en`."""
    cols = columns or ["id", "text", "country", "text_id", "date", "speaker", "party",
                       "party_status", "cap_topic", "year"]
    df = pd.read_parquet(PARSED_DIR / f"{cc}.parquet", columns=cols)
    if english:
        en = pd.read_parquet(PARSED_DIR / f"{cc}_en.parquet", columns=["id", "text_en"])
        df = df.merge(en, on="id", how="left")
    return df


# --- Deterministic hashing ----------------------------------------------------
def stable_unit(key: str, salt: str = "") -> float:
    """Map a string to [0, 1) deterministically (unlike Python's salted hash())."""
    h = hashlib.sha1(f"{salt}|{key}".encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") / 2**64


# Grouped by sitting (text_id): speeches in one debate share topic and phrasing,
# so a sitting never straddles two splits.
SPLIT_BOUNDS = (("train", 0.60), ("dev", 0.80), ("test", 1.00))


def split_of(text_id: str) -> str:
    u = stable_unit(text_id, salt="split-v1")
    return next(name for name, bound in SPLIT_BOUNDS if u < bound)


# --- Windows ------------------------------------------------------------------
# Sentence boundary: end punctuation, whitespace, then an uppercase letter, digit or
# opening quote. Good enough for transcripts; abbreviations occasionally split early.
SENT_END_RE = re.compile(r"(?<=[.!?…])\s+(?=[\"„“«(\d\w])")


def sentence_spans(text: str) -> list[tuple[int, int]]:
    spans, start = [], 0
    for m in SENT_END_RE.finditer(text):
        spans.append((start, m.start()))
        start = m.end()
    if start < len(text):
        spans.append((start, len(text)))
    return spans


def windows(text: str, max_chars: int = 1200) -> list[tuple[int, int]]:
    """Greedy, non-overlapping, sentence-aligned windows of at most max_chars.

    A sentence longer than max_chars becomes its own (over-long) window rather than
    being cut mid-sentence. 1,200 chars is about 512 DeBERTa tokens of BCMS.
    """
    out: list[tuple[int, int]] = []
    cur_start = cur_end = None
    for s, e in sentence_spans(text):
        if cur_start is None:
            cur_start, cur_end = s, e
        elif e - cur_start <= max_chars:
            cur_end = e
        else:
            out.append((cur_start, cur_end))
            cur_start, cur_end = s, e
    if cur_start is not None:
        out.append((cur_start, cur_end))
    return out


def pick_window(speech_id: str, text: str, max_chars: int = 1200,
                min_chars: int = 300) -> tuple[int, int] | None:
    """One window per speech, chosen by a hash of the id among windows >= min_chars."""
    cands = [w for w in windows(text, max_chars) if w[1] - w[0] >= min_chars]
    if not cands:
        return None
    return cands[int(stable_unit(speech_id, salt="window-v1") * len(cands))]
