"""Row-level cleaning: names, market types and data-quality flags.

Every rule here is *as-of safe*: a row's flags depend only on data from its own month or earlier,
so the same function can be used inside a backtest without leaking the future.
Rows are flagged, not deleted; `clean_prices` decides what to drop.
"""

import pandas as pd

from bdprice.data import RAW_KEY

# Reviewed by hand (notebooks/01_eda.ipynb §5b). Same district, one name stops when the other starts.
# WFP gave the renamed market a new market_id, so the canonical id is restored too.
MARKET_MERGE = {"Sirajganj Sadar": "Sirajgonj Sadar"}

# Markets in the Rohingya response area (Cox's Bazar district and Bhashan Char).
RESPONSE_AREA = {"Ukhia Market", "Teknaf Market", "Bhashan Char", "Cox`s Bazar Sadar"}

# Thresholds chosen in the EDA; kept here so ablations can switch them.
OUTLIER_RATIO = 3.0  # flag prices > 3x or < 1/3 of the peer median
MIN_PEERS = 5  # a peer median needs at least this many markets
STALE_RUN = 6  # flag the 6th+ consecutive identical price in a series

SERIES_KEY = ["market", "commodity", "unit"]  # retail only, so pricetype is constant


def normalise_names(df: pd.DataFrame) -> pd.DataFrame:
    """Strip stray quotes/whitespace and merge known market renames."""
    out = df.copy()
    for col in ["market", "commodity", "unit", "admin1", "admin2"]:
        out[col] = out[col].str.strip().str.strip('"').str.strip()
    canonical_id = out.groupby("market")["market_id"].first()
    renamed = out["market"].isin(MARKET_MERGE)
    out.loc[renamed, "market"] = out.loc[renamed, "market"].map(MARKET_MERGE)
    out.loc[renamed, "market_id"] = out.loc[renamed, "market"].map(canonical_id)
    return out


def market_type(name: str) -> str:
    if name.endswith("Division"):
        return "division"
    if name in RESPONSE_AREA:
        return "response_area"
    if name == "Dhaka":
        return "dhaka_legacy"
    return "district"


def flag_outliers(df: pd.DataFrame, ratio: float = OUTLIER_RATIO, min_peers: int = MIN_PEERS) -> pd.DataFrame:
    """Compare each price with the median of the same commodity/unit/month across markets."""
    out = df.copy()
    grp = out.groupby(["commodity", "unit", "date"])["price"]
    out["peer_median"] = grp.transform("median")
    out["n_peers"] = grp.transform("size")
    out["peer_ratio"] = out["price"] / out["peer_median"]
    out["is_outlier"] = (out["n_peers"] >= min_peers) & (
        (out["peer_ratio"] > ratio) | (out["peer_ratio"] < 1 / ratio)
    )
    return out


def flag_stale(df: pd.DataFrame, run: int = STALE_RUN) -> pd.DataFrame:
    """Flag carried-forward prices: the `run`-th and later identical consecutive value in a series.

    Uses the position *within* the run so far (not the final run length), so a row is never
    flagged on the basis of later observations.
    """
    out = df.sort_values(SERIES_KEY + ["date"]).copy()
    changed = out.groupby(SERIES_KEY)["price"].diff().ne(0)
    run_id = changed.groupby([out[k] for k in SERIES_KEY]).cumsum()
    out["run_position"] = out.groupby(SERIES_KEY + [run_id]).cumcount() + 1
    out["is_stale"] = out["run_position"] >= run
    return out.sort_index()


def clean_prices(raw: pd.DataFrame, drop_outliers: bool = True) -> pd.DataFrame:
    """Raw WFP rows → retail rows with normalised names, market type, regime and quality flags."""
    assert not raw.duplicated(RAW_KEY).any(), "raw grain violated"
    df = normalise_names(raw[raw["pricetype"] == "Retail"])
    df = df.drop(columns=["pricetype", "currency"])
    assert not df.duplicated(["date"] + SERIES_KEY).any(), "duplicate series rows after name merge"

    df["market_type"] = df["market"].map(market_type)
    df["regime"] = (df["date"] >= "2020-07-01").map({False: "division_era", True: "district_era"})
    df["fx_implied"] = df["price"] / df["usdprice"]

    df = flag_outliers(df)
    if drop_outliers:
        df = df[~df["is_outlier"]]
    df = flag_stale(df)
    return df.sort_values(["commodity", "unit", "market", "date"]).reset_index(drop=True)
