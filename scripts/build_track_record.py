"""Condense the final test-window results into experiments/track_record.csv (committed).

The dashboard shows these numbers. They come from the single test run of the frozen setup, so the weekly job
reads this file instead of repeating the backtest.
"""

import pandas as pd

from bdprice.dashboard import point_model
from bdprice.data import ROOT

EXP = ROOT / "experiments"


def main() -> None:
    key = ["series", "origin", "h"]
    ranges = pd.read_parquet(EXP / "weekly_ranges" / "predictions_test.parquet")
    points = pd.read_parquet(EXP / "weekly_models" / "predictions_test.parquet").dropna(subset=["true"])
    points = points[points["model"] == points["h"].map(point_model)]
    d = ranges[ranges["model"] == "scaled"].merge(points[[*key, "abs_err"]], on=key, validate="one_to_one")
    parts = []
    for kind in ("series", "group"):
        g = d.groupby([kind, "h"]).agg(hits=("covered", "sum"), n=("covered", "size"), miss=("abs_err", "mean")).reset_index()
        parts.append(g.rename(columns={kind: "name"}).assign(kind=kind))
    out = pd.concat(parts)[["kind", "name", "h", "hits", "n", "miss"]].round({"miss": 4})
    out.to_csv(EXP / "track_record.csv", index=False)
    print(f"{len(out):,} rows, forecasts from {d['origin'].min():%Y-%m-%d} to {d['origin'].max():%Y-%m-%d}")


if __name__ == "__main__":
    main()
