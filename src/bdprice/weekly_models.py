"""Weekly forecasting models. Refit at every origin, one fit per horizon, on targets already known then.

All signals are same-market changes, so they do not move when markets join or leave:
- own_{k}:   this division's change over the last k weeks
- other_{k}: the same for all markets outside this division (leave-one-out, so own noise is not in it)
- ws_*:      the same two for the item's *wholesale* price: wholesale moves first, retail follows
- late:      latest day vs the week's median (see `weekly_backtest.latest_day`)
"""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge

from bdprice.dam_weekly import NATIONAL, PANEL_KEY
from bdprice.weekly_backtest import MIN_MARKETS, add_series

ITEM = PANEL_KEY[:3]
LAGS = (1, 2, 4)
OWN = [f"own_{k}" for k in LAGS] + ["late"]
OTHER = [f"other_{k}" for k in LAGS] + ["late_other"]
WHOLESALE = ["ws_own_1", "ws_other_1", "ws_late", "ws_late_other"]
SIGNALS = OWN + OTHER + WHOLESALE


def _leave_one_out(total_mean, total_n, own_mean, own_n):
    n = total_n - own_n
    return (total_n * total_mean - own_n * own_mean) / n.where(n > 0)


def build_features(hist: pd.DataFrame) -> pd.DataFrame:
    """One row per series and week; every value uses that week or earlier. Missing signals are 0 = no news."""
    hist = add_series(hist)
    value_cols = [f"chg_{k}w" for k in LAGS] + [f"n_chg_{k}w" for k in LAGS] + ["late", "n_markets"]
    nat = hist.loc[hist["division"] == NATIONAL, ["week", *ITEM, *value_cols]]
    f = hist.merge(nat, on=["week", *ITEM], suffixes=("", "_nat"), how="left", validate="many_to_one")
    for k in LAGS:
        own, n = f[f"chg_{k}w"].fillna(0.0), f[f"n_chg_{k}w"].fillna(0)
        f[f"own_{k}"] = own
        f[f"other_{k}"] = _leave_one_out(f[f"chg_{k}w_nat"].fillna(0.0), f[f"n_chg_{k}w_nat"].fillna(0), own, n)
    f["late_other"] = _leave_one_out(f["late_nat"], f["n_markets_nat"], f["late"], f["n_markets"])
    ws = f.loc[f["price_type"] == "wholesale", ["week", "commodity_id", "base_unit", "division",
                                                "own_1", "other_1", "late", "late_other"]]
    ws = ws.rename(columns={c: f"ws_{c}" for c in ("own_1", "other_1", "late", "late_other")})
    f = f.merge(ws, on=["week", "commodity_id", "base_unit", "division"], how="left", validate="many_to_one")
    f[SIGNALS] = f[SIGNALS].fillna(0.0)
    # typical weekly move of this series so far: separates sticky items from vegetables
    f = f.sort_values(["series", "week"])
    f["size"] = f["own_1"].abs().groupby(f["series"]).transform(lambda x: x.ewm(halflife=8).mean())
    return f


def training_rows(f: pd.DataFrame, h: int) -> pd.DataFrame:
    """Feature rows joined to the change over the *next* h weeks. Only weeks inside `f` can be a target."""
    target = f[["week", "series", f"chg_{h}w", f"n_chg_{h}w"]]
    target = target.assign(week=target["week"] - pd.Timedelta(weeks=h)).rename(columns={f"chg_{h}w": "y"})
    target = target.loc[target[f"n_chg_{h}w"] >= MIN_MARKETS, ["week", "series", "y"]]
    return f[f["n_markets"] >= MIN_MARKETS].merge(target, on=["week", "series"])


@dataclass
class WeeklyModel:
    kind: str = "linear"  # or "gbm"
    signals: list[str] = field(default_factory=lambda: list(SIGNALS))
    from_latest: bool = False  # learn the change from the latest day, so that "no news" = `latest_day`

    def __call__(self, hist: pd.DataFrame, now: pd.DataFrame, horizons) -> pd.DataFrame:
        f = build_features(hist)
        test = f[f["week"] == hist["week"].max()].set_index("series").loc[now.index]
        return pd.DataFrame({h: self._fit_predict(training_rows(f, h), test) for h in horizons}, index=now.index)

    def _fit_predict(self, train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
        # National rows are averages of the same markets with no "other divisions": own model for them.
        pred = pd.Series(0.0, index=test.index)
        for national in (False, True):
            tr, te = (x[(x["division"] == NATIONAL) == national] for x in (train, test))
            if len(tr) and len(te):
                if self.from_latest:
                    pred[te.index] = te["late"] + self._one(tr.assign(y=tr["y"] - tr["late"]), te)
                else:
                    pred[te.index] = self._one(tr, te)
        return pred.to_numpy()

    def _one(self, train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
        if self.kind == "linear":  # through the origin: no news → no change
            m = Ridge(alpha=1.0, fit_intercept=False)
            return m.fit(train[self.signals], train["y"]).predict(test[self.signals])
        cols = [*self.signals, "size", "group", "price_type"]
        both = pd.concat([train[cols], test[cols]]).astype({"group": "category", "price_type": "category"})
        m = HistGradientBoostingRegressor(
            loss="absolute_error", learning_rate=0.05, max_iter=150, max_leaf_nodes=15, min_samples_leaf=100,
            early_stopping=False, categorical_features="from_dtype", random_state=0)
        return m.fit(both.iloc[:len(train)], train["y"]).predict(both.iloc[len(train):])


MODELS = {
    "linear_own": WeeklyModel("linear", OWN),
    "linear_other": WeeklyModel("linear", OWN + OTHER),
    "linear_all": WeeklyModel("linear"),
    "gbm": WeeklyModel("gbm"),
    "gbm_latest": WeeklyModel("gbm", from_latest=True),
}
