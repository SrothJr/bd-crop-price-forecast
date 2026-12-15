"""Did food prices rise after Bangladesh's diesel price hikes? An event study on the old portal's monthly prices.

Bangladesh's pump prices are set by the government and change rarely, in steps, so world oil prices are the
wrong driver for local food prices (see `drivers`). Here the event is the domestic price change itself.

For each hike, item group and horizon k (months):
- event change: same-market mean log change from the month before the hike to k months later;
- usual change: the median change over the same calendar months in *clean* years (no known fuel price change
  inside the window), so the season is not counted as the hike;
- excess = event change - usual change, averaged over the group's items;
- placebo test: every clean year is treated as if it had a hike in the same months, with its own excess
  computed the same way (against the other clean years). `higher` = how many clean years beat the real hike.
  With ~10-14 clean years, 0 means the hike year was the most extreme of all.
"""

import numpy as np
import pandas as pd

from bdprice import drivers


def _m(s: str) -> pd.Period:
    return pd.Period(s, "M")


# Diesel (HSD) price changes inside the old portal's range, month they took effect. Sources: The Business Standard
# (2011-2016 history), The Daily Star / Financial Express / CPD (2021-2022). The cut of Tk 5 on 30 Aug 2022
# falls in the same month as the hike.
CHANGES = [_m(x) for x in ("2011-05", "2011-09", "2011-11", "2011-12", "2013-01", "2016-04", "2021-11", "2022-08")]
HIKES = {
    "2011-09": {"from": 46, "to": 61, "note": "three steps of Tk 5, Sep-Dec 2011"},
    "2013-01": {"from": 61, "to": 68},
    "2016-04": {"from": 68, "to": 65, "note": "a cut"},
    "2021-11": {"from": 65, "to": 80},
    "2022-08": {"from": 80, "to": 114},
}
# 2026 hikes, studied on the weekly data: last complete market week (ending Thursday) before each change.
RECENT = {
    "hikeSep": {"week": "2026-09-17", "date": "2026-09-21", "from": 115, "to": 135},
    "hikeApr": {"week": "2026-04-16", "date": "2026-04-18", "from": 100, "to": 115},
}
MONTHS = (1, 2, 3)
GROUPS = {612: "rice", 616: "rice", 797: "lentils", 682: "eggs_chicken", 676: "eggs_chicken", 818: "soybean_oil",
          949: "vegetables", 951: "vegetables", 958: "vegetables", 981: "vegetables", 945: "vegetables",
          831: "spices", 834: "spices", 840: "spices", 837: "spices"}
MIN_CLEAN_YEARS = 7
ROSE_MIN = 0.02  # an excess below 2% is not worth telling a shopper about


def clean(base: pd.Period, k: int) -> bool:
    """True if no known fuel price change takes effect in the window (base, base + k]."""
    return not any(base < c <= base + k for c in CHANGES)


def year_excess(wide: pd.DataFrame, event_year: int) -> pd.DataFrame:
    """wide: year × item changes for one calendar window. → year × item excess over the other clean years' median.
    The event year is compared with all clean years; each clean year with the clean years except itself."""
    clean_years = [y for y in wide.index if y != event_year]
    rows = {y: wide.loc[y] - wide.loc[[o for o in clean_years if o != y]].median() for y in wide.index}
    return pd.DataFrame(rows).T


def event_table(m: pd.DataFrame, hikes=HIKES, months=MONTHS) -> pd.DataFrame:
    """One row per hike × k × price type × group: excess (log), clean years that beat it, clean years compared."""
    changes = {k: drivers.change(m, k).rename("chg").reset_index() for k in months}
    out = []
    for start in hikes:
        base = _m(start) - 1
        for k in months:
            c = changes[k].assign(base=lambda d, k=k: d["month"] - k)
            c = c[(c["base"].dt.month == base.month) & (c["base"].map(lambda b, k=k: clean(b, k)) | (c["base"] == base))]
            for pt, p in c.groupby("price_type"):
                wide = p.assign(year=p["base"].dt.year).pivot_table(index="year", columns="item", values="chg")
                if base.year not in wide.index:
                    continue
                ex = year_excess(wide, base.year)
                for g in sorted(set(GROUPS.values())):
                    s = ex[[i for i in ex.columns if GROUPS.get(i) == g]].mean(axis=1).dropna()
                    if base.year not in s.index or len(s) - 1 < MIN_CLEAN_YEARS:
                        continue
                    v, placebo = s[base.year], s.drop(base.year)
                    out.append({"hike": start, "months": k, "price_type": pt, "group": g, "excess": v,
                                "higher": int((placebo >= v).sum()), "clean_years": len(placebo)})
    return pd.DataFrame(out)


def verdicts(table: pd.DataFrame, hike: str = "2022-08") -> dict:
    """{price type: {group: {...}}} for the dashboard. "rose" needs an excess of at least ROSE_MIN at 1 or 2 months
    that no clean year matched; the largest such month is reported."""
    out = {}
    for (pt, g), t in table[(table["hike"] == hike) & table["months"].isin([1, 2])].groupby(["price_type", "group"]):
        hits = t[(t["higher"] == 0) & (t["excess"] >= ROSE_MIN)]
        best = hits.loc[hits["excess"].idxmax()] if len(hits) else t.loc[t["excess"].idxmax()]
        out.setdefault(pt, {})[g] = {"rose": bool(len(hits)), "pct": round(float(np.expm1(best["excess"])), 3),
                                     "months": int(best["months"]), "higher": int(best["higher"]),
                                     "years": int(best["clean_years"])}
    return out


def dashboard_group(group: str, name: str) -> str | None:
    """Which studied group speaks for a dashboard item. None = nothing comparable in the old data."""
    n = name.lower()
    if group == "Vegetable":
        return "vegetables"
    if group == "Spices":
        return "spices"
    if group in ("Egg", "Poultry"):
        return "eggs_chicken"
    if group == "Dal" and ("masur" in n or "lentil" in n):
        return "lentils"
    if group == "Oil" and "soy" in n:
        return "soybean_oil"
    if group == "Foodgrains" and "rice" in n:
        return "rice"
    return None
