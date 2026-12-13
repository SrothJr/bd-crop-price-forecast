"""The global gradient-boosting forecaster.

One model for all items and all horizons (h is a feature). It is refit from scratch at every
backtest origin on rows whose target is already known at that origin.
"""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from bdprice.features import build_rows

FEATURES = [
    "h", "ret_1", "ret_2", "ret_3", "ret_6", "ret_12", "vol_6", "dev_12", "months_observed",
    "anchor_age", "all_ret_1", "cat_ret_1", "seasonal_prev_year", "target_month", "category", "item",
]

# Fixed, conservative settings. NOT tuned on the backtest window: tuning on the test months
# would make the reported error optimistic. Any tuning must use earlier origins.
DEFAULT_PARAMS = dict(
    loss="absolute_error",  # the metric is MAE, and vegetables have heavy-tailed swings
    learning_rate=0.05,
    max_iter=300,
    max_leaf_nodes=15,
    min_samples_leaf=40,
    # l2_regularization stays 0: with absolute_error it stopped the trees from separating h=2 from h=3
    # even on training data (caught by tests/test_models.py::test_model_learns_a_simple_signal).
    l2_regularization=0.0,
    early_stopping=False,  # its random validation split would mix time periods
    categorical_features="from_dtype",
    random_state=0,
)


@dataclass
class GlobalGBM:
    category: pd.Series  # series id → category
    features: list[str] = field(default_factory=lambda: list(FEATURES))
    params: dict = field(default_factory=lambda: dict(DEFAULT_PARAMS))
    history_months: int | None = None  # ablation: train only on the last N months
    target: str = "log_change"  # ablation: "level" predicts the raw price in BDT instead
    min_months: int = 0  # items with fewer observed months get "no change" (last value) instead
    shrink: float = 1.0  # multiply predicted changes by this; 0 = last value, 1 = trust the model fully
    last_fit: dict = field(default_factory=dict, repr=False)

    def __post_init__(self):
        if self.target not in ("log_change", "level"):
            raise ValueError(f"unknown target {self.target!r}")

    def __call__(self, hist: pd.DataFrame, anchor: pd.Series, horizons) -> pd.DataFrame:
        origin = hist.index[-1]
        rows = build_rows(hist, self.category, horizons)
        # a row (t, h) is usable only if its target month t + h is already observed at the origin
        latest_t = rows["h"].map({h: origin - pd.DateOffset(months=h) for h in horizons})
        train = rows[(rows["date"] <= latest_t) & rows["target"].notna()]
        if self.history_months is not None:
            train = train[train["date"] > origin - pd.DateOffset(months=self.history_months)]
        y, features = train["target"], self.features
        if self.target == "level":  # a level model needs to know the current level
            y, features = np.exp(train["target"] + train["log_anchor"]), [*self.features, "log_anchor"]
        model = HistGradientBoostingRegressor(**self.params).fit(train[features], y)

        test = rows[(rows["date"] == origin) & rows["series"].isin(anchor.index)]
        raw = model.predict(test[features])
        if self.target == "level":
            raw = np.log(np.clip(raw, 0.01, None)) - test["log_anchor"].values
        raw = np.where(test["months_observed"] >= self.min_months, raw * self.shrink, 0.0)
        pred = pd.Series(raw, index=[test["series"], test["h"]])
        self.last_fit = {"origin": origin, "n_train": len(train), "model": model}
        return pred.unstack("h").reindex(anchor.index)
