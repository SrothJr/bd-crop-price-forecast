"""80% price ranges around the latest day's price: 1 time in 10 the price should end below, 1 in 10 above.

Every method works on residuals r = (change over the next h weeks) - late, i.e. how far the price moved
away from the latest day's price. Only residuals whose target week is already known at the origin are used.

- pooled:   one range for everything. Right on average, wrong for every item.
- by_group: separate quantiles per item group.
- scaled:   r divided by the series' own typical move, quantiles of that, multiplied back.
- gbm:      quantile gradient boosting on the same signals as the point model.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from bdprice.dam_weekly import HORIZONS, NATIONAL
from bdprice.weekly_backtest import origin_steps
from bdprice.weekly_models import SIGNALS, build_features, training_rows

LEVEL = 0.8
QUANTILES = ((1 - LEVEL) / 2, (1 + LEVEL) / 2)
PRIOR_WEEKS = 8  # the group's typical move counts as much as this many weeks of the series' own history
MIN_SCALE = 0.002  # 0.2%: a price that never moved yet can still move


def add_scale(f: pd.DataFrame) -> pd.DataFrame:
    """`scale` = typical weekly move as known that week: the series' own, pulled toward its group while it is short."""
    f = f.sort_values(["series", "week"])
    f["weeks_seen"] = f.groupby("series").cumcount() + 1
    national = f["division"] == NATIONAL
    group = f.groupby(["week", "group", national], dropna=False)["size"].transform("mean")
    mix = (f["weeks_seen"] * f["size"] + PRIOR_WEEKS * group) / (f["weeks_seen"] + PRIOR_WEEKS)
    return f.assign(scale=mix.clip(lower=MIN_SCALE))


def pooled(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    return np.tile(train["r"].quantile(list(QUANTILES)).to_numpy(), (len(test), 1))


def by_group(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    q = train.groupby("group")["r"].quantile(list(QUANTILES)).unstack()
    fallback = pd.DataFrame(pooled(train, test), index=test.index, columns=q.columns)
    return q.reindex(test["group"]).set_axis(test.index).fillna(fallback).to_numpy()


def scaled(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    q = (train["r"] / train["scale"]).quantile(list(QUANTILES)).to_numpy()
    return np.outer(test["scale"], q)


def gbm(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    cols = [*SIGNALS, "scale", "group", "price_type"]
    both = pd.concat([train[cols], test[cols]]).astype({"group": "category", "price_type": "category"})
    fit = [HistGradientBoostingRegressor(
        loss="quantile", quantile=q, learning_rate=0.05, max_iter=150, max_leaf_nodes=15, min_samples_leaf=100,
        early_stopping=False, categorical_features="from_dtype", random_state=0,
    ).fit(both.iloc[:len(train)], train["r"]).predict(both.iloc[len(train):]) for q in QUANTILES]
    return np.sort(np.column_stack(fit), axis=1)  # separately fitted quantiles can cross


METHODS = {"pooled": pooled, "by_group": by_group, "scaled": scaled, "gbm": gbm}


def ranges(hist: pd.DataFrame, now: pd.DataFrame, horizons, methods: dict) -> dict:
    """→ {(method, h): DataFrame(lo, hi)} as log changes from the origin week's median."""
    f = add_scale(build_features(hist))
    test = f[f["week"] == hist["week"].max()].set_index("series").loc[now.index]
    out = {}
    for h in horizons:
        train = training_rows(f, h)
        train["r"] = train["y"] - train["late"]
        for name, method in methods.items():
            res = pd.DataFrame(np.nan, index=now.index, columns=["lo", "hi"])
            for national in (False, True):  # averages over many more markets move less: calibrate apart
                tr, te = (x[(x["division"] == NATIONAL) == national] for x in (train, test))
                if len(tr) and len(te):
                    res.loc[te.index] = method(tr, te) + te[["late"]].to_numpy()
            out[name, h] = res
    return out


def backtest_ranges(panel, origins, last_target, methods=None, horizons=HORIZONS) -> pd.DataFrame:
    out = []
    for hist, now, base, truth in origin_steps(panel, origins, last_target, horizons):
        for (name, h), r in ranges(hist, now, truth, methods or METHODS).items():
            out.append(base.assign(model=name, h=h, lo=r["lo"], hi=r["hi"], true=truth[h]))
    res = pd.concat(out).reset_index().dropna(subset=["true"])
    return score(res)


def score(res: pd.DataFrame) -> pd.DataFrame:
    """`interval_score` = width + a penalty of 2/(1 - LEVEL) x the distance by which the truth was missed.

    Coverage alone can be gamed with very wide ranges; this score is lowest for ranges that are both
    honest and narrow. Like width, it is in log points.
    """
    below, above = (res["lo"] - res["true"]).clip(lower=0), (res["true"] - res["hi"]).clip(lower=0)
    tol = 1e-9  # prices that do not move sit exactly on a zero-width range
    return res.assign(covered=(below <= tol) & (above <= tol), too_low=above > tol, too_high=below > tol,
                      width=res["hi"] - res["lo"],
                      interval_score=res["hi"] - res["lo"] + 2 / (1 - LEVEL) * (below + above))
