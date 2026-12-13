"""Download daily market prices from the DAM portal into data/raw/dam/ (git-ignored).

    uv run python scripts/download_dam.py              # new days, plus a refresh of the last 14
    uv run python scripts/download_dam.py --refresh 0  # only days not on disk yet

Recent days are fetched again because markets report late: the first copy of a day is incomplete.
"""

import argparse
import json
import time
from datetime import date, timedelta

import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

from bdprice import dam


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=date.fromisoformat, default=dam.FIRST_DAY)
    ap.add_argument("--end", type=date.fromisoformat, default=date.today())
    ap.add_argument("--refresh", type=int, default=14, help="re-download this many most recent days")
    ap.add_argument("--pause", type=float, default=1.0, help="seconds between requests")
    args = ap.parse_args()

    session = requests.Session()
    session.headers["Accept"] = "application/json"
    retry = Retry(total=4, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504), allowed_methods=None)
    session.mount("https://", HTTPAdapter(max_retries=retry))

    lookups = dam.fetch_lookups(session)
    dam.DAM_DIR.mkdir(parents=True, exist_ok=True)
    dam.LOOKUPS.write_text(json.dumps(lookups, ensure_ascii=False))
    markets = sorted(m["value"] for m in lookups["marketList"])
    items = sorted(c["value"] for c in lookups["commodityNameList"])
    print(f"{len(markets)} markets, {len(items)} items", flush=True)

    days = [args.start + timedelta(i) for i in range((args.end - args.start).days + 1)]
    fresh_from = args.end - timedelta(args.refresh)
    todo = [d for d in days if d > fresh_from or not dam.day_path(d).exists()]
    total = 0
    for i, day in enumerate(todo, 1):
        rows = dam.fetch_day(session, day, markets, items)
        path = dam.day_path(day)
        if not rows and path.exists() and path.stat().st_size > 100:
            print(f"{day}: empty now but had data before, keeping the old copy", flush=True)
        else:
            dam.save_day(rows, day)
        total += len(rows)
        if i % 50 == 0 or i == len(todo):
            print(f"{i}/{len(todo)} days, {total:,} rows (last {day}: {len(rows)})", flush=True)
        time.sleep(args.pause)


if __name__ == "__main__":
    main()
