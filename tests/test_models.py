import numpy as np
import pandas as pd
import pytest

from bdprice.ablations import ABLATIONS, FEATURE_GROUPS, REFERENCE
from bdprice.backtest import anchors, backtest
from bdprice.baselines import last_value
from bdprice.features import build_rows
from bdprice.models import FEATURES, GlobalGBM
from bdprice.panel import monthly_index


def make_wide(n_months=48, n_series=8, seed=0):
    rng = np.random.default_rng(seed)
    idx = monthly_index(pd.Timestamp("2022-01-15"), pd.Timestamp("2022-01-15") + pd.DateOffset(months=n_months - 1))
    data = {f"s{i}": 100 * np.exp(np.cumsum(rng.normal(0, 0.05, n_months))) for i in range(n_series)}
    return pd.DataFrame(data, index=idx)


CATEGORY = pd.Series({f"s{i}": "veg" if i % 2 else "oil" for i in range(8)})


def test_features_do_not_use_the_future():
    w = make_wide()
    cut = w.index[30]
    changed = w.copy()
    changed.loc[changed.index > cut] *= 3  # a huge future shock
    a = build_rows(w, CATEGORY, (1,)).set_index(["date", "series"])
    b = build_rows(changed, CATEGORY, (1,)).set_index(["date", "series"])
    cols = [c for c in a.columns if c not in ("target",)]
    past = a.index.get_level_values("date") <= cut
    pd.testing.assert_frame_equal(a.loc[past, cols], b.loc[past, cols])


def test_target_and_month():
    w = make_wide()
    rows = build_rows(w, CATEGORY, (2,))
    r = rows[(rows["series"] == "s0") & (rows["date"] == w.index[10])].iloc[0]
    assert r["target"] == pytest.approx(np.log(w["s0"].iloc[12] / w["s0"].iloc[10]))
    assert r["target_month"] == w.index[12].month


def test_model_trains_only_on_known_targets():
    w = make_wide()
    model = GlobalGBM(CATEGORY)
    hist = w.loc[: w.index[36]]
    model(hist, anchors(hist), (1, 2, 3))
    assert model.last_fit["n_train"] > 0
    # rows with date + h > origin would need prices after the origin: hist doesn't have them,
    # so their target is NaN and they can't be in training. Count what is allowed:
    rows = build_rows(hist, CATEGORY, (1, 2, 3))
    assert model.last_fit["n_train"] == rows["target"].notna().sum()


def test_model_learns_a_simple_signal():
    """Series that always rise 2%/month: the model should predict ≈ +2% per month ahead."""
    idx = monthly_index(pd.Timestamp("2022-01-15"), pd.Timestamp("2025-12-15"))
    w = pd.DataFrame({f"s{i}": 100 * np.exp(0.02 * np.arange(len(idx))) for i in range(8)}, index=idx)
    model = GlobalGBM(CATEGORY, params=dict(GlobalGBM(CATEGORY).params, min_samples_leaf=5))
    res = backtest(w, {"last_value": last_value, "gbm": model}, origins=list(idx[-6:-3]))
    gbm = res[res["model"] == "gbm"]
    assert (gbm["pred"] - gbm["true"]).abs().max() < 0.005


def _predict(w, **kw):
    return GlobalGBM(CATEGORY, **kw)(w, anchors(w), (1, 2, 3))


def test_shrink_scales_predictions():
    w = make_wide()
    pd.testing.assert_frame_equal(_predict(w, shrink=0.5), _predict(w) * 0.5)


def test_min_months_falls_back_to_last_value_for_short_items_only():
    w = make_wide()
    w.loc[w.index[:-5], "s0"] = np.nan  # s0 has 5 observed months
    full, gated = _predict(w), _predict(w, min_months=6)
    assert (gated.loc["s0"] == 0).all() and (full.loc["s0"] != 0).any()
    pd.testing.assert_frame_equal(gated.drop("s0"), full.drop("s0"))


def test_level_target_returns_log_changes():
    pred = _predict(make_wide(), target="level")
    assert pred.notna().all().all() and pred.abs().max().max() < 1  # a change, not a price near 100


def test_ablations_change_exactly_one_setting_and_cover_all_features():
    assert all(len(kw) == (name != REFERENCE) for name, (_, kw) in ABLATIONS.items())
    assert sorted(sum(FEATURE_GROUPS.values(), ["h"])) == sorted(FEATURES)
