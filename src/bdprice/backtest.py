"""Rolling-origin backtest: the fixed evaluation protocol every model is scored with.

Protocol (frozen before modelling, see PLAN.md):
- Series: national monthly median per item (`national_panel`), wide format, one column per item.
- At each origin month O, a forecaster sees only rows dated <= O.
  The panel's quality rules are as-of safe, so slicing the full panel is equivalent to rebuilding it at O.
- Anchor = the last observed price at or before O (at most `MAX_ANCHOR_AGE` months old).
- Target for horizon h = log(price[O+h] / anchor): the % change from the last known price.
- Forecasters return predicted log changes; errors are compared on identical (series, origin, h) pairs.
"""

from collections.abc import Callable

import numpy as np
import pandas as pd

from bdprice.panel import monthly_index

HORIZONS = (1, 2, 3)
N_ORIGINS = 12
MAX_ANCHOR_AGE = 2  # months
LONG_HISTORY = 60  # months observed as of the origin → "long" history group

# Frozen evaluation windows (first origin, last origin). Fixed dates, not "the last 12 months":
# a sliding window would silently move the test set every time new data is downloaded.
# Make every design decision on "val"; use "test" only to confirm a final choice.
SPLITS = {"val": ("2025-01", "2025-06"), "test": ("2025-07", "2026-06")}

# A forecaster gets (history up to the origin, anchor prices, horizons) and returns
# a DataFrame indexed by series with one column per horizon: predicted log(price[O+h] / anchor).
Forecaster = Callable[[pd.DataFrame, pd.Series, tuple[int, ...]], pd.DataFrame]


def series_id(commodity: pd.Series, unit: pd.Series) -> pd.Series:
    return commodity + " [" + unit + "]"


def to_wide(panel: pd.DataFrame) -> pd.DataFrame:
    """National panel → date × series price matrix on a full monthly grid."""
    wide = panel.assign(series=series_id(panel["commodity"], panel["unit"])).pivot(
        index="date", columns="series", values="price"
    )
    return wide.reindex(monthly_index(wide.index.min(), wide.index.max()))


def shift_months(date: pd.Timestamp, months: int) -> pd.Timestamp:
    return date + pd.DateOffset(months=months)


def anchors(hist: pd.DataFrame, max_age: int = MAX_ANCHOR_AGE) -> pd.Series:
    """Last observed price per series, if it is recent enough to forecast from."""
    recent = hist.tail(max_age + 1)
    last = recent.ffill().iloc[-1]
    return last.dropna()


def default_origins(wide: pd.DataFrame, n: int = N_ORIGINS) -> list[pd.Timestamp]:
    """The `n` months before the last month in which most series are observed.

    The very latest months are only partly reported (the ragged edge), so the evaluation
    ends at the last month where at least a quarter of the recently active series have a price.
    (A quarter, not a half: the 47 response-area items can pause while the ~20 national ones continue.)
    """
    active = wide.notna().rolling(6, min_periods=1).max().astype(bool)
    share = wide.notna().sum(axis=1) / active.sum(axis=1).clip(lower=1)
    last_good = share[share >= 0.25].index.max()
    return list(wide.loc[:last_good].index[-n - 1 : -1])


def split_origins(wide: pd.DataFrame, split: str) -> list[pd.Timestamp]:
    """The frozen origin months of a split."""
    first, last = SPLITS[split]
    origins = list(wide.loc[first:last].index)
    expected = len(pd.period_range(first, last, freq="M"))
    if len(origins) != expected:
        raise ValueError(f"{split}: data covers {len(origins)} of {expected} origin months")
    return origins


def last_target(wide: pd.DataFrame, split: str) -> pd.Timestamp | None:
    """Latest month a split may be scored on (None = no limit).

    Validation origins near the boundary look up to 3 months ahead, into the test period. Scoring
    them there would let test outcomes influence design decisions, so those rows are purged:
    validation targets stop at the first test origin, and test targets start one month after it.
    """
    return split_origins(wide, "test")[0] if split == "val" else None


def backtest(
    wide: pd.DataFrame,
    forecasters: dict[str, Forecaster],
    origins: list[pd.Timestamp] | None = None,
    horizons: tuple[int, ...] = HORIZONS,
    max_target: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Run every forecaster at every origin. Returns one row per (model, series, origin, h).

    Rows whose target month is after `max_target` are not scored (see `last_target`).
    """
    origins = origins or default_origins(wide)
    rows = []
    for origin in origins:
        hist = wide.loc[:origin]
        anchor = anchors(hist)
        n_obs = hist[anchor.index].notna().sum()
        truth = {
            h: np.log(wide.reindex([shift_months(origin, h)]).iloc[0][anchor.index] / anchor) for h in horizons
        }
        for name, f in forecasters.items():
            pred = f(hist, anchor, horizons)
            for h in horizons:
                if max_target is not None and shift_months(origin, h) > max_target:
                    continue
                rows.append(pd.DataFrame({
                    "model": name, "series": anchor.index, "origin": origin, "h": h,
                    "anchor": anchor.values, "months_observed": n_obs.values,
                    "pred": pred.reindex(anchor.index)[h].values, "true": truth[h].values,
                }))
    out = pd.concat(rows, ignore_index=True)
    out = out[out["true"].notna()].reset_index(drop=True)  # no truth → not scored
    out["history"] = np.where(out["months_observed"] >= LONG_HISTORY, "long", "short")
    out["abs_err"] = (out["pred"] - out["true"]).abs()
    return out


# ---------------------------------------------------------------------------- metrics


def _smape(pred_price: pd.Series, true_price: pd.Series) -> pd.Series:
    return 2 * (pred_price - true_price).abs() / (pred_price.abs() + true_price.abs())


def summarize(res: pd.DataFrame, by: list[str], reference: str = "last_value") -> pd.DataFrame:
    """Error table. Only pairs that every model predicted are used, so the comparison is fair.

    - mae_pct: mean |log error| x 100 ≈ mean absolute % error of the change
    - smape_pct: symmetric % error on price levels
    - rel_mae: MAE / MAE of `reference` on the same pairs (< 1 = beats the reference)
    """
    res = res.dropna(subset=["pred"])
    key = ["series", "origin", "h"]
    n_models = res["model"].nunique()
    common = res.groupby(key)["model"].transform("nunique") == n_models
    res = res[common].copy()
    res["smape"] = _smape(res["anchor"] * np.exp(res["pred"]), res["anchor"] * np.exp(res["true"]))

    grp = res.groupby(["model"] + by)
    table = grp.agg(n=("abs_err", "size"), mae=("abs_err", "mean"), smape=("smape", "mean"))
    ref = table.xs(reference, level="model")["mae"]
    table["rel_mae"] = table["mae"] / ref.reindex(table.index.droplevel("model")).values
    table["mae_pct"] = table.pop("mae") * 100
    table["smape_pct"] = table.pop("smape") * 100
    return table.round({"mae_pct": 2, "smape_pct": 2, "rel_mae": 3})


def paired_bootstrap(
    res: pd.DataFrame, a: str, b: str, n_boot: int = 2000, seed: int = 0, block: int = 1
) -> dict[str, float]:
    """Mean of |err_a| - |err_b| (in % points) with a 95% CI, resampling *origins*.

    Errors of different items in the same month are correlated (one shock moves many prices),
    so the independent unit is the origin month, not the row.

    `block` > 1 resamples runs of that many neighbouring origins (circular block bootstrap). Needed
    when forecasts overlap: weekly origins with an 8-week horizon share 7 of their 8 weeks.
    """
    key = ["series", "origin", "h"]
    pa = res[res["model"] == a].set_index(key)["abs_err"]
    pb = res[res["model"] == b].set_index(key)["abs_err"]
    diff = (pa - pb).dropna() * 100
    per_origin = diff.groupby(level="origin").agg(["sum", "size"])
    rng = np.random.default_rng(seed)
    n = len(per_origin)
    starts = rng.integers(0, n, size=(n_boot, -(-n // block)))
    idx = ((starts[..., None] + np.arange(block)) % n).reshape(n_boot, -1)[:, :n]
    sums, sizes = per_origin["sum"].values[idx].sum(1), per_origin["size"].values[idx].sum(1)
    boot = sums / sizes
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"mean_diff_pct": diff.mean(), "ci_low": lo, "ci_high": hi, "n_pairs": len(diff),
            "n_origins": len(per_origin)}
