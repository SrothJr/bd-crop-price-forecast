import numpy as np
import pandas as pd
import pytest

from bdprice.weekly_ranges import METHODS, backtest_ranges, by_group, pooled, scaled, score
from test_weekly_models import START, make_panel


def residuals(n=4000, seed=0):
    rng = np.random.default_rng(seed)
    calm, wild = rng.normal(0, 0.01, n), rng.normal(0, 0.10, n)
    return pd.DataFrame({"r": np.r_[calm, wild], "scale": np.repeat([0.01, 0.10], n),
                         "group": np.repeat(["rice", "chilli"], n)})


def test_pooled_is_right_on_average_but_wrong_for_each_group():
    train, test = residuals(seed=0), residuals(seed=1)

    def coverage(method):
        q = method(train, test)
        hit = (test["r"] >= q[:, 0]) & (test["r"] <= q[:, 1])
        return hit.mean(), hit.groupby(test["group"]).mean()

    total, each = coverage(pooled)
    assert total == pytest.approx(0.8, abs=0.02) and each["rice"] > 0.95 and each["chilli"] < 0.65
    for method in (by_group, scaled):
        assert coverage(method)[1].tolist() == pytest.approx([0.8, 0.8], abs=0.03)


def test_score_rewards_narrow_and_punishes_misses():
    res = score(pd.DataFrame({"lo": [0.0, 0.0, 0.0], "hi": [0.1, 0.2, 0.0], "true": [0.05, 0.3, 0.0]}))
    assert res["interval_score"].tolist() == pytest.approx([0.1, 0.2 + 10 * 0.1, 0.0])
    assert res["covered"].tolist() == [True, False, True]
    assert res["too_low"].tolist() == [False, True, False]


def test_ranges_are_ordered_and_never_see_the_future():
    origin, last = START + pd.Timedelta(weeks=20), START + pd.Timedelta(weeks=22)
    a, b = (backtest_ranges(make_panel(shock_after=s), [origin], last, horizons=(1, 2)) for s in (None, 20))
    assert set(a["model"]) == set(METHODS) and (a["lo"] <= a["hi"]).all()
    pd.testing.assert_frame_equal(a[["lo", "hi"]], b[["lo", "hi"]])
