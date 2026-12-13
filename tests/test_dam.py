from datetime import date

import numpy as np
import pandas as pd
import pytest

from bdprice import dam
from bdprice.dam_weekly import NATIONAL, build, flag_bad, to_long

LOOKUPS = {
    "divisionList": [{"value": 1, "text_en": "Chattagram"}, {"value": 6, "text_en": "Dhaka"}],
    "commodityGroupList": [{"value": 43, "text_en": "Vegetable"}],
    "commodityNameList": [{"value": 9, "text_en": "Onion ", "text_bn": "পেঁয়াজ", "commodity_group_id": 43}],
}


def row(day="2026-01-01", market=1, division=6, r=(100, 120), w=(9000, 9000), ur=2, uw=1, item=9):
    return {"date": pd.Timestamp(day), "division_id": division, "market_id": market, "commodity_id": item,
            "unit_retail": ur, "unit_wholesale": uw, "r_lowestPrice": str(r[0]), "r_highestPrice": str(r[1]),
            "w_lowestPrice": str(w[0]), "w_highestPrice": str(w[1])}


def prices(long, price_type):
    return long.loc[long["price_type"] == price_type, "price"].tolist()


def test_units_are_converted_to_one_base_unit():
    long = to_long(pd.DataFrame([row()]))
    assert prices(long, "retail") == [110] and prices(long, "wholesale") == [90]  # quintal → kg


def test_zero_means_not_reported():
    long = to_long(pd.DataFrame([row(r=(0, 120), w=(0, 0))]))
    assert prices(long, "retail") == [120] and prices(long, "wholesale") == []


def test_swapped_ends_are_fine_but_typos_are_flagged():
    long = flag_bad(to_long(pd.DataFrame([row(r=(120, 100)), row(market=2, r=(10, 120))])))
    assert long.loc[long["price_type"] == "retail", "bad_spread"].tolist() == [False, True]


def test_unit_mixups_are_flagged_as_outliers():
    rows = [row(market=m) for m in range(6)] + [row(market=7, w=(90, 90))]  # per kg typed as per quintal
    long = flag_bad(to_long(pd.DataFrame(rows)))
    assert long.loc[long["is_outlier"], ["market_id", "price_type"]].values.tolist() == [[7, "wholesale"]]


def test_weeks_end_on_thursday_and_unfinished_week_is_dropped():
    days = pd.DataFrame([row("2026-01-01"), row("2026-01-02"), row("2026-01-05")])  # Thu | Fri, Mon
    _, _, panel = build(days, LOOKUPS)
    assert panel["week"].unique().tolist() == [pd.Timestamp("2026-01-01")]


def test_change_ignores_a_market_that_joins():
    days = [row("2026-01-01", market=1), row("2026-01-08", market=1), row("2026-01-08", market=2, r=(200, 200))]
    _, _, panel = build(pd.DataFrame(days), LOOKUPS)
    p = panel[(panel["division"] == "Dhaka") & (panel["price_type"] == "retail")].set_index("week")
    assert p["price"].tolist() == [110, 155]  # the level median jumps
    assert p["chg_1w"].iloc[1] == 0  # no market actually changed its price
    assert p["n_chg_1w"].iloc[1] == 1


def test_late_is_the_last_day_against_the_week_median():
    days = [row(f"2026-01-{d:02d}", r=(p, p)) for d, p in ((4, 100), (5, 100), (8, 120), (6, 100))]
    _, _, panel = build(pd.DataFrame(days), LOOKUPS)
    late = panel.loc[(panel["division"] == "Dhaka") & (panel["price_type"] == "retail"), "late"]
    assert late.tolist() == pytest.approx([np.log(1.2)])


def test_change_is_the_mean_and_spans_a_skipped_week():
    days = [row("2026-01-01", market=m, r=(100, 100)) for m in (1, 2, 3)]
    days += [row("2026-01-08", market=1, r=(100, 100))]  # 2 and 3 skip this week
    days += [row("2026-01-15", market=m, r=(p, p)) for m, p in ((1, 100), (2, 100), (3, 130))]
    _, _, panel = build(pd.DataFrame(days), LOOKUPS)
    p = panel[(panel["division"] == "Dhaka") & (panel["price_type"] == "retail")].set_index("week")
    assert p["chg_2w"].iloc[-1] == pytest.approx(np.log(1.3) / 3)  # the median would say 0


def test_changing_the_future_does_not_change_past_weeks():
    rng = np.random.default_rng(0)
    days = pd.DataFrame([row(str(d.date()), market=m, r=(p := rng.uniform(90, 110), p))
                         for d in pd.date_range("2026-01-02", "2026-02-05") for m in range(6)])
    future = days["date"] > "2026-01-15"
    shocked = days.copy()
    shocked.loc[future, ["r_lowestPrice", "r_highestPrice"]] = "5000"
    a, b = (build(x, LOOKUPS)[2] for x in (days, shocked))
    past = a["week"] <= "2026-01-15"
    pd.testing.assert_frame_equal(a[past], b[past])


def test_panel_has_national_rows_and_names():
    _, _, panel = build(pd.DataFrame([row(), row(market=2, division=1)]), LOOKUPS)
    assert set(panel["division"]) == {NATIONAL, "Dhaka", "Chattogram"}
    assert panel["item"].unique().tolist() == ["Onion"]
    assert panel.loc[panel["division"] == NATIONAL, "n_markets"].unique().tolist() == [2]


def test_only_reference_tables_are_kept():
    data = {k: [{"value": 1}] for k in dam.LOOKUP_TABLES} | {"ginnerGrowerList": [{"mobile_no": "x"}]}
    assert set(dam.keep_reference_tables(data)) == set(dam.LOOKUP_TABLES)


def test_no_data_is_empty_but_a_changed_format_is_an_error():
    assert dam.parse_day({"success": False, "message": "data Not found!"}) == []
    for payload in ({"success": True, "data": [{"new": 1}]}, {"success": False, "message": "Server error"}):
        with pytest.raises(ValueError):
            dam.parse_day(payload)


def test_days_round_trip(tmp_path):
    dam.save_day([row() | {"date": None}], date(2026, 1, 1), tmp_path)
    dam.save_day([], date(2026, 1, 2), tmp_path)
    assert dam.load_days(tmp_path)["date"].tolist() == [pd.Timestamp("2026-01-01")]
