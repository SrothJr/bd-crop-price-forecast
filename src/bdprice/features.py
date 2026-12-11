"""Features for the global model, built from the wide price matrix (date × series).

Every feature at month t uses prices dated <= t only. A training row (t, h) has the target
log(price[t+h] / anchor[t]), so it may be used at origin O only if t + h <= O.
"""

import numpy as np
import pandas as pd

MAX_ANCHOR_AGE = 2
LAGS = (1, 2, 3, 6, 12)


def _stack(frame: pd.DataFrame, name: str) -> pd.Series:
    return frame.stack(future_stack=True).rename(name)


def feature_matrices(wide: pd.DataFrame, category: pd.Series) -> dict[str, pd.DataFrame]:
    """One date × series matrix per feature (and the anchor in log space)."""
    observed = wide.notna()
    logp = np.log(wide.ffill(limit=MAX_ANCHOR_AGE))  # anchor at t, at most 2 months old
    dlog = np.log(wide).diff()

    f: dict[str, pd.DataFrame] = {"log_anchor": logp}
    for k in LAGS:
        f[f"ret_{k}"] = logp - logp.shift(k)  # % change over the last k months
    f["vol_6"] = dlog.rolling(6, min_periods=3).std()
    f["dev_12"] = logp - np.log(wide.rolling(12, min_periods=3).mean())  # above/below its 12-month mean
    f["months_observed"] = observed.cumsum()
    last_obs = observed.mul(np.arange(len(wide))[:, None]).where(observed).ffill()
    f["anchor_age"] = np.arange(len(wide))[:, None] - last_obs

    # market-wide and category-wide momentum (cross-sectional medians of last month's change)
    f["all_ret_1"] = pd.DataFrame(
        np.repeat(f["ret_1"].median(axis=1).values[:, None], wide.shape[1], axis=1),
        index=wide.index, columns=wide.columns,
    )
    cat_med = f["ret_1"].T.groupby(category.reindex(wide.columns).values).median().T
    f["cat_ret_1"] = cat_med[category.reindex(wide.columns).values].set_axis(wide.columns, axis=1)
    return f


def build_rows(wide: pd.DataFrame, category: pd.Series, horizons, dates=None) -> pd.DataFrame:
    """Long table with one row per (date, series, h): features, and the target where known."""
    mats = feature_matrices(wide, category)
    base = pd.concat([_stack(m, k) for k, m in mats.items()], axis=1)
    base.index.names = ["date", "series"]
    logp = mats["log_anchor"]
    log_true = np.log(wide)  # targets must be real observations, not forward-filled

    out = []
    for h in horizons:
        part = base.copy()
        part["h"] = h
        part["target"] = _stack(log_true.shift(-h) - logp, "t")
        part["seasonal_prev_year"] = _stack(logp.shift(12 - h) - logp, "s")  # log(p[t+h-12] / p[t])
        out.append(part)
    rows = pd.concat(out).reset_index()
    rows = rows[rows["log_anchor"].notna()]
    if dates is not None:
        rows = rows[rows["date"].isin(dates)]
    rows["target_month"] = (rows["date"].dt.month - 1 + rows["h"]) % 12 + 1
    rows["category"] = pd.Categorical(rows["series"].map(category), categories=sorted(category.unique()))
    rows["item"] = pd.Categorical(rows["series"], categories=sorted(wide.columns))
    return rows
