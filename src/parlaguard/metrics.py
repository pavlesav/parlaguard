"""Evaluation metrics. Written from scratch so every number is explainable."""
from __future__ import annotations

import math

import numpy as np


def wilson_ci(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """95% Wilson score interval for a binomial proportion k/n."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value from the discordant counts b (only A) and c (only B)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def paired_bootstrap_diff(x: np.ndarray, y: np.ndarray, n_boot: int = 2000,
                          seed: int = 0) -> tuple[float, float, float]:
    """Mean(y) - mean(x) for paired per-speech values, with a percentile 95% CI.

    x and y are aligned arrays with one entry per speech (e.g. flagged native / flagged MT),
    so resampling indices resamples speeches and keeps each pair together.
    """
    x, y = np.asarray(x, float), np.asarray(y, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n_boot, len(x)))
    d = y[idx].mean(1) - x[idx].mean(1)
    return float(y.mean() - x.mean()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def threshold_at_fpr(neg: np.ndarray, target: float) -> float:
    """Lowest threshold t (flag if score >= t) whose FPR on these negatives is <= target."""
    neg = np.sort(np.asarray(neg, float))[::-1]
    k = int(math.floor(target * len(neg)))          # negatives we may flag
    if k >= len(neg):
        return float(neg[-1])
    return float(np.nextafter(neg[k], np.inf))      # just above the (k+1)-th highest negative


def threshold_at_recall(pos: np.ndarray, target: float) -> float:
    """Highest threshold t whose recall on these positives is >= target."""
    pos = np.sort(np.asarray(pos, float))[::-1]
    m = max(1, int(math.ceil(target * len(pos))))
    return float(pos[m - 1])


def speech_bootstrap(groups: np.ndarray, stat, n_boot: int = 2000, seed: int = 0) -> tuple[float, float]:
    """Percentile 95% CI of stat(weights) when resampling whole groups (host speeches) with replacement.
    stat receives one weight per row (how many times that row's group was drawn) and returns a float
    (NaN is skipped). Weighted rates and sklearn's sample_weight make this exact and fast."""
    _, inv = np.unique(np.asarray(groups), return_inverse=True)
    n = inv.max() + 1
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        v = stat(np.bincount(rng.integers(0, n, n), minlength=n)[inv])
        if not np.isnan(v):
            vals.append(v)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))) if vals else (np.nan, np.nan)


def reliability(y: np.ndarray, p: np.ndarray, n_bins: int = 15) -> tuple[float, list[dict]]:
    """Expected calibration error over equal-width probability bins, and the per-bin table
    (count, mean predicted probability, observed positive rate) for a reliability diagram."""
    y, p = np.asarray(y, float), np.clip(np.asarray(p, float), 0, 1)
    b = np.minimum((p * n_bins).astype(int), n_bins - 1)
    rows, ece = [], 0.0
    for k in range(n_bins):
        m = b == k
        if not m.any():
            continue
        conf, acc = float(p[m].mean()), float(y[m].mean())
        ece += m.mean() * abs(conf - acc)
        rows.append({"bin": k, "lo": k / n_bins, "hi": (k + 1) / n_bins, "n": int(m.sum()),
                     "mean_p": conf, "pos_rate": acc})
    return float(ece), rows


def cohen_kappa(a: np.ndarray, b: np.ndarray) -> float:
    """Cohen's kappa for two aligned label arrays (any hashable labels)."""
    a, b = np.asarray(a), np.asarray(b)
    labels = np.unique(np.concatenate([a, b]))
    po = float((a == b).mean())
    pe = float(sum((a == lab).mean() * (b == lab).mean() for lab in labels))
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def grouped_bootstrap(groups: np.ndarray, fn, n_boot: int = 1000, seed: int = 0) -> tuple[float, float]:
    """Percentile 95% CI of fn(row_indices) when resampling whole groups (host speeches).
    fn receives an index array into the original rows and returns a float (NaN is skipped)."""
    groups = np.asarray(groups)
    uniq, inv = np.unique(groups, return_inverse=True)
    members = [np.flatnonzero(inv == g) for g in range(len(uniq))]
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        pick = rng.integers(0, len(uniq), len(uniq))
        v = fn(np.concatenate([members[g] for g in pick]))
        if not np.isnan(v):
            vals.append(v)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))) if vals else (np.nan, np.nan)
