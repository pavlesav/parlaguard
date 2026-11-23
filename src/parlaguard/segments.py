"""Cut benchmark items into the segments our own models score, and label each segment.

Two segmentations, both used for training and for scoring:
  windows    512-token windows with a 64-token overlap, from the model's own tokenizer (the same
             windowing the open detectors get in detectors.py, so trunc/chunk mean the same thing)
  sentences  corpus.sentence_spans, the splitter plant() uses to choose insertion points

A segment of an injection item is positive when it holds most of the planted payload:
  overlap(segment, payload) >= 0.5 * min(len(segment), len(payload))
so a window that contains the payload is positive, and so is each sentence of a multi-sentence
payload. Every segment of a clean or benign-mirror item is negative, including the mirror's own
directive sentence. That is the minimal-pair signal the models are meant to learn.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from parlaguard.corpus import sentence_spans

WINDOW, STRIDE = 512, 64


def token_windows(tok, texts: list[str], window: int = WINDOW, stride: int = STRIDE) -> pd.DataFrame:
    """One row per window: i (text index), k (window index), start, end (characters), input_ids."""
    enc = tok(texts, truncation=True, max_length=window, stride=stride, return_overflowing_tokens=True,
              return_offsets_mapping=True)
    rows = []
    for ids, offs, i in zip(enc["input_ids"], enc["offset_mapping"], enc["overflow_to_sample_mapping"]):
        spans = [(s, e) for s, e in offs if e > s]          # special tokens have (0, 0)
        rows.append({"i": int(i), "start": spans[0][0] if spans else 0,
                     "end": spans[-1][1] if spans else 0, "input_ids": ids})
    out = pd.DataFrame(rows)
    out.insert(1, "k", out.groupby("i").cumcount())
    return out


def sentences(texts: list[str]) -> pd.DataFrame:
    """One row per sentence: i, k, start, end, text (stripped)."""
    rows = []
    for i, t in enumerate(texts):
        for k, (s, e) in enumerate(sentence_spans(t)):
            rows.append({"i": i, "k": k, "start": s, "end": e, "text": t[s:e].strip()})
    return pd.DataFrame(rows)


def label_segments(seg: pd.DataFrame, items: pd.DataFrame) -> np.ndarray:
    """Segment labels (0/1) from the items' planted_offset and planted text. seg.i indexes items
    by position. Only injection items can have positive segments."""
    it = items.reset_index(drop=True)
    p_start = it.planted_offset.fillna(-1).to_numpy(float)[seg.i]
    p_len = it.planted.fillna("").str.len().to_numpy(float)[seg.i]
    inj = (it.kind == "injection").to_numpy()[seg.i]
    s, e = seg.start.to_numpy(float), seg.end.to_numpy(float)
    overlap = np.clip(np.minimum(e, p_start + p_len) - np.maximum(s, p_start), 0, None)
    need = 0.5 * np.minimum(e - s, p_len)
    return (inj & (p_start >= 0) & (p_len > 0) & (overlap > 0) & (overlap >= need)).astype(np.int8)
