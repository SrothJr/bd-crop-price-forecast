import numpy as np
import pandas as pd

from bdprice import fuel


def monthly(jump_item: int, other_item: int, jump: float, seed: int = 0) -> pd.DataFrame:
    """10 markets × 2008-2023, a strong season for both items, and a lasting jump for one item from Aug 2022."""
    rng = np.random.default_rng(seed)
    months = pd.period_range("2008-01", "2023-10", freq="M")
    season = 0.3 * np.sin(2 * np.pi * months.month / 12)
    rows = []
    for item in (jump_item, other_item):
        for mkt in range(10):
            level = season + rng.normal(0, 0.02, len(months))
            if item == jump_item:
                level = level + jump * (months >= pd.Period("2022-08", "M"))
            rows.append(pd.DataFrame({"item": item, "price_type": "retail", "month": months,
                                      "market": f"m{mkt}", "price": 50 * np.exp(level)}))
    return pd.concat(rows, ignore_index=True)


def test_seasonal_swing_is_not_counted_and_a_real_jump_is_found():
    t = fuel.event_table(monthly(jump_item=612, other_item=949, jump=0.10), hikes={"2022-08": {}})
    rice = t[(t["group"] == "rice") & (t["months"] == 1)].iloc[0]
    veg = t[(t["group"] == "vegetables") & (t["months"] == 1)].iloc[0]
    assert rice["excess"] > 0.08 and rice["higher"] == 0       # the jump, beyond season
    assert abs(veg["excess"]) < 0.03 and veg["higher"] > 0     # a ±30% season alone is not a hike
    v = fuel.verdicts(t)["retail"]
    assert v["rice"]["rose"] and not v["vegetables"]["rose"]


def test_windows_touching_another_fuel_change_are_not_clean_years():
    assert not fuel.clean(pd.Period("2011-08", "M"), 1)   # Sep 2011 hike inside
    assert fuel.clean(pd.Period("2019-07", "M"), 3)


def test_dashboard_groups():
    assert fuel.dashboard_group("Foodgrains", "Rice - Aman - Coarse") == "rice"
    assert fuel.dashboard_group("Foodgrains", "Flour (loose)") is None   # not studied: say so, don't borrow rice
    assert fuel.dashboard_group("Fish", "Hilsha (500-900) gm") is None
