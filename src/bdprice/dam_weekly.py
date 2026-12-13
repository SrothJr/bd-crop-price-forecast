"""DAM daily market prices → weekly panel (week × item × division × price type).

Weeks run Friday → Thursday and are labelled by their Thursday, the last working day, so a week is
complete before a Friday forecast is made. All rules are as-of safe: a price is judged only against
prices of its own week.
"""

import numpy as np
import pandas as pd

WEEK = "W-THU"
OUTLIER_RATIO = 3.0  # drop prices > 3x or < 1/3 of the week's median across markets
MIN_PEERS = 5
MAX_SPREAD = 3.0  # a high more than 3x the low means one of the two is a typo
NATIONAL = "Bangladesh"
HORIZONS = (1, 2, 4, 8)  # weeks
FIRST_WEEK = pd.Timestamp("2025-06-19")  # before this only 2-3 markets reported
PANEL_KEY = ["commodity_id", "base_unit", "price_type", "division"]

# unit id → (base unit, how many base units it holds). Ids rather than names: names carry typos.
UNITS = {
    2: ("kg", 1), 18: ("kg", 1), 1: ("kg", 100), 15: ("kg", 50), 11: ("kg", 2), 12: ("kg", 12),
    10: ("kg", 0.01), 14: ("kg", 0.01166),
    3: ("litre", 1), 20: ("litre", 5), 13: ("litre", 100), 19: ("litre", 1000),
    4: ("piece", 1), 5: ("piece", 4), 6: ("piece", 48), 7: ("piece", 80), 8: ("piece", 100), 9: ("piece", 1000),
    17: ("leaf", 80), 16: ("leaf", 6400),
}
DIVISION_NAMES = {"Chattagram": "Chattogram", "Barisal": "Barishal"}


def to_long(days: pd.DataFrame) -> pd.DataFrame:
    """One row per date × market × item × price type, priced per kg / litre / piece."""
    parts = []
    for price_type, p, unit in (("retail", "r", "unit_retail"), ("wholesale", "w", "unit_wholesale")):
        ends = days[[f"{p}_lowestPrice", f"{p}_highestPrice"]].apply(pd.to_numeric)
        ends = ends.where(ends > 0)  # 0 means "not reported"
        part = days[["date", "division_id", "market_id", "commodity_id"]].copy()
        part["price_type"] = price_type
        part["base_unit"] = days[unit].map({k: v[0] for k, v in UNITS.items()})
        size = days[unit].map({k: v[1] for k, v in UNITS.items()})
        part["price"] = ends.mean(axis=1) / size  # the midpoint, or the one end that was reported
        part["spread"] = ends.max(axis=1) / ends.min(axis=1)  # max/min also handles swapped ends
        parts.append(part)
    out = pd.concat(parts, ignore_index=True)
    return out[out["price"].notna() & out["base_unit"].notna()].reset_index(drop=True)


def flag_bad(long: pd.DataFrame) -> pd.DataFrame:
    out = long.copy()
    out["week"] = out["date"].dt.to_period(WEEK).dt.end_time.dt.normalize()
    peers = out.groupby(["commodity_id", "base_unit", "price_type", "week"])
    ratio = out["price"] / peers["price"].transform("median")
    out["bad_spread"] = out["spread"] > MAX_SPREAD
    out["is_outlier"] = (peers["market_id"].transform("nunique") >= MIN_PEERS) & (
        (ratio > OUTLIER_RATIO) | (ratio < 1 / OUTLIER_RATIO)
    )
    return out


def market_weeks(long: pd.DataFrame) -> pd.DataFrame:
    """Median over the days of the week: holidays empty some days, so no single weekday is reliable."""
    good = long[~long["bad_spread"] & ~long["is_outlier"]].sort_values("date", kind="stable")
    key = ["week", "division_id", "market_id", "commodity_id", "base_unit", "price_type"]
    return good.groupby(key, as_index=False).agg(
        price=("price", "median"), last_price=("price", "last"), n_days=("price", "size"))


def same_market_change(mw: pd.DataFrame, by: list[str], weeks: int) -> pd.DataFrame:
    """Mean log change over the last `weeks` weeks, using only markets that reported at both ends.

    - Not the change of the median level: that also moves when a cheap or expensive market joins
      (the portal grew from ~60 to ~120 markets).
    - Mean, not median: 71% of market prices do not change in a week, so the median market is
      almost always 0 and the trend is lost.
    - Measured directly over `weeks`, not by adding up weekly changes, which drifts when markets skip weeks.

    Shifted back by `weeks`, this column is the forecasting target.
    """
    key = ["week", "market_id", *PANEL_KEY[:3]]
    past = mw[[*key, "price"]].assign(week=mw["week"] + pd.Timedelta(weeks=weeks))
    both = mw.merge(past, on=key, suffixes=("", "_past"))
    both["chg"] = np.log(both["price"] / both["price_past"])
    return both.groupby(["week", *by])["chg"].agg(**{f"chg_{weeks}w": "mean", f"n_chg_{weeks}w": "size"})


def weekly_panel(mw: pd.DataFrame, lookups: dict) -> pd.DataFrame:
    """Division rows plus a national row per week and item."""
    names = {d["value"]: d["text_en"].strip() for d in lookups["divisionList"]}
    mw = mw.assign(division=mw["division_id"].map(names).replace(DIVISION_NAMES))
    parts = []
    for frame in (mw, mw.assign(division=NATIONAL)):
        g = frame.groupby(["week", *PANEL_KEY]).agg(price=("price", "median"), n_markets=("market_id", "nunique"))
        g = g.join([same_market_change(frame, PANEL_KEY, h) for h in HORIZONS])
        # How far each market's latest day is from its own week median: news the week median lags behind.
        late = np.log(frame["last_price"] / frame["price"])
        g = g.join(frame.assign(late=late).groupby(["week", *PANEL_KEY])["late"].mean())
        parts.append(g.reset_index())
    out = pd.concat(parts, ignore_index=True)
    items = pd.DataFrame(lookups["commodityNameList"])
    groups = {g["value"]: g["text_en"].strip() for g in lookups["commodityGroupList"]}
    item = items.assign(
        item=items["text_en"].str.strip(), item_bn=items["text_bn"].str.strip(),
        group=items["commodity_group_id"].map(groups), commodity_id=items["value"],
    )[["commodity_id", "item", "item_bn", "group"]]
    out = out.merge(item, on="commodity_id", how="left", validate="many_to_one")
    return out.sort_values([*PANEL_KEY, "week"]).reset_index(drop=True)


def build(days: pd.DataFrame, lookups: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """→ (flagged daily rows, market weeks, weekly panel). The sparse start and an unfinished last week are left out."""
    long = flag_bad(to_long(days))
    long = long[long["week"].between(FIRST_WEEK, days["date"].max())]
    mw = market_weeks(long)
    return long, mw, weekly_panel(mw, lookups)
