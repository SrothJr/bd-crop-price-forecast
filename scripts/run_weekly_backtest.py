"""Run the frozen weekly backtest and save predictions + a summary.

    uv run python scripts/run_weekly_backtest.py                 # baselines, validation window
    uv run python scripts/run_weekly_backtest.py --run weekly_models --models   # + fitted models
    (add --split test only to confirm a final choice)

Writes experiments/<run>/predictions_<split>.parquet (git-ignored) and summary_<split>.md (committed).
"""

import argparse

import pandas as pd

from bdprice.backtest import paired_bootstrap, summarize
from bdprice.dam_weekly import HORIZONS, NATIONAL
from bdprice.data import PROCESSED_DIR, ROOT
from bdprice.weekly_backtest import BASELINES, MIN_MARKETS, SPLITS, backtest, split_window
from bdprice.weekly_models import MODELS


def mae_table(res: pd.DataFrame, by: list[str]) -> str:
    """Last value's error per horizon, in %: how hard each part of the data is."""
    ref = res[res["model"] == "last_value"]
    table = ref.pivot_table(index=by, columns="h", values="abs_err", aggfunc="mean", observed=True) * 100
    table.insert(0, "series", ref.groupby(by, observed=True)["series"].nunique())
    return table.round(2).to_markdown()


def paired_table(res: pd.DataFrame, models: list[str], reference: str) -> str:
    rows = []
    for m in models:
        if m == reference:
            continue
        for h in HORIZONS:
            r = paired_bootstrap(res[res["h"] == h], m, reference, block=h)
            rows.append({"model": m, "h": h, **{k: round(v, 2) if isinstance(v, float) else v for k, v in r.items()},
                         "n_blocks": round(r["n_origins"] / h, 1)})
    return pd.DataFrame(rows).to_markdown(index=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="weekly_baselines")
    ap.add_argument("--models", action="store_true", help="add the fitted models")
    ap.add_argument("--split", choices=list(SPLITS), default="val",
                    help="val (default) for design decisions, test only to confirm a final choice")
    args = ap.parse_args()

    panel = pd.read_parquet(PROCESSED_DIR / "dam_weekly.parquet")
    origins, last_target = split_window(panel, args.split)
    models = BASELINES | (MODELS if args.models else {})
    res = backtest(panel, models, origins, last_target)

    out = ROOT / "experiments" / args.run
    out.mkdir(parents=True, exist_ok=True)
    res.to_parquet(out / f"predictions_{args.split}.parquet", index=False)

    # The national rows average the same markets as the divisions: pooling both would count them twice.
    national = res[res["division"] == NATIONAL]
    div = res[res["division"] != NATIONAL]
    one = div[div["model"] == "last_value"]
    scored = one.groupby("h").agg(origins=("origin", "nunique"), forecasts=("true", "size"),
                                  scored=("true", lambda t: t.notna().mean())).round(3)
    div, national = div.dropna(subset=["true"]), national.dropna(subset=["true"])

    bins = pd.cut(div["n_markets"], [0, 4, 9, 1000], labels=["3-4", "5-9", "10+"])

    sections = [
        f"# Weekly backtest: {args.run} ({args.split} window)",
        f"Origins from {origins[0]:%Y-%m-%d}, targets up to {last_target:%Y-%m-%d}; "
        f"{div['series'].nunique()} division series, at least {MIN_MARKETS} markets at the origin and "
        f"{MIN_MARKETS} matched markets at the target.",
        "`mae_pct` ≈ mean absolute % error of the predicted change; `rel_mae` < 1 beats last value.",
        "## Divisions, by horizon (weeks)", summarize(div, by=["h"]).to_markdown(),
        "## Paired difference vs last value (% points, 95% CI from a block bootstrap; < 0 = better)",
        "`n_blocks` = origins / horizon ≈ independent periods. With this few, the CIs are too narrow. In a simulation "
        "with no real difference, the \"95%\" CI covered 0 in 92 / 86 / 78 / 51% of runs at h = 1 / 2 / 4 / 8 "
        "(validation window sizes). Base claims on h = 1–2; h = 4 is a hint and h = 8 is only descriptive.",
        paired_table(div, list(models), "last_value"),
        "## Paired difference vs latest day (the price a user already sees; < 0 = better)",
        paired_table(div, list(models), "latest_day"),
        "## Error (%) by item group and model, 1 week ahead",
        (div[div["h"] == 1].pivot_table(index="group", columns="model", values="abs_err") * 100).round(2).to_markdown(),
        "## How many forecasts could be scored", scored.to_markdown(),
        "## Last value error (%) by price type", mae_table(div, ["price_type"]),
        "## Last value error (%) by item group", mae_table(div, ["group"]),
        "## Last value error (%) by division", mae_table(div, ["division"]),
        "## Last value error (%) by markets at the origin", mae_table(div.assign(markets=bins), ["markets"]),
        "## National series, by horizon", summarize(national, by=["h"]).to_markdown(),
    ]
    text = "\n\n".join(sections) + "\n"
    (out / f"summary_{args.split}.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
