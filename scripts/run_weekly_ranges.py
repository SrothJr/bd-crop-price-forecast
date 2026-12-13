"""Backtest the 80% price ranges and save predictions + a summary.

    uv run python scripts/run_weekly_ranges.py                 # validation window
    uv run python scripts/run_weekly_ranges.py --split test    # final confirmation only
"""

import argparse

import pandas as pd

from bdprice.backtest import paired_bootstrap
from bdprice.dam_weekly import HORIZONS, NATIONAL
from bdprice.data import PROCESSED_DIR, ROOT
from bdprice.weekly_backtest import SPLITS, split_window
from bdprice.weekly_ranges import LEVEL, METHODS, backtest_ranges


def overall(res: pd.DataFrame) -> str:
    g = res.groupby(["h", "model"])
    t = g[["covered", "too_high", "too_low", "width", "interval_score"]].mean() * 100
    weekly = res.groupby(["h", "model", "origin"])["covered"].mean() * 100
    per_series = res.groupby(["h", "model", "series"])["covered"].agg(["mean", "size"])
    per_series = per_series[per_series["size"] >= 10]["mean"]
    t["worst_week"] = weekly.groupby(["h", "model"]).min()
    t["series_below_60"] = (per_series < 0.6).groupby(["h", "model"]).mean() * 100
    return t.round(1).to_markdown()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=list(SPLITS), default="val")
    args = ap.parse_args()
    panel = pd.read_parquet(PROCESSED_DIR / "dam_weekly.parquet")
    origins, last_target = split_window(panel, args.split)
    res = backtest_ranges(panel, origins, last_target)
    out = ROOT / "experiments" / "weekly_ranges"
    out.mkdir(parents=True, exist_ok=True)
    res.to_parquet(out / f"predictions_{args.split}.parquet", index=False)

    div, nat = res[res["division"] != NATIONAL], res[res["division"] == NATIONAL]
    rows = []
    for m in METHODS:
        for h in HORIZONS if m != "scaled" else ():
            r = paired_bootstrap(div[div["h"] == h].assign(abs_err=div["interval_score"]), m, "scaled", block=h)
            rows.append({"model": m, "h": h, **{k: round(r[k], 2) for k in ("mean_diff_pct", "ci_low", "ci_high")}})
    by_group = {c: (div[div["h"].isin([1, 4])].pivot_table(index="group", columns=["h", "model"], values=c) * 100)
                .round(1) for c in ("covered", "width")}
    for t in by_group.values():
        t.columns = [f"{m} {h}w" for h, m in t.columns]
    sections = [
        f"# Weekly price ranges ({args.split} window)",
        f"{LEVEL:.0%} ranges around the latest day's price. Origins from {origins[0]:%Y-%m-%d}, targets up to "
        f"{last_target:%Y-%m-%d}. All numbers in % (points).",
        f"`covered` should be {LEVEL:.0%}; `too_high` / `too_low` = the range was above / below the truth (10% each); "
        "`interval_score` = width + penalty for misses, lower is better; `worst_week` = lowest coverage in one origin "
        "week; `series_below_60` = share of series (≥ 10 forecasts) covered less than 60% of the time.",
        "## Divisions", overall(div),
        "## Interval score vs `scaled` (95% CI, block bootstrap; < 0 = better; see weekly_baselines on narrow CIs)",
        pd.DataFrame(rows).to_markdown(index=False),
        "## Coverage (%) by item group", by_group["covered"].to_markdown(),
        "## Width (%) by item group", by_group["width"].to_markdown(),
        "## National series", overall(nat),
    ]
    text = "\n\n".join(sections) + "\n"
    (out / f"summary_{args.split}.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
