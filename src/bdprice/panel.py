"""Monthly panels built from cleaned rows.

The national panel holds one row per (commodity, unit, month) with the cross-market median price,
the number of markets behind it, and two as-of-safe coverage flags:

- ``is_thin``: the month lost almost all of its usual markets → the median is not trusted (blanked).
- ``low_coverage``: fewer than half the usual markets → usable for training, but not used as the
  forecast origin (this catches the still-filling latest months, the "ragged edge").
"""

import numpy as np
import pandas as pd

THIN_SHARE = 0.15  # < 15% of the typical market count → blank
THIN_ABS = 2  # or ≤ 2 markets where ≥ 5 is typical
LOW_SHARE = 0.5
TYPICAL_WINDOW = 12  # months of history that define "typical"


def monthly_index(start: pd.Timestamp, end: pd.Timestamp) -> pd.DatetimeIndex:
    """WFP dates every monthly price on the 15th."""
    return pd.date_range(start.replace(day=1), end, freq="MS") + pd.Timedelta(days=14)


def _one_series(g: pd.DataFrame) -> pd.DataFrame:
    g = g.set_index("date")
    g = g.reindex(monthly_index(g.index.min(), g.index.max()))
    g.index.name = "date"
    g["n_markets"] = g["n_markets"].fillna(0).astype(int)
    # "typical" uses only previous months (shift) → as-of safe
    typical = g["n_markets"].replace(0, np.nan).shift(1).rolling(TYPICAL_WINDOW, min_periods=1).median()
    g["typical_markets"] = typical
    has_data = g["n_markets"] > 0  # a month with no data is a gap, not a thin month
    g["is_thin"] = has_data & (
        (g["n_markets"] < THIN_SHARE * typical) | ((g["n_markets"] <= THIN_ABS) & (typical >= 5))
    )
    g["low_coverage"] = has_data & (g["n_markets"] < LOW_SHARE * typical)
    g.loc[g["is_thin"] | (g["n_markets"] == 0), "price"] = np.nan
    return g


def national_panel(clean: pd.DataFrame) -> pd.DataFrame:
    """Median price across markets per commodity/unit/month, on a gap-explicit monthly grid."""
    agg = (
        clean.groupby(["commodity", "unit", "category", "date"])
        .agg(price=("price", "median"), n_markets=("market", "nunique"))
        .reset_index()
    )
    out = (
        agg.groupby(["commodity", "unit", "category"], group_keys=True)[["date", "price", "n_markets"]]
        .apply(_one_series)
        .reset_index()
    )
    out["is_thin"] = out["is_thin"].astype(bool)
    out["low_coverage"] = out["low_coverage"].astype(bool)
    return out


def forecast_origin(panel: pd.DataFrame) -> pd.DataFrame:
    """Per series: the last month with a trusted price and normal coverage, and the history length."""
    ok = panel[panel["price"].notna() & ~panel["low_coverage"]]
    return ok.groupby(["commodity", "unit"]).agg(
        first_month=("date", "min"), origin=("date", "max"), months_observed=("price", "size")
    ).reset_index()


def series_scope(clean: pd.DataFrame, months: int = 12) -> pd.DataFrame:
    """Where each item is collected now (last `months` months).

    About 47 of the 2024+ items are only collected in the 4 Rohingya response-area markets, so their
    "national" median is really a Cox's Bazar camp-area price and must be labelled as such.
    """
    recent = clean[clean["date"] > clean["date"].max() - pd.DateOffset(months=months)]
    out = recent.groupby(["commodity", "unit"]).agg(
        recent_markets=("market", "nunique"),
        response_only=("market_type", lambda s: (s == "response_area").all()),
    )
    out["scope"] = out["response_only"].map({True: "response_area", False: "national"})
    return out.drop(columns="response_only").reset_index()


def implied_fx(clean: pd.DataFrame, start: str = "2010-01-01") -> pd.Series:
    """Monthly BDT per USD implied by WFP's price/usdprice.

    Before ~2010 WFP converted with a fixed 68.5 rate, so earlier values are not real exchange rates.
    """
    fx = clean.loc[clean["date"] >= start].groupby("date")["fx_implied"].median()
    return fx.rename("bdt_per_usd")
