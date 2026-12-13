"""Run one-change-at-a-time ablations of the global GBM on the validation window.

    uv run python scripts/run_ablations.py                          # all configs
    uv run python scripts/run_ablations.py --only reference shrink_0.5

Updates experiments/ablations/results.csv (one row per config × horizon, rerun configs are replaced)
and rewrites summary.md from it. There is deliberately no test-window option: picking the best of
many configs on the test months would make the reported error optimistic.
"""

import argparse

import pandas as pd

from bdprice.ablations import ABLATIONS, REFERENCE
from bdprice.backtest import backtest, last_target, paired_bootstrap, series_id, split_origins, to_wide
from bdprice.baselines import last_value
from bdprice.data import PROCESSED_DIR, ROOT
from bdprice.models import GlobalGBM


def compare(res: pd.DataFrame, model: str, other: str) -> dict:
    r = paired_bootstrap(res, model, other)
    return {"diff": r["mean_diff_pct"], "lo": r["ci_low"], "hi": r["ci_high"]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", choices=list(ABLATIONS), help="run only these configs")
    args = ap.parse_args()
    names = list(dict.fromkeys([REFERENCE, *(args.only or ABLATIONS)]))

    panel = pd.read_parquet(PROCESSED_DIR / "national_monthly.parquet")
    panel["series"] = series_id(panel["commodity"], panel["unit"])
    category = panel.groupby("series")["category"].first()
    scope = pd.read_csv(PROCESSED_DIR / "series_summary.csv")
    current = scope[scope["scope"].isin(["national", "response_area"])]
    current = series_id(current["commodity"], current["unit"])

    wide = to_wide(panel)
    models = {"last_value": last_value} | {n: GlobalGBM(category, **ABLATIONS[n][1]) for n in names}
    res = backtest(wide, models, origins=split_origins(wide, "val"), max_target=last_target(wide, "val"))
    res = res[res["series"].isin(current)]

    rows = []
    for n in names:
        for h in ("all", 1, 2, 3):
            part = res if h == "all" else res[res["h"] == h]
            vs_lv, vs_ref = compare(part, n, "last_value"), compare(part, n, REFERENCE)
            rows.append({
                "config": n, "group": ABLATIONS[n][0], "h": h,
                "mae_pct": part.loc[part["model"] == n, "abs_err"].mean() * 100,
                **{f"vs_last_{k}": v for k, v in vs_lv.items()},
                **{f"vs_ref_{k}": v for k, v in vs_ref.items()},
            })
    new = pd.DataFrame(rows).round(3)

    out = ROOT / "experiments" / "ablations"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "results.csv"
    if path.exists():
        old = pd.read_csv(path)
        new = pd.concat([old[~old["config"].isin(names)], new])
    new["h"] = new["h"].astype(str)
    order = {n: i for i, n in enumerate(ABLATIONS)}
    new = new[new["config"].isin(order)].sort_values("config", key=lambda c: c.map(order), kind="stable")
    new.to_csv(path, index=False)

    mae = new.pivot(index="config", columns="h", values="mae_pct").add_prefix("mae h=")
    table = new[new["h"] == "all"].set_index("config")
    ci = lambda p: table.apply(lambda r: f"{r[p + '_diff']:+.2f} [{r[p + '_lo']:+.2f}, {r[p + '_hi']:+.2f}]", axis=1)
    view = pd.DataFrame({"group": table["group"], "vs reference": ci("vs_ref"), "vs last value": ci("vs_last")})
    view = view.join(mae).round(2)
    lv = res[res["model"] == "last_value"]
    text = "\n".join([
        "# Ablations (validation window)\n",
        "Each config is the reference GBM with one change. Differences are in % points over all horizons,"
        " with a 95% CI over origins; negative = better.\n",
        f"Last value, for comparison: {lv['abs_err'].mean() * 100:.2f} overall.\n",
        "Only 6 origins and many configs: read patterns, not the single best row.\n",
        view.to_markdown(), "",
    ])
    (out / "summary.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
