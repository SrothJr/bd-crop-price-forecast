"""The two other price sources users can switch to: TCB (Dhaka city, weekly) and WFP (monthly, long history)."""

import numpy as np
import pandas as pd

from bdprice.dam_weekly import HORIZONS, NATIONAL
from bdprice.weekly_ranges import MIN_SCALE, QUANTILES

# dashboard item → WFP commodity. Only clear matches: a wrong pairing would look like a price difference.
WFP_ITEMS = {
    "837-kg": "Chili (green)", "682-piece": "Eggs (brown)", "836-kg": "Garlic (imported, China)", "958-kg": "Papaya (green)",
    "945-kg": "Potatoes (Holland, white)", "822-litre": "Oil (palm)", "818-litre": "Oil (soybean, fortified)",
    "965-kg": "Snake gourd", "985-kg": "Spinach (red)", "987-kg": "Spinach (malabar)", "759-kg": "Sugar",
    "616-kg": "Rice (coarse)", "2998-kg": "Meat (chicken, broiler)", "798-kg": "Lentils (masur)",
}
WFP_DIVISIONS = {"Barisal": "Barishal", "Chittagong": "Chattogram"}
MIN_WFP_MARKETS = 3


def own_ranges(wide: pd.DataFrame, horizons=HORIZONS) -> dict[int, pd.DataFrame]:
    """80% ranges from a source's own past moves, the same idea as `weekly_ranges.scaled`.

    `wide` is week × item log prices on a full weekly grid; the last row is the starting point.
    """
    size = wide.diff().abs().ewm(halflife=8, min_periods=4).mean().clip(lower=MIN_SCALE)
    out = {}
    for h in horizons:
        ratio = ((wide.shift(-h) - wide) / size).stack()
        lo, hi = ratio.quantile(list(QUANTILES))
        out[h] = pd.DataFrame({"lo": size.iloc[-1] * min(lo, 0), "hi": size.iloc[-1] * max(hi, 0)})
    return out


def weekly_grid(prices: pd.DataFrame) -> pd.DataFrame:
    prices = prices.set_axis(pd.to_datetime(prices.index))
    return np.log(prices.reindex(pd.date_range(prices.index.min(), prices.index.max(), freq="7D")))


def range_coverage(prices: pd.DataFrame, first: str, horizons=HORIZONS) -> dict[int, list[int]]:
    """Rolling check of `own_ranges`: {h: [times the later price was inside, forecasts]}."""
    wide = weekly_grid(prices)
    score = {h: [0, 0] for h in horizons}
    for origin in wide.index[wide.index >= first]:
        for h, r in own_ranges(wide.loc[:origin], horizons).items():
            later = origin + pd.Timedelta(weeks=h)
            if later not in wide.index:
                continue
            move = (wide.loc[later] - wide.loc[origin]).dropna()
            r = r.reindex(move.index).dropna()
            move = move[r.index]
            score[h][0] += int(((move >= r["lo"] - 1e-9) & (move <= r["hi"] + 1e-9)).sum())
            score[h][1] += len(move)
    return score


def wfp_monthly(prices: pd.DataFrame) -> dict[str, dict]:
    """→ {dashboard item: {"months": [...], "places": {place: [price, ...]}}} of typical retail prices."""
    p = prices[(prices["market_type"] != "response_area") & ~prices["is_outlier"]]  # camp markets are not typical
    p = p.assign(month=lambda x: x["date"].dt.strftime("%Y-%m"))
    out = {}
    for key, commodity in WFP_ITEMS.items():
        c = p[p["commodity"] == commodity]
        if c.empty:
            continue
        c = c[c["unit"] == c.loc[c["date"].idxmax(), "unit"]]
        parts = pd.concat([c.assign(place=NATIONAL), c.assign(place=c["admin1"].replace(WFP_DIVISIONS))])
        g = parts.groupby(["month", "place"])["price"].agg(["median", "size"])
        g = g.loc[g["size"] >= MIN_WFP_MARKETS, "median"].unstack("place")
        months = [f"{m}" for m in pd.period_range(g.index.min(), g.index.max(), freq="M")]
        g = g.reindex(months)
        # a place is offered only if its newest price is as new as the source's
        out[key] = {"months": months, "places": {pl: g[pl] for pl in g if pd.notna(g[pl].iloc[-1])}}
    return out
