"""Run the frozen backtest for a set of forecasters and save predictions + summary tables.

    uv run python scripts/run_backtest.py                                # baselines, validation window
    uv run python scripts/run_backtest.py --run gbm --gbm                # + global GBM, validation window
    uv run python scripts/run_backtest.py --run gbm --gbm --split test   # final confirmation only

Writes experiments/<run>/predictions_<split>.parquet (git-ignored) and summary_<split>.md (committed).
"""

import argparse

import pandas as pd

from bdprice.backtest import (
    SPLITS, backtest, last_target, paired_bootstrap, split_origins, summarize, to_wide,
)
from bdprice.baselines import BASELINES
from bdprice.data import PROCESSED_DIR, ROOT
from bdprice.models import GlobalGBM


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="baselines")
    ap.add_argument("--gbm", action="store_true", help="add the global gradient-boosting model")
    ap.add_argument("--split", choices=list(SPLITS), default="val",
                    help="val (default) for design decisions, test only to confirm a final choice")
    args = ap.parse_args()

    panel = pd.read_parquet(PROCESSED_DIR / "national_monthly.parquet")
    scope = pd.read_csv(PROCESSED_DIR / "series_summary.csv")
    scope["series"] = scope["commodity"] + " [" + scope["unit"] + "]"

    wide = to_wide(panel)
    origins = split_origins(wide, args.split)
    max_target = last_target(wide, args.split)
    models = dict(BASELINES)
    if args.gbm:
        category = panel.assign(series=panel["commodity"] + " [" + panel["unit"] + "]").groupby("series")["category"].first()
        models["gbm"] = GlobalGBM(category)
    res = backtest(wide, models, origins=origins, max_target=max_target)
    category = panel.assign(series=panel["commodity"] + " [" + panel["unit"] + "]")[["series", "category"]]
    res = (res.merge(scope[["series", "scope"]], on="series", how="left")
              .merge(category.drop_duplicates(), on="series", how="left"))
    res = res[res["scope"].isin(["national", "response_area"])]  # discontinued items are out of scope

    out = ROOT / "experiments" / args.run
    out.mkdir(parents=True, exist_ok=True)
    res.to_parquet(out / f"predictions_{args.split}.parquet", index=False)

    sections = [
        f"# Backtest: {args.run} ({args.split} window)\n",
        f"Origins: {origins[0]:%Y-%m} → {origins[-1]:%Y-%m} ({len(origins)}), "
        f"horizons 1–3 months, {res['series'].nunique()} series.\n",
        *([f"Targets after {max_target:%Y-%m} are purged: they belong to the test period.\n"]
          if max_target is not None else []),
        "`mae_pct` ≈ mean absolute % error of the predicted change; `rel_mae` < 1 beats last value.\n",
    ]
    for by in (["h"], ["history", "h"], ["scope", "h"], ["category"]):
        table = summarize(res, by=by)
        sections += [f"\n## By {' × '.join(by)}\n", table.to_markdown(), "\n"]

    rows = []
    for m in models:
        if m == "last_value":
            continue
        for h in (1, 2, 3):
            r = paired_bootstrap(res[res["h"] == h], m, "last_value")
            rows.append({"model": m, "h": h, **{k: round(v, 2) if isinstance(v, float) else v for k, v in r.items()}})
    sections += ["\n## Paired difference vs last value (% points, 95% CI over origins; < 0 = better)\n",
                 pd.DataFrame(rows).to_markdown(index=False), "\n"]

    (out / f"summary_{args.split}.md").write_text("\n".join(sections))
    print("\n".join(sections))


if __name__ == "__main__":
    main()
