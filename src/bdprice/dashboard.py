"""Weekly panel + ranges + validation results → the JSON files the static dashboard reads.

index.json holds what the pickers need; items/<commodity>-<unit>.json holds one item in every division,
so a phone downloads a few KB per item instead of the whole data set.
"""

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from bdprice.dam_weekly import HORIZONS, NATIONAL
from bdprice.weekly_backtest import MIN_MARKETS, add_series
from bdprice.weekly_ranges import LEVEL, METHODS, ranges

METHOD = "scaled"
MIN_TRACK = 10  # fewer scored forecasts than this say nothing about one series: show its item group instead
VERY_UNCERTAIN = 0.5  # a range wider than half the price is not something to plan with

MAX_AGE_DAYS = 14
MIN_SERIES = 1200  # a normal week has 1,350-1,900


def rnd(x: float) -> float | None:
    """3-4 significant digits: more would suggest a precision the data does not have."""
    if x is None or not np.isfinite(x):
        return None
    return round(float(x), 2 if x < 100 else 1 if x < 1000 else 0)


def track_records(res: pd.DataFrame) -> tuple[dict, dict]:
    """→ ({(series, h): [hits, n]}, {(group, h): [hits, n]}) for the chosen method, divisions and national alike."""
    res = res[res["model"] == METHOD]

    def count(by):
        g = res.groupby([by, "h"])["covered"].agg(["sum", "size"])
        return {k: [int(a), int(b)] for k, a, b in zip(g.index, g["sum"], g["size"])}

    return count("series"), count("group")


def build(panel: pd.DataFrame, results: pd.DataFrame) -> tuple[dict, dict]:
    """→ (index, {item key: item payload}). Only series with enough markets in the newest week are shown."""
    panel = add_series(panel)
    week = panel["week"].max()
    now = panel[(panel["week"] == week) & (panel["n_markets"] >= MIN_MARKETS)].set_index("series")
    bounds = ranges(panel, now, HORIZONS, {METHOD: METHODS[METHOD]})
    by_series, by_group = track_records(results)
    weeks = pd.date_range(panel["week"].min(), week, freq="7D")
    history = panel[panel["series"].isin(now.index)].pivot(index="series", columns="week", values="price")
    history = history.reindex(columns=weeks)

    items, index = {}, []
    for (cid, unit), rows in now.groupby(["commodity_id", "base_unit"]):
        key, first = f"{cid}-{unit}", rows.iloc[0]
        series = {}
        for sid, r in rows.iterrows():
            ahead = {}
            for h in HORIZONS:
                lo, hi = (r["price"] * np.exp(bounds[METHOD, h].loc[sid])).tolist()
                latest = r["price"] * np.exp(r["late"])
                own = by_series.get((sid, h))
                use_own = own is not None and own[1] >= MIN_TRACK
                ahead[h] = {"lo": rnd(lo), "hi": rnd(hi), "wide": bool((hi - lo) / latest > VERY_UNCERTAIN),
                            "track": own if use_own else by_group.get((r["group"], h)), "own": use_own}
            series[f"{r['price_type']}|{r['division']}"] = {
                "latest": rnd(r["price"] * np.exp(r["late"])), "markets": int(r["n_markets"]),
                "ahead": ahead, "history": [rnd(x) for x in history.loc[sid]],
            }
        items[key] = {"key": key, "series": series}
        index.append({"key": key, "en": first["item"], "bn": first["item_bn"], "group": first["group"], "unit": unit})
    meta = {"week": f"{week:%Y-%m-%d}", "weeks": [f"{w:%Y-%m-%d}" for w in weeks], "horizons": list(HORIZONS),
            "level": LEVEL, "min_markets": MIN_MARKETS, "national": NATIONAL,
            "track_from": f"{results['origin'].min():%Y-%m-%d}", "track_to": f"{results['origin'].max():%Y-%m-%d}",
            "items": sorted(index, key=lambda i: (i["group"], i["en"]))}
    return meta, items


def check(meta: dict, items: dict, today: pd.Timestamp) -> None:
    """Refuse to publish data that looks broken. The old page then stays up, with its own "data is old" notice."""
    age = (today - pd.Timestamp(meta["week"])).days
    n = sum(len(i["series"]) for i in items.values())
    if age > MAX_AGE_DAYS:
        raise ValueError(f"newest complete week is {meta['week']}, {age} days old")
    if n < MIN_SERIES:
        raise ValueError(f"only {n} series in week {meta['week']}, expected at least {MIN_SERIES}")


def write(meta: dict, items: dict, folder: Path) -> None:
    shutil.rmtree(folder / "items", ignore_errors=True)  # items that stopped reporting must disappear
    (folder / "items").mkdir(parents=True)

    def dump(path, obj):
        path.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")))

    for key, payload in items.items():
        dump(folder / "items" / f"{key}.json", payload)
    dump(folder / "index.json", meta)
