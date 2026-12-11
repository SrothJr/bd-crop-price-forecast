import pandas as pd
import pytest

from bdprice.clean import flag_outliers, flag_stale, market_type, normalise_names


def rows(prices, market="A", commodity="Rice", start="2024-01-15"):
    dates = pd.date_range(start, periods=len(prices), freq="MS") + pd.Timedelta(days=14)
    return pd.DataFrame({"date": dates, "market": market, "commodity": commodity, "unit": "KG", "price": prices})


def test_market_type():
    assert market_type("Dhaka Division") == "division"
    assert market_type("Ukhia Market") == "response_area"
    assert market_type("Dhaka") == "dhaka_legacy"
    assert market_type("Bogra Sadar") == "district"


def test_normalise_merges_rename_and_restores_id():
    df = pd.DataFrame({
        "market": ["Sirajgonj Sadar", "Sirajganj Sadar"], "market_id": [4075, 12313],
        "commodity": ['Fish (dry, belt 10-12)"', "Rice"], "unit": ["KG", "KG"],
        "admin1": ["Rajshahi"] * 2, "admin2": ["Sirajganj"] * 2,
    })
    out = normalise_names(df)
    assert out["market"].tolist() == ["Sirajgonj Sadar", "Sirajgonj Sadar"]
    assert out["market_id"].tolist() == [4075, 4075]
    assert out["commodity"].iloc[0] == "Fish (dry, belt 10-12)"


def test_outlier_needs_enough_peers():
    month = pd.concat([rows([100.0], market=m) for m in "ABC"] + [rows([500.0], market="E")], ignore_index=True)
    assert not flag_outliers(month)["is_outlier"].any()  # 4 markets: too few to judge
    month = pd.concat([month, rows([100.0], market="F")], ignore_index=True)  # 5 markets
    flagged = flag_outliers(month)
    assert flagged.loc[flagged["market"] == "E", "is_outlier"].all()
    assert flagged["is_outlier"].sum() == 1


def test_outlier_low_side():
    month = pd.concat([rows([100.0], market=m) for m in "ABCDE"] + [rows([20.0], market="F")])
    assert flag_outliers(month).loc[lambda d: d["market"] == "F", "is_outlier"].all()


def test_stale_flags_from_sixth_repeat():
    out = flag_stale(rows([10, 20, 20, 20, 20, 20, 20, 20, 30.0]))
    assert out["run_position"].tolist() == [1, 1, 2, 3, 4, 5, 6, 7, 1]
    assert out["is_stale"].tolist() == [False] * 6 + [True, True, False]


def test_stale_runs_do_not_cross_series():
    df = pd.concat([rows([5.0] * 4, market="A"), rows([5.0] * 4, market="B")])
    assert flag_stale(df)["run_position"].max() == 4


@pytest.mark.parametrize("future", [[20.0] * 5, [99.0] * 5])
def test_stale_is_as_of_safe(future):
    """Changing future values must not change past flags."""
    past = [10.0, 20, 20, 20, 20, 20, 20]
    out = flag_stale(rows(past + future))
    assert out["is_stale"].iloc[: len(past)].tolist() == [False] * 6 + [True]
