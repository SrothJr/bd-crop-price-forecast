"""Baseline forecasters. Any model has to beat these to be worth shipping.

All return predicted log(price[O+h] / anchor) per series (rows) and horizon (columns).
"""

import numpy as np
import pandas as pd


def _frame(values: dict[int, pd.Series], anchor: pd.Series) -> pd.DataFrame:
    return pd.DataFrame(values).reindex(anchor.index)


def last_value(hist: pd.DataFrame, anchor: pd.Series, horizons) -> pd.DataFrame:
    """Prices stay where they are: predicted change 0."""
    return _frame({h: pd.Series(0.0, index=anchor.index) for h in horizons}, anchor)


def moving_average(window: int = 3):
    def f(hist: pd.DataFrame, anchor: pd.Series, horizons) -> pd.DataFrame:
        level = hist[anchor.index].tail(window).mean()
        change = np.log(level / anchor)
        return _frame({h: change for h in horizons}, anchor)

    f.__name__ = f"ma{window}"
    return f


def seasonal_naive(hist: pd.DataFrame, anchor: pd.Series, horizons) -> pd.DataFrame:
    """Price in the same month last year. Falls back to last value when that month is missing
    (all short-history items for the first year, and gaps)."""
    out = {}
    origin = hist.index[-1]
    for h in horizons:
        same_month_last_year = origin + pd.DateOffset(months=h - 12)
        if same_month_last_year in hist.index:
            past = hist.loc[same_month_last_year, anchor.index]
        else:
            past = pd.Series(np.nan, index=anchor.index)
        out[h] = np.log(past / anchor).fillna(0.0)
    return _frame(out, anchor)


def drift(window: int = 12):
    """Extend the average monthly log change of the last `window` months."""

    def f(hist: pd.DataFrame, anchor: pd.Series, horizons) -> pd.DataFrame:
        recent = np.log(hist[anchor.index].tail(window + 1))
        months = np.arange(len(recent))
        slopes = {}
        for s in anchor.index:
            y = recent[s]
            ok = y.notna()
            if ok.sum() < 4:
                slopes[s] = 0.0
                continue
            x, yv = months[ok.values], y[ok].values
            slopes[s] = (yv[-1] - yv[0]) / (x[-1] - x[0])
        slope = pd.Series(slopes)
        return _frame({h: slope * h for h in horizons}, anchor)

    f.__name__ = f"drift{window}"
    return f


BASELINES = {
    "last_value": last_value,
    "ma3": moving_average(3),
    "seasonal_naive": seasonal_naive,
    "drift12": drift(12),
}
