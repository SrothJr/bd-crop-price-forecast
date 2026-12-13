import io
from datetime import date

import numpy as np
import pandas as pd
import pytest

from bdprice import tcb
from bdprice.drivers import PRIOR_SD, change, drop_typos, estimate
from bdprice.sources import range_coverage, wfp_monthly


def sheet(rows, header=("পণ্যের নাম", "মাপের একক", "অদ্যকার মূল্য(টাকায়)", None)):
    out = io.BytesIO()
    pd.DataFrame([["টিসিবি", None, None, None], header, [None, None, "সর্বনিম্ন", "সর্ব্বোচ্চ"], *rows]).to_excel(
        out, header=False, index=False)
    return out.getvalue()


def test_tcb_sheet():
    got = tcb.parse_sheet(sheet([["পিঁয়াজ (দেশী) ", "প্রতি কেজি", 50, 60], ["পিঁয়াজ (আমদানি)", "প্রতি কেজি", 0, 0],
                                 ["ডিম (ফার্ম)", "প্রতি হালি", 40, 48], ["চিনি", "প্রতি কেজি", 0, 0]]))
    assert got == {"831-kg": 55, "682-piece": 11}  # 0 = not reported; eggs are priced per 4
    with pytest.raises(ValueError):
        tcb.parse_sheet(sheet([], header=("পণ্যের নাম", "মাপের একক", "১ মাস পূর্বের মূল্য", None)))


def test_tcb_list_takes_the_last_sheet_of_each_week():
    row = '<tr><td><a href="https://objectstorage.x/{0}.{1}"></a></td><td data-column="publish_date"> <span>{0}-১২-২০২৬</span></td></tr>'
    page = row.format("১০", "xlsx") + row.format("০৯", "xlsx") + row.format("০৮", "pdf") + row.format("০৩", "xlsx")
    days = tcb.parse_list(page)
    assert [d for d, _ in days] == [date(2026, 12, 10), date(2026, 12, 9), date(2026, 12, 3)]
    weeks = tcb.one_per_week(days, date(2026, 12, 4))
    assert {w: d for w, (d, _) in weeks.items()} == {"2026-12-10": date(2026, 12, 10)}


def test_own_ranges_hold_about_80_percent():
    rng = np.random.default_rng(0)
    sizes = np.geomspace(0.005, 0.08, 20)
    walk = 100 * np.exp(np.cumsum(rng.normal(0, 1, (120, 20)) * sizes, axis=0))
    prices = pd.DataFrame(walk, index=pd.date_range("2025-01-02", periods=120, freq="7D").strftime("%Y-%m-%d"))
    for hits, n in range_coverage(prices, "2026-01-01").values():
        assert 0.7 < hits / n < 0.9


def test_wfp_needs_three_markets_and_a_current_price():
    def rows(admin, month, n):
        return [{"date": pd.Timestamp(month), "admin1": admin, "commodity": "Sugar", "unit": "KG", "price": 100.0,
                 "market_type": "district", "is_outlier": False}] * n

    df = pd.DataFrame(rows("Dhaka", "2026-08-15", 3) + rows("Dhaka", "2026-09-15", 3) + rows("Barisal", "2026-08-15", 3)
                      + rows("Khulna", "2026-09-15", 2))
    assert set(wfp_monthly(df)["759-kg"]["places"]) == {"Bangladesh", "Dhaka"}


def panel(beta, noise, seed=0, months=120):
    rng = np.random.default_rng(seed)
    idx = pd.period_range("2012-01", periods=months, freq="M")
    oil = pd.Series(rng.normal(0, 0.1, months), index=idx)
    season = 0.3 * np.sin(2 * np.pi * idx.month / 12)
    level = beta * oil.cumsum() + season + np.cumsum(rng.normal(0, noise, months))
    m = pd.DataFrame([{"item": 1, "price_type": "retail", "month": t, "market": str(k), "price": 50 * np.exp(level.iloc[i])}
                      for i, t in enumerate(idx) for k in range(8)])
    return m, pd.DataFrame({"oil": oil, "taka": rng.normal(0, 0.01, months), "oil_lag": oil.shift(1)})


def test_driver_effect_is_found_despite_seasons_and_stays_near_zero_in_noise():
    strong = estimate([panel(0.3, 0.005)[0]], panel(0.3, 0.005)[1], n_boot=100).query("driver == 'oil' and months == 1").iloc[0]
    assert strong["effect"] == pytest.approx(0.3, abs=0.06)
    noisy = estimate([panel(0, 0.3)[0]], panel(0, 0.3)[1], n_boot=100).query("driver == 'oil' and months == 1").iloc[0]
    assert abs(noisy["effect"]) < PRIOR_SD and 0.05 < noisy["effect_se"] <= PRIOR_SD  # unsure, and says so


def test_typos_are_dropped_and_changes_use_the_same_markets():
    t = pd.Period("2020-01", "M")
    m = pd.DataFrame([{"item": 1, "price_type": "retail", "month": t + i, "market": str(k), "price": 50.0 * (1 + i)}
                      for i in range(2) for k in range(9)])
    m.loc[0, "price"] = 5000.0
    m.loc[len(m)] = {"item": 1, "price_type": "retail", "month": t + 1, "market": "new", "price": 180.0}
    clean = drop_typos(m)
    assert len(clean) == len(m) - 1
    assert change(clean, 1).tolist() == pytest.approx([np.log(2)])
