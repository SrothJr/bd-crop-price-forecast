import numpy as np
import pandas as pd
import pytest

from bdprice.backtest import (
    anchors, backtest, last_target, paired_bootstrap, shift_months, split_origins, summarize,
)
from bdprice.baselines import BASELINES, drift, last_value, seasonal_naive
from bdprice.panel import monthly_index


def wide_from(**series):
    n = max(len(v) for v in series.values())
    idx = monthly_index(pd.Timestamp("2024-01-15"), pd.Timestamp("2024-01-15") + pd.DateOffset(months=n - 1))
    return pd.DataFrame({k: pd.Series(v, index=idx[: len(v)], dtype=float) for k, v in series.items()}, index=idx)


def test_forecaster_never_sees_the_future():
    w = wide_from(a=list(range(1, 25)), b=[5.0] * 24)
    origins = list(w.index[12:20])

    def spy(hist, anchor, horizons):
        spy.max_seen.append(hist.index.max())
        return last_value(hist, anchor, horizons)

    spy.max_seen = []
    backtest(w, {"spy": spy}, origins=origins)
    assert spy.max_seen == origins


def test_target_is_log_change_from_anchor():
    w = wide_from(a=[100.0] * 13 + [110.0, 121.0, 133.1])
    res = backtest(w, {"lv": last_value}, origins=[w.index[12]], horizons=(1, 2))
    assert res["true"].tolist() == pytest.approx([np.log(1.1), np.log(1.21)])
    assert res["anchor"].unique().tolist() == [100.0]


def test_anchor_age_limit():
    hist = wide_from(fresh=[1.0] * 6, stale=[1.0, 1.0, np.nan, np.nan, np.nan, np.nan])
    assert anchors(hist, max_age=2).index.tolist() == ["fresh"]


def test_unscored_when_truth_missing():
    w = wide_from(a=[1.0] * 13 + [np.nan, 1.0])
    res = backtest(w, {"lv": last_value}, origins=[w.index[12]], horizons=(1, 2))
    assert res["h"].tolist() == [2]


def test_seasonal_naive_uses_same_month_last_year_and_falls_back():
    w = wide_from(a=[100.0, 50.0] + [100.0] * 11, short=[np.nan] * 10 + [80.0] * 3)
    pred = seasonal_naive(w, anchors(w), (1,))
    assert pred.loc["a", 1] == pytest.approx(np.log(50 / 100))  # Feb last year
    assert pred.loc["short", 1] == 0.0  # no history a year back → last value


def test_drift_extends_trend():
    w = wide_from(a=list(np.exp(np.arange(13) * 0.01)))
    assert drift(12)(w, anchors(w), (3,)).loc["a", 3] == pytest.approx(0.03)


def test_summarize_compares_identical_pairs():
    res = pd.DataFrame({
        "model": ["last_value", "last_value", "m", "m"], "series": ["a", "b", "a", "b"],
        "origin": pd.Timestamp("2025-01-15"), "h": 1, "anchor": 1.0,
        "pred": [0.0, 0.0, 0.05, np.nan], "true": [0.1, 0.5, 0.1, 0.5],
    })
    res["abs_err"] = (res["pred"] - res["true"]).abs()
    t = summarize(res, by=["h"])
    assert t["n"].tolist() == [1, 1]  # series b dropped: model m had no prediction for it
    assert t.loc[("m", 1), "rel_mae"] == pytest.approx(0.5)


def _random_walks(seed=1, n_series=10, n_months=40):
    rng = np.random.default_rng(seed)
    return wide_from(**{f"s{i}": list(100 * np.exp(np.cumsum(rng.normal(0, 0.03, n_months))))
                        for i in range(n_series)})


def test_bootstrap_same_model_is_zero():
    w = _random_walks()
    res = backtest(w, {"last_value": last_value}, origins=list(w.index[20:36]))
    out = paired_bootstrap(res, "last_value", "last_value")
    assert out["mean_diff_pct"] == 0 and out["ci_low"] == 0 == out["ci_high"]


def test_bootstrap_detects_clearly_worse_model():
    w = _random_walks()

    def always_up(hist, anchor, horizons):
        return pd.DataFrame({h: pd.Series(0.2, index=anchor.index) for h in horizons})

    res = backtest(w, {"last_value": last_value, "up": always_up}, origins=list(w.index[20:36]))
    out = paired_bootstrap(res, "up", "last_value")
    assert out["ci_low"] > 0  # "up" has larger errors, and the CI says so


def test_all_baselines_run_on_ragged_data():
    w = wide_from(a=[1.0, np.nan, 2.0] * 6, b=[np.nan] * 12 + [3.0] * 6)
    res = backtest(w, BASELINES, origins=list(w.index[13:16]))
    assert set(res["model"]) == set(BASELINES)
    assert res["pred"].notna().all()


def _full_grid(end):
    idx = monthly_index(pd.Timestamp("2024-01-15"), pd.Timestamp(end))
    return pd.DataFrame({"a": np.arange(1.0, len(idx) + 1)}, index=idx)


def test_split_windows_do_not_move_when_new_data_arrives():
    for split in ("val", "test"):
        assert split_origins(_full_grid("2026-09-15"), split) == split_origins(_full_grid("2027-09-15"), split)


def test_split_fails_loudly_when_data_is_missing():
    with pytest.raises(ValueError):
        split_origins(_full_grid("2026-01-15"), "test")


def test_validation_and_test_targets_never_overlap():
    w = _full_grid("2026-09-15")
    targets = {}
    for split in ("val", "test"):
        res = backtest(w, {"lv": last_value}, origins=split_origins(w, split), max_target=last_target(w, split))
        targets[split] = {shift_months(o, h) for o, h in zip(res["origin"], res["h"])}
    assert max(targets["val"]) < min(targets["test"])
