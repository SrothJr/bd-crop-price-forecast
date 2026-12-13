"""Client for the DAM (Department of Agricultural Marketing) price portal, moa-services.com.

These are the requests the portal's public report page sends for a logged-out visitor. The API is
undocumented, so every response is checked here and kept on disk exactly as received.
"""

import gzip
import json
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from bdprice.data import RAW_DIR

BASE = "https://moa-services.com/agri-service/"
PRICES = "crop-price-info/reports/price-report/product-wise-price-report"
FIRST_DAY = date(2025, 6, 1)  # daily market data starts here (dense from 2025-06-18)

DAM_DIR = RAW_DIR / "dam"
DAILY_DIR = DAM_DIR / "daily"
LOOKUPS = DAM_DIR / "lookups.json"

# The lookup response also holds personal data (growers' names, phone numbers). Only these reference
# tables may ever be kept: an allow-list, so anything new the API adds is dropped by default.
LOOKUP_TABLES = (
    "divisionList", "districtList", "marketList", "commodityGroupList", "commodityNameList", "measurementUnitList",
)
COLUMNS = {
    "division_id", "market_id", "commodity_id", "unit_retail", "unit_wholesale",
    "r_lowestPrice", "r_highestPrice", "r_avgPrice", "w_lowestPrice", "w_highestPrice", "w_avgPrice",
}


def keep_reference_tables(data: dict) -> dict:
    missing = [k for k in LOOKUP_TABLES if not data.get(k)]
    if missing:
        raise ValueError(f"lookup tables missing from the response: {missing}")
    return {k: data[k] for k in LOOKUP_TABLES}


def fetch_lookups(session: requests.Session) -> dict:
    r = session.get(BASE + "common-all-dropdowns", timeout=60)
    r.raise_for_status()
    return keep_reference_tables(r.json()["data"])


def parse_day(payload: dict) -> list[dict]:
    """Rows of one day's response. 'No data' is a normal answer; a changed format is an error."""
    if payload.get("success") is False and "not found" in str(payload.get("message", "")).lower():
        return []
    rows = payload.get("data")
    if payload.get("success") is not True or not isinstance(rows, list):
        raise ValueError(f"unexpected response: {str(payload)[:200]}")
    if rows and (missing := COLUMNS - rows[0].keys()):
        raise ValueError(f"columns missing from the response: {sorted(missing)}")
    return rows


def fetch_day(session: requests.Session, day: date, market_ids: list[int], commodity_ids: list[int]) -> list[dict]:
    """All market × item prices of one day. Date *ranges* return nothing, so days are asked one by one."""
    body = {
        "market_id": market_ids, "commodity_id": commodity_ids,  # empty lists mean "nothing", not "all"
        "price_type_id": ["Retail", "Wholesale", "Grower"], "select_type": "daily",
        "from_date": day.isoformat(), "to_date": day.isoformat(), "year": 0, "month_id": 0, "week_id": 0,
    }
    r = session.post(BASE + PRICES, json=body, timeout=90)
    r.raise_for_status()
    return parse_day(r.json())


def day_path(day: date, folder: Path = DAILY_DIR) -> Path:
    return folder / f"{day.isoformat()}.json.gz"


def save_day(rows: list[dict], day: date, folder: Path = DAILY_DIR) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    tmp = day_path(day, folder).with_suffix(".tmp")  # an interrupted write must not look like a finished day
    tmp.write_bytes(gzip.compress(json.dumps(rows).encode(), mtime=0))
    tmp.replace(day_path(day, folder))


def load_days(folder: Path = DAILY_DIR) -> pd.DataFrame:
    frames = []
    for path in sorted(folder.glob("*.json.gz")):
        if rows := json.loads(gzip.decompress(path.read_bytes())):
            frames.append(pd.DataFrame(rows).assign(date=pd.Timestamp(path.name.removesuffix(".json.gz"))))
    if not frames:
        raise FileNotFoundError(f"no DAM data in {folder}: run scripts/download_dam.py")
    return pd.concat(frames, ignore_index=True)
