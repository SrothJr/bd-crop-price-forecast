import pandas as pd
import pytest

from bdprice.clean import clean_prices
from bdprice.data import RAW_PRICES, load_raw
from bdprice.panel import forecast_origin, national_panel


def panel_from_counts(counts, price=50.0):
    """Clean-like rows where month i has counts[i] markets, all at `price`."""
    dates = pd.date_range("2024-01-15", periods=len(counts), freq="MS") + pd.Timedelta(days=14)
    recs = [
        {"date": d, "market": f"M{m}", "commodity": "Rice", "unit": "KG", "category": "cereals", "price": price}
        for d, n in zip(dates, counts)
        for m in range(n)
    ]
    return national_panel(pd.DataFrame(recs))


def test_thin_month_is_blanked():
    p = panel_from_counts([40] * 12 + [4] + [40] * 2)
    assert p["is_thin"].tolist() == [False] * 12 + [True, False, False]
    assert p["price"].isna().tolist() == [False] * 12 + [True, False, False]


def test_small_panel_rule():
    p = panel_from_counts([6] * 6 + [1] + [6])
    assert p.loc[6, "is_thin"]
    assert not p.loc[:5, "is_thin"].any()


def test_missing_months_become_explicit_gaps():
    """Jan and Mar observed, Feb missing → the panel has a Feb row with NaN price and 0 markets."""
    recs = pd.DataFrame({
        "date": pd.to_datetime(["2024-01-15", "2024-03-15"]), "market": "A", "commodity": "Rice",
        "unit": "KG", "category": "c", "price": [1.0, 2.0],
    })
    p = national_panel(recs)
    assert p["date"].dt.month.tolist() == [1, 2, 3]
    assert p["price"].isna().tolist() == [False, True, False]
    assert p.loc[1, "n_markets"] == 0


def test_ragged_edge_moves_origin_back():
    p = panel_from_counts([40] * 12 + [15])  # last month half-reported
    assert p["low_coverage"].iloc[-1] and not p["is_thin"].iloc[-1]
    assert forecast_origin(p)["origin"].iloc[0] == p["date"].iloc[-2]


def test_thin_flag_is_as_of_safe():
    a = panel_from_counts([40] * 12 + [4] + [40] * 3)
    b = panel_from_counts([40] * 12 + [4] + [1] * 3)
    pd.testing.assert_series_equal(a["is_thin"].iloc[:13], b["is_thin"].iloc[:13])


@pytest.mark.skipif(not RAW_PRICES.exists(), reason="raw data not downloaded")
def test_real_data_invariants():
    raw = load_raw()
    clean = clean_prices(raw)
    assert not clean.duplicated(["date", "market", "commodity", "unit"]).any()
    assert "Sirajganj Sadar" not in set(clean["market"])
    assert clean["price"].gt(0).all()
    panel = national_panel(clean)
    # the EDA's known broken months are blanked
    thin = panel[panel["is_thin"]]
    assert ((thin["commodity"] == "Oil (palm)") & (thin["date"] == "2025-11-15")).any()
    assert ((thin["commodity"] == "Rice (coarse)") & (thin["date"] == "2020-04-15")).any()
    # and the regular Jan–Apr rice dips are not
    rice = panel[(panel["commodity"] == "Rice (coarse)") & panel["date"].between("2022-01-01", "2023-04-30")]
    assert rice["price"].notna().sum() >= 15


def test_gap_month_is_not_thin():
    p = panel_from_counts([40] * 12 + [0] + [40])
    assert not p["is_thin"].any()
    assert pd.isna(p.loc[12, "price"])
