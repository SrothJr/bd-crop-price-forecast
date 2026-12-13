import numpy as np
import pandas as pd
import pytest

from bdprice.backtest import paired_bootstrap
from bdprice.dam_weekly import weekly_panel
from bdprice.weekly_backtest import BASELINES, SPLITS, backtest, last_value, momentum, smooth, split_window

LOOKUPS = {
    "divisionList": [{"value": 6, "text_en": "Dhaka"}],
    "commodityGroupList": [{"value": 43, "text_en": "Vegetable"}],
    "commodityNameList": [{"value": 9, "text_en": "Onion", "text_bn": "পেঁয়াজ", "commodity_group_id": 43}],
}
START = pd.Timestamp("2026-01-01")


def week(i):
    return START + pd.Timedelta(weeks=i)


def panel_from(markets):
    """markets: {market id: list of weekly prices, None = not reported}."""
    rows = [{"week": week(i), "division_id": 6, "market_id": m, "commodity_id": 9, "base_unit": "kg",
             "price_type": "retail", "price": float(p), "last_price": float(p)}
            for m, prices in markets.items() for i, p in enumerate(prices) if p is not None]
    return weekly_panel(pd.DataFrame(rows), LOOKUPS)


def dhaka(res):
    return res[res["division"] == "Dhaka"].reset_index(drop=True)


def test_target_is_the_same_market_change_after_the_origin():
    p = panel_from({1: [100, 100, 110], 2: [50, 50, 50], 3: [80, 80, 80], 4: [None, None, 500]})
    res = dhaka(backtest(p, {"lv": last_value}, [week(1)], week(2), horizons=(1,)))
    assert res["true"].tolist() == pytest.approx([np.log(1.1) / 3])  # the joining market 4 is ignored
    assert res["anchor"].tolist() == [80]


def test_min_markets_at_the_origin_and_at_the_target():
    thin_origin = panel_from({1: [10, 10], 2: [10, 10]})
    res = backtest(panel_from({1: [10, 10], 2: [10, 10], 3: [10, None]}), {"lv": last_value}, [week(0)], week(1), (1,))
    assert res["true"].isna().all() and len(res)  # forecast, but not scorable
    assert backtest(thin_origin, {"lv": last_value}, [week(0)], week(1), (1,)).empty


def test_forecasters_cannot_see_the_future():
    prices = {m: list(np.random.default_rng(m).uniform(90, 110, 20)) for m in range(4)}
    shocked = {m: v[:11] + [x * 2 for x in v[11:]] for m, v in prices.items()}
    seen = []

    def spy(hist, now, horizons):
        seen.append(hist["week"].max())
        return last_value(hist, now, horizons)

    runs = [backtest(panel_from(x), BASELINES | {"spy": spy}, [week(10)], week(19)) for x in (prices, shocked)]
    pd.testing.assert_series_equal(runs[0]["pred"], runs[1]["pred"])
    assert set(seen) == {week(10)}


def test_baselines_on_a_steady_rise():
    p = panel_from({m: list(100 * np.exp(0.01 * np.arange(10))) for m in (1, 2, 3)})
    res = dhaka(backtest(p, {"mom": momentum, "smooth": smooth}, [week(8)], week(9), horizons=(1,)))
    pred = res.set_index("model")["pred"]
    assert pred["mom"] == pytest.approx(0.01)
    assert pred["smooth"] == pytest.approx(-(0 + 0.01 + 0.02 + 0.04) / 4)


def test_targets_are_purged_and_windows_do_not_overlap():
    p = panel_from({m: [100.0] * 50 for m in (1, 2, 3)})
    targets = {}
    for split in SPLITS:
        origins, last = split_window(p, split)
        res = backtest(p, {"lv": last_value}, origins, last)
        targets[split] = res["origin"] + pd.to_timedelta(res["h"] * 7, unit="D")
        assert targets[split].max() == last
    assert targets["val"].max() < targets["test"].min()


def test_split_fails_loudly_when_weeks_are_missing():
    with pytest.raises(ValueError):
        split_window(panel_from({m: [100.0] * 30 for m in (1, 2, 3)}), "test")


def test_block_bootstrap_is_wider_for_overlapping_errors():
    steps = np.random.default_rng(0).normal(size=67)
    overlapping = np.convolve(steps, np.ones(8) / 8, mode="valid")  # 60 origins sharing 7 of 8 weeks
    base = pd.DataFrame({"series": "a", "origin": [week(i) for i in range(60)], "h": 8})
    res = pd.concat([base.assign(model="m", abs_err=overlapping), base.assign(model="ref", abs_err=0.0)])
    width = {b: (r := paired_bootstrap(res, "m", "ref", block=b))["ci_high"] - r["ci_low"] for b in (1, 8)}
    assert width[8] > 1.5 * width[1]
