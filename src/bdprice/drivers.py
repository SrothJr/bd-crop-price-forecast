"""How much do world oil prices and the taka move local food prices? Estimated on monthly history.

Local projection, one regression per item and horizon:
    log P(t+h-1) - log P(t-1)  ~  oil change in month t + last month's oil change + taka change + month of year
Month-of-year effects matter: without them the spring vegetable slump would be read as an effect of whatever
oil did that spring. Intervals resample whole years, because months inside a year share weather and policy.
Noisy estimates are then pulled toward "no effect" (see `shrink`).
"""

import gzip

import numpy as np
import pandas as pd

from bdprice import dam_old
from bdprice.data import PROCESSED_DIR, RAW_DIR

DRIVERS = RAW_DIR / "drivers"
PINK_SHEET_URL = ("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/"
                  "CMO-Historical-Data-Monthly.xlsx")
MONTHS_AHEAD = (1, 2)
MIN_MARKETS = 8
PRIOR_SD = 0.1  # fuel is a small part of a food price: a 10% oil move rarely moves it by more than 1-2%
KEY = ["item", "price_type"]


def old_portal() -> pd.DataFrame:
    """→ market × month averages with typos removed (compared with the same month's other markets)."""
    parts = []
    for path in sorted(dam_old.OLD_DIR.glob("*.html.gz")):
        page = dam_old.parse(gzip.decompress(path.read_bytes()).decode())
        parts.append(page.assign(month=pd.Period(path.name[:7], "M")))
    raw = pd.concat(parts, ignore_index=True)
    ids = {label.split("|")[1].strip(): int(label.split("|")[0]) for label in OLD_LABELS}
    out = pd.DataFrame({
        "item": raw["Commodity"].map(ids), "price_type": raw["Price Type"].str.lower(), "month": raw["month"],
        "market": raw[["Division", "District", "Upazila", "Market"]].agg("/".join, axis=1), "price": raw["Average Price"],
    })
    return drop_typos(out[(out["price"] > 0) & out["item"].notna()].astype({"item": int}))


OLD_LABELS = ["831|Onion-local", "834|Garlic-local", "840|Ginger-Imported", "837|Green Chili", "945|Potato (Holland) -",
              "949|Brinjal - Superior Quality", "951|Patal (Pointed Gourd)", "958|Green Papaya", "981|Tomato",
              "612|Boro-Medium", "616|Boro-Coarse", "797|Masur-Imported", "682|Egg Farm-Red", "676|Farm-raised Hen",
              "818|Soybean"]


def drop_typos(m: pd.DataFrame, ratio: float = 2.5) -> pd.DataFrame:
    r = m["price"] / m.groupby([*KEY, "month"])["price"].transform("median")
    return m[r.between(1 / ratio, ratio)]


def new_portal() -> pd.DataFrame:
    """The weekly market prices as monthly averages, same columns: adds the 2026 oil shock."""
    mw = pd.read_parquet(PROCESSED_DIR / "dam_market_week.parquet")
    mw = mw[mw["commodity_id"].isin(dam_old.ITEMS) & mw["base_unit"].isin(["kg", "litre", "piece"])]
    return (mw.assign(item=mw["commodity_id"], month=mw["week"].dt.to_period("M"), market=mw["market_id"].astype(str))
            .groupby([*KEY, "month", "market"], as_index=False)["price"].mean())


def change(m: pd.DataFrame, months: int) -> pd.Series:
    """Same-market mean log change over `months`, indexed by item, price type and END month."""
    key = [*KEY, "market", "month"]
    both = m.merge(m.assign(month=m["month"] + months), on=key, suffixes=("", "_past"))
    g = np.log(both["price"] / both["price_past"]).groupby([both[k] for k in [*KEY, "month"]]).agg(["mean", "size"])
    return g.loc[g["size"] >= MIN_MARKETS, "mean"]


def world() -> pd.DataFrame:
    """Monthly log changes of Brent (in dollars) and of the taka price of a dollar."""
    x = pd.read_excel(DRIVERS / "pinksheet.xlsx", sheet_name="Monthly Prices", header=None)
    col = next(i for i, v in x.iloc[4].items() if v == "Crude oil, Brent")
    body = x.iloc[6:]
    oil = pd.Series(pd.to_numeric(body[col], errors="coerce").values,
                    index=pd.PeriodIndex([str(s).replace("M", "-") for s in body[0]], freq="M"))
    fx = pd.read_parquet(PROCESSED_DIR / "fx_monthly.parquet")["bdt_per_usd"]
    fx.index = pd.DatetimeIndex(fx.index).to_period("M")
    fx = fx[fx.index >= "2010-01"]  # WFP used a fixed rate before
    out = pd.DataFrame({"oil": np.log(oil).diff(), "taka": np.log(fx).diff()})
    out["oil_lag"] = out["oil"].shift(1)
    return out


def _fit(y, X):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def estimate(panels: list[pd.DataFrame], drivers: pd.DataFrame, n_boot: int = 500, seed: int = 0) -> pd.DataFrame:
    """Elasticities: % change of the item for a 1% change of the driver, with bootstrap standard errors."""
    rng, rows = np.random.default_rng(seed), []
    for h in MONTHS_AHEAD:
        # portals are never joined: changes are computed inside each one, then pooled
        y = pd.concat([change(p, h) for p in panels]).rename("y").reset_index()
        y["month"] = y["month"] - (h - 1)  # the month in which the driver moved
        d = y.merge(drivers, left_on="month", right_index=True).dropna()
        for (item, pt), g in d.groupby(KEY):
            g = g.sort_values("month")
            season = pd.get_dummies(g["month"].dt.month, dtype=float).to_numpy()
            X = np.column_stack([g[["oil", "taka", "oil_lag"]].to_numpy(), season])
            if len(g) < X.shape[1] + 12:
                continue
            b = _fit(g["y"].to_numpy(), X)
            years = g["month"].dt.year.to_numpy()
            where = [np.flatnonzero(years == v) for v in np.unique(years)]
            boot = []
            for _ in range(n_boot):
                i = np.concatenate([where[k] for k in rng.integers(0, len(where), len(where))])
                boot.append(_fit(g["y"].to_numpy()[i], X[i])[:2])
            se = np.std(boot, axis=0)
            for k, name in enumerate(("oil", "taka")):
                rows.append({"item": item, "price_type": pt, "months": h, "driver": name, "beta": b[k], "se": se[k],
                             "n_months": len(g), "n_years": len(where)})
    return shrink(pd.DataFrame(rows))


def shrink(e: pd.DataFrame) -> pd.DataFrame:
    """Combine each estimate with the prior belief "no effect, give or take PRIOR_SD".

    A prior of a fixed width, not one estimated from the items: with this much noise the estimated spread
    between items collapses to zero, and every effect would be reported as exactly known.
    """
    keep = PRIOR_SD**2 / (PRIOR_SD**2 + e["se"] ** 2)
    return e.assign(effect=keep * e["beta"], effect_se=np.sqrt(keep) * e["se"])
