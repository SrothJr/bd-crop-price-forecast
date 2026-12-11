"""Paths and raw-data loading."""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
RAW_PRICES = RAW_DIR / "wfp_food_prices_bgd.csv"

# One row of the raw file is one monthly price for this key (verified in notebooks/01_eda.ipynb).
RAW_KEY = ["date", "market", "commodity", "unit", "pricetype"]


def load_raw(path: Path = RAW_PRICES) -> pd.DataFrame:
    """Read the WFP price CSV.

    Some HDX downloads carry HXL hashtags (``#date``, ``#adm1+name``...) in the first data row,
    others don't, so the row is detected instead of always skipped.
    """
    df = pd.read_csv(path)
    if df.iloc[0].astype(str).str.startswith("#").any():
        df = df.iloc[1:].reset_index(drop=True)
    df["date"] = pd.to_datetime(df["date"])
    for col in ["price", "usdprice", "latitude", "longitude"]:
        df[col] = pd.to_numeric(df[col])
    return df
