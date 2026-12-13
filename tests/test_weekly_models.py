import numpy as np
import pandas as pd
import pytest

from bdprice.dam_weekly import weekly_panel
from bdprice.weekly_backtest import backtest, last_value
from bdprice.weekly_models import MODELS, build_features, training_rows

LOOKUPS = {
    "divisionList": [{"value": 6, "text_en": "Dhaka"}, {"value": 1, "text_en": "Khulna"}],
    "commodityGroupList": [{"value": 43, "text_en": "Vegetable"}],
    "commodityNameList": [{"value": i, "text_en": f"Item {i}", "text_bn": "x", "commodity_group_id": 43}
                          for i in range(30)],
}
START = pd.Timestamp("2026-01-01")


def make_panel(weeks=30, seed=0, shock_after=None):
    """Khulna wholesale is a random walk; every other price copies it one week later."""
    rng = np.random.default_rng(seed)
    rows = []
    for item in range(30):
        lead = np.cumsum(rng.normal(0, 0.1, weeks + 1))
        if shock_after is not None:
            lead[shock_after + 2:] += 1.0
        for div, pt in ((1, "wholesale"), (1, "retail"), (6, "wholesale"), (6, "retail")):
            path = lead[1:] if (div, pt) == (1, "wholesale") else lead[:-1]
            for m in range(3):
                for w in range(weeks):
                    p = 100 * np.exp(path[w])
                    rows.append({"week": START + pd.Timedelta(weeks=w), "division_id": div, "market_id": 10 * div + m,
                                 "commodity_id": item, "base_unit": "kg", "price_type": pt, "price": p, "last_price": p})
    return weekly_panel(pd.DataFrame(rows), LOOKUPS)


def test_other_divisions_signal_leaves_out_the_own_division():
    f = build_features(make_panel(weeks=6))
    ws = f[f["price_type"] == "wholesale"].set_index(["week", "commodity_id", "division"])
    dhaka, khulna = ws.xs("Dhaka", level="division"), ws.xs("Khulna", level="division")
    np.testing.assert_allclose(dhaka["other_1"], khulna["own_1"], atol=1e-12)
    np.testing.assert_allclose(khulna["other_1"], dhaka["own_1"], atol=1e-12)


def test_training_targets_are_inside_the_history():
    f = build_features(make_panel(weeks=10))
    t = training_rows(f, 4)
    assert t["week"].max() == f["week"].max() - pd.Timedelta(weeks=4)


def test_models_find_the_lead_and_never_see_the_future():
    origin, last = START + pd.Timedelta(weeks=24), START + pd.Timedelta(weeks=25)
    models = {"last_value": last_value, **MODELS}
    a, b = (backtest(make_panel(shock_after=s), models, [origin], last, (1,)) for s in (None, 24))
    pd.testing.assert_series_equal(a["pred"], b["pred"])
    mae = a[(a["division"] == "Dhaka") & (a["price_type"] == "retail")].groupby("model")["abs_err"].mean()
    # not near 0: one set of coefficients is shared with series that have nothing to follow
    assert mae["linear_all"] < 0.5 * mae["last_value"]
    assert mae["gbm"] < 0.6 * mae["last_value"]
    assert mae["gbm_latest"] < 0.6 * mae["last_value"]
    assert mae["linear_own"] == pytest.approx(mae["last_value"], rel=0.3)  # own past holds no signal here
