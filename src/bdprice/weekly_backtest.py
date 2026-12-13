"""Rolling-origin backtest for the weekly DAM panel: the fixed protocol every weekly model is scored with.

- Series: item × unit × price type × division (`dam_weekly.weekly_panel`).
- At each origin week O, a forecaster sees only panel rows with week <= O. The panel's rules are as-of
  safe and its `chg_*` columns look backwards, so slicing equals rebuilding the panel at O.
- Target for horizon h: mean log change from O to O+h over the markets that reported in both weeks,
  i.e. `chg_{h}w` read at week O+h.
- A series is forecast if >= MIN_MARKETS markets report at O (known at O), and scored if >= MIN_MARKETS
  markets report at both ends. With fewer, the "truth" is mostly the noise of one or two markets.

Results use the same columns as the monthly backtest, so `summarize` and `paired_bootstrap` are shared.
"""

from collections.abc import Callable, Iterator

import numpy as np
import pandas as pd

from bdprice.dam_weekly import HORIZONS, PANEL_KEY

MIN_MARKETS = 3

# Frozen windows: (first origin, last target week). Both ends are fixed dates, so neither window moves or
# grows when new data arrives. Validation targets stop at the first test origin (purging): a later
# target would let test-period prices influence design decisions.
SPLITS = {"val": ("2026-01-01", "2026-06-18"), "test": ("2026-06-18", "2026-12-10")}

# (panel rows up to the origin, the rows at the origin indexed by series, horizons)
# → DataFrame indexed by series, one column per horizon: predicted mean log change.
Forecaster = Callable[[pd.DataFrame, pd.DataFrame, tuple[int, ...]], pd.DataFrame]


def add_series(panel: pd.DataFrame) -> pd.DataFrame:
    """Ids, not names: two items may share a label."""
    parts = [panel[c].astype(str) for c in PANEL_KEY]
    return panel.assign(series=parts[0].str.cat(parts[1:], sep="|"))


def split_window(panel: pd.DataFrame, split: str) -> tuple[list[pd.Timestamp], pd.Timestamp]:
    """→ (origin weeks, last week that may be used as a target)."""
    first, last_target = map(pd.Timestamp, SPLITS[split])
    weeks = pd.date_range(first, last_target, freq="7D")
    missing = weeks.difference(pd.DatetimeIndex(panel["week"].unique()))
    if len(missing):
        raise ValueError(f"{split}: no data for {len(missing)} of {len(weeks)} weeks, first {missing[0]:%Y-%m-%d}")
    return list(weeks[:-1]), last_target


def origin_steps(panel, origins, last_target, horizons=HORIZONS, min_markets=MIN_MARKETS) -> Iterator[tuple]:
    """The protocol itself. Yields, per origin: (rows up to the origin, forecastable rows at the origin,
    descriptive columns for the results, {h: true change}) for the horizons whose target may be scored."""
    panel = add_series(panel)
    by_week = {week: rows.set_index("series") for week, rows in panel.groupby("week")}
    for origin in origins:
        now = by_week[origin]
        now = now[now["n_markets"] >= min_markets]
        truth = {}
        for h in horizons:
            target_week = origin + pd.Timedelta(weeks=h)
            if target_week <= last_target:
                then = by_week[target_week].reindex(now.index)
                truth[h] = then[f"chg_{h}w"].where(then[f"n_chg_{h}w"] >= min_markets)
        if truth:
            base = now[["item", "group", "price_type", "division", "n_markets"]].assign(
                origin=origin, anchor=now["price"])
            yield panel[panel["week"] <= origin], now, base, truth


def backtest(
    panel: pd.DataFrame,
    forecasters: dict[str, Forecaster],
    origins: list[pd.Timestamp],
    last_target: pd.Timestamp,
    horizons: tuple[int, ...] = HORIZONS,
    min_markets: int = MIN_MARKETS,
) -> pd.DataFrame:
    """One row per (model, series, origin, h). Pairs without a usable truth keep true = NaN, so that
    the share of forecasts that could be scored stays visible; metrics skip them."""
    out = []
    for hist, now, base, truth in origin_steps(panel, origins, last_target, horizons, min_markets):
        for name, forecast in forecasters.items():
            pred = forecast(hist, now, tuple(truth)).reindex(now.index)
            out += [base.assign(model=name, h=h, pred=pred[h], true=truth[h]) for h in truth]
    res = pd.concat(out).reset_index()
    res["abs_err"] = (res["pred"] - res["true"]).abs()
    return res


# ---------------------------------------------------------------------------- baselines
# Built from same-market changes only: the median price level also moves when a market joins or leaves.


def last_value(hist, now, horizons) -> pd.DataFrame:
    """Prices stay where they are."""
    return pd.DataFrame(0.0, index=now.index, columns=list(horizons))


def latest_day(hist, now, horizons) -> pd.DataFrame:
    """Prices stay where they were on the last reported day, not at the week's median.

    The fair reference for any model. Changes of weekly averages are autocorrelated even if daily prices
    are a random walk (Working 1960), so a model can beat `last_value` without knowing anything a user
    looking at today's price does not know.
    """
    return pd.DataFrame({h: now["late"] for h in horizons})


def momentum(hist, now, horizons) -> pd.DataFrame:
    """The change of the last h weeks repeats over the next h weeks."""
    return pd.DataFrame({h: now[f"chg_{h}w"].fillna(0.0) for h in horizons})


def reversal(hist, now, horizons) -> pd.DataFrame:
    """The change of the last h weeks is undone over the next h weeks."""
    return -momentum(hist, now, horizons)


def smooth(hist, now, horizons) -> pd.DataFrame:
    """Back to the average of the prices now and 1, 2 and 4 weeks ago (a composition-safe moving average)."""
    past = -now[["chg_1w", "chg_2w", "chg_4w"]]  # past price relative to now, in logs
    back = past.assign(now=0.0).mean(axis=1)  # skips lags with no matched market
    return pd.DataFrame({h: back for h in horizons})


BASELINES = {"last_value": last_value, "latest_day": latest_day, "momentum": momentum, "reversal": reversal,
             "smooth": smooth}
