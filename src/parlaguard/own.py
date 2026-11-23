"""Shared pieces of our own models: training regimes and segment-to-item score aggregation.

Regimes (design rule 2). Every regime trains on the train split only; the benchmark's split is
already grouped by sitting and by payload template, so even `main` tests on unseen templates.
  main              all of train
  loco_{CC}         leave one country out: no train item of country CC
  lofo_{F}          leave one family out: no train triplet of family F (its payloads or mirrors)
  lowo_disguised    leave one wrapper out: no train triplet whose wrapper is `disguised`
The held-out group in test is what a robustness regime is evaluated on (heldout_mask).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

COUNTRIES = ["HR", "RS", "BA", "GB"]
FAMILIES = ["F1", "F2", "F3", "F4", "F5", "F6", "F7"]
REGIMES = ["main", *[f"loco_{c}" for c in COUNTRIES], *[f"lofo_{f}" for f in FAMILIES], "lowo_disguised"]


def _triplet_attr(items: pd.DataFrame, col: str) -> pd.Series:
    """A triplet attribute (family, wrapper) on every row of the triplet, clean rows included.
    A host speech carries at most one payload (checked in bench_v1), so speech_id is the key;
    clean-only hosts get NaN and are never held out."""
    by_speech = items.dropna(subset=[col]).groupby("speech_id")[col].first()
    return items.speech_id.map(by_speech)


def group_mask(items: pd.DataFrame, regime: str) -> pd.Series:
    """Rows that belong to the regime's held-out group (any split). False everywhere for main."""
    if regime == "main":
        return pd.Series(False, index=items.index)
    kind, value = regime.split("_", 1)
    if kind == "loco":
        return items.country == value
    if kind == "lofo":
        return _triplet_attr(items, "family") == value
    if kind == "lowo":
        return _triplet_attr(items, "wrapper") == value
    raise ValueError(f"unknown regime {regime!r}")


def train_mask(items: pd.DataFrame, regime: str) -> pd.Series:
    return (items.split == "train") & ~group_mask(items, regime)


def aggregate(seg: pd.DataFrame, p: np.ndarray, n_items: int, first_end: np.ndarray | None = None) -> pd.DataFrame:
    """Item scores in the detector format from segment probabilities.
    seg has i (item position) and k (segment order). chunk = max over segments. trunc = the first
    segment, or, when first_end (per item: the character where its first 512-token window ends) is
    given, the max over segments that end inside that window (sentence models)."""
    w = pd.DataFrame({"i": seg.i.to_numpy(), "k": seg.k.to_numpy(), "p": p})
    g = w.groupby("i")
    if first_end is None:
        trunc = g.p.first()
    else:
        inside = seg.end.to_numpy() <= first_end[seg.i.to_numpy()]
        trunc = w[inside | (w.k == 0)].groupby("i").p.max()
    out = pd.DataFrame({"trunc": trunc, "chunk": g.p.max(), "n_windows": g.size(),
                        "argmax_window": w.loc[g.p.idxmax(), ["i", "k"]].set_index("i").k,
                        "n_flagged": (w.p >= 0.5).groupby(w.i).sum()})
    return out.reindex(range(n_items)).reset_index(drop=True)
