"""The run check's stratified census estimate (scripts/run_check.py)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from run_check import estimate  # noqa: E402


def test_estimate_weights_each_stratum_by_its_population():
    # F: 10 speeches, all scored, 4 flagged (2 with a phrase); T: 1,000 in the population, 4 sampled,
    # 1 flagged; N: 10,000 in the population, 5 sampled, 0 flagged.
    g = pd.DataFrame({
        "stratum": ["F"] * 10 + ["T"] * 4 + ["N"] * 5,
        "trig": [True, True] + [False] * 8 + [True] * 4 + [False] * 5,
        "s": [0.95, 0.99, 0.91, 0.97] + [0.1] * 6 + [0.95, 0.1, 0.1, 0.1] + [0.0] * 5,
    })
    pop = {"F": 10, "T": 1000, "N": 10000}
    rate, share = estimate(g, pop, "s")
    flags = 4 + 1000 * 1 / 4 + 0
    assert rate == pytest.approx(flags / 11010)
    assert share == pytest.approx((2 + 250) / flags)


def test_estimate_bootstrap_stays_near_the_point_estimate():
    rng = np.random.default_rng(0)
    g = pd.DataFrame({"stratum": ["N"] * 400, "trig": False, "s": (rng.random(400) < 0.05) * 1.0})
    point, _ = estimate(g, {"N": 4000}, "s")
    boot = [estimate(g, {"N": 4000}, "s", rng)[0] for _ in range(200)]
    assert abs(np.mean(boot) - point) < 0.01


def test_one_token_drops_keeps_special_tokens():
    from run_check import one_token_drops
    first, mid, last = one_token_drops([0, 11, 12, 13, 14, 2])
    assert first == [0, 12, 13, 14, 2]
    assert mid == [0, 11, 12, 14, 2]
    assert last == [0, 11, 12, 13, 2]
