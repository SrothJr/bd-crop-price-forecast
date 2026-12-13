"""Weekly panel + models + other sources → the JSON files the static dashboard reads.

index.json holds what the pickers need; items/<commodity>-<unit>.json holds one item in every division,
so a phone downloads a few KB per item instead of the whole data set.
"""

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from bdprice.dam_weekly import HORIZONS, NATIONAL
from bdprice.drivers import PRIOR_SD
from bdprice.sources import own_ranges, range_coverage, weekly_grid
from bdprice.weekly_backtest import MIN_MARKETS, add_series, latest_day
from bdprice.weekly_models import MODELS
from bdprice.weekly_ranges import LEVEL, METHODS, ranges

METHOD = "scaled"
MIN_TRACK = 10  # fewer scored forecasts than this say nothing about one series: show its item group instead
VERY_UNCERTAIN = 0.5  # a range wider than half the price is not something to plan with
MAX_AGE_DAYS = 14
MIN_SERIES = 1200  # a normal week has 1,350-1,900


def point_model(h: int) -> str:
    """The exact prediction, fixed before the test run: the model, except 8 weeks ahead where it never helped."""
    return "gbm_latest" if h <= 4 else "latest_day"


def rnd(x: float) -> float | None:
    """3-4 significant digits: more would suggest a precision the data does not have."""
    if x is None or not np.isfinite(x):  # gaps in a history
        return None
    return round(float(x), 2 if x < 100 else 1 if x < 1000 else 0)


def predictions(panel: pd.DataFrame, now: pd.DataFrame) -> pd.DataFrame:
    """Predicted log change from the origin week's median, one column per horizon."""
    parts = []
    for name, f in (("gbm_latest", MODELS["gbm_latest"]), ("latest_day", latest_day)):
        if hs := tuple(h for h in HORIZONS if point_model(h) == name):
            parts.append(f(panel, now, hs))
    return pd.concat(parts, axis=1)


def event_moves(panel: pd.DataFrame, events: dict) -> dict:
    """{event: DataFrame(series × h)}: what prices really did in the weeks after each event (same markets)."""
    out = {}
    for name, ev in events.items():
        cols = {}
        for h in HORIZONS:
            w = panel[panel["week"] == pd.Timestamp(ev["week"]) + pd.Timedelta(weeks=h)].set_index("series")
            cols[h] = w[f"chg_{h}w"].where(w[f"n_chg_{h}w"] >= MIN_MARKETS)
        out[name] = pd.DataFrame(cols)
    return out


def oil_effects(effects: pd.DataFrame) -> dict:
    """{item or "other": {price type: {h: [effect, standard error]}}} per 1% oil change. 1-4 weeks use the
    one-month estimate, 8 weeks the two-month one. Items without history get the prior: no effect, give or take 10%."""
    oil = effects[effects["driver"] == "oil"]
    out = {}
    for pt, p in oil.groupby("price_type"):
        for h in HORIZONS:
            m = p[p["months"] == (1 if h <= 4 else 2)]
            for r in m.itertuples():
                out.setdefault(str(r.item), {}).setdefault(pt, {})[h] = [round(r.effect, 4), round(r.effect_se, 4)]
            out.setdefault("other", {}).setdefault(pt, {})[h] = [0.0, PRIOR_SD]
    return out


def build(panel: pd.DataFrame, track: pd.DataFrame, scenario: dict | None = None, tcb: pd.DataFrame | None = None,
          wfp: dict | None = None) -> tuple[dict, dict]:
    """→ (index, {item key: item payload}). Only series with enough markets in the newest week are shown.

    track: experiments/track_record.csv; scenario: {"events": ..., "effects": oil_effects(...)}.
    """
    panel = add_series(panel)
    week = panel["week"].max()
    now = panel[(panel["week"] == week) & (panel["n_markets"] >= MIN_MARKETS)].set_index("series")
    bounds = ranges(panel, now, HORIZONS, {METHOD: METHODS[METHOD]})
    point = predictions(panel, now)
    record = {(r.kind, r.name, r.h): (int(r.hits), int(r.n), float(r.miss)) for r in track.itertuples(index=False)}
    moves = event_moves(panel, scenario["events"]) if scenario else {}
    weeks = pd.date_range(panel["week"].min(), week, freq="7D")
    history = panel[panel["series"].isin(now.index)].pivot(index="series", columns="week", values="price")
    history = history.reindex(columns=weeks)

    items, index = {}, []
    for (cid, unit), rows in now.groupby(["commodity_id", "base_unit"]):
        key, first = f"{cid}-{unit}", rows.iloc[0]
        series = {}
        for sid, r in rows.iterrows():
            latest, ahead = r["price"] * np.exp(r["late"]), {}
            for h in HORIZONS:
                lo, hi = (r["price"] * np.exp(bounds[METHOD, h].loc[sid])).tolist()
                guess = min(max(r["price"] * np.exp(point.loc[sid, h]), lo), hi)  # outside in 0.4% of tests
                own = record.get(("series", sid, h))
                use_own = own is not None and own[1] >= MIN_TRACK
                got = own if use_own else record.get(("group", r["group"], h))
                ahead[h] = {"p": rnd(guess), "lo": rnd(lo), "hi": rnd(hi), "wide": bool((hi - lo) / latest > VERY_UNCERTAIN),
                            "track": got and list(got[:2]), "miss": got and round(got[2], 3), "own": use_own}
            series[f"{r['price_type']}|{r['division']}"] = {
                "latest": rnd(latest), "markets": int(r["n_markets"]), "ahead": ahead,
                "history": [rnd(x) for x in history.loc[sid]],
                "events": {n: [None if pd.isna(x) else round(float(np.expm1(x)), 3) for x in m.loc[sid]]
                           for n, m in moves.items() if sid in m.index},
            }
        items[key] = {"key": key, "series": series}
        index.append({"key": key, "en": first["item"], "bn": first["item_bn"], "group": first["group"], "unit": unit})
    meta = {"week": f"{week:%Y-%m-%d}", "weeks": [f"{w:%Y-%m-%d}" for w in weeks], "horizons": list(HORIZONS),
            "level": LEVEL, "min_markets": MIN_MARKETS, "national": NATIONAL, "scenario": scenario,
            "items": sorted(index, key=lambda i: (i["group"], i["en"]))}
    if tcb is not None:
        add_tcb(meta, items, tcb)
    for key, w in (wfp or {}).items():
        if key in items:
            items[key]["wfp"] = {"months": w["months"], "places": {p: [rnd(x) for x in v] for p, v in w["places"].items()}}
    return meta, items


def add_tcb(meta: dict, items: dict, prices: pd.DataFrame) -> None:
    grid = weekly_grid(prices)
    got = own_ranges(grid)
    meta["tcb"] = {"week": f"{grid.index[-1]:%Y-%m-%d}", "weeks": [f"{w:%Y-%m-%d}" for w in grid.index],
                   "track": range_coverage(prices, "2026-01-01")}
    for key in prices.columns.intersection(list(items)):
        latest = np.exp(grid[key].iloc[-1])
        if not np.isfinite(latest):
            continue
        ahead = {}
        for h in HORIZONS:
            if key in got[h].index and got[h].loc[key].notna().all():
                lo, hi = (latest * np.exp(got[h].loc[key])).tolist()
                # the DAM model's predicted changes did not carry over to TCB in tests, so the guess is "no change"
                ahead[h] = {"p": rnd(latest), "lo": rnd(lo), "hi": rnd(hi), "wide": bool((hi - lo) / latest > VERY_UNCERTAIN)}
        if len(ahead) == len(HORIZONS):
            items[key]["tcb"] = {"latest": rnd(latest), "ahead": ahead, "history": [rnd(x) for x in np.exp(grid[key])]}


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
