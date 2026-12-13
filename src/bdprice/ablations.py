"""Ablation configs: each one is the reference GBM with exactly one change.

Changing one thing at a time is what makes a result readable: if two things change and the error
moves, you cannot tell which one did it.
"""

from bdprice.models import DEFAULT_PARAMS, FEATURES

REFERENCE = "reference"

FEATURE_GROUPS = {
    "own_momentum": ["ret_1", "ret_2", "ret_3", "ret_6", "ret_12", "dev_12"],
    "volatility": ["vol_6"],
    "market_momentum": ["all_ret_1", "cat_ret_1"],
    "season": ["seasonal_prev_year", "target_month"],
    "data_age": ["months_observed", "anchor_age"],
    "category": ["category"],
    "item_id": ["item"],
}


def without(*dropped: str) -> list[str]:
    return [f for f in FEATURES if f not in dropped]


# name → (group, keyword overrides for GlobalGBM)
ABLATIONS: dict[str, tuple[str, dict]] = {
    REFERENCE: ("reference", {}),
    "last_24_months": ("history window", {"history_months": 24}),
    "last_36_months": ("history window", {"history_months": 36}),
    "level_target": ("target", {"target": "level"}),
    **{f"drop_{g}": ("features", {"features": without(*cols)}) for g, cols in FEATURE_GROUPS.items()},
    **{f"shrink_{s}": ("shrink to no change", {"shrink": s}) for s in (0.25, 0.5, 0.75)},
    **{f"min_{n}_months": ("history gate", {"min_months": n}) for n in (6, 12, 24)},
    "smaller_trees": ("capacity", {"params": {**DEFAULT_PARAMS, "max_leaf_nodes": 6, "max_iter": 100}}),
}
