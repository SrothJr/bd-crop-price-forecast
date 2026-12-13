"""Write the dashboard's JSON files to dashboard/data/.

    uv run python scripts/build_weekly.py          # panel
    uv run python scripts/run_weekly_ranges.py     # track record (validation window)
    uv run python scripts/build_dashboard_data.py
"""

import argparse

import pandas as pd

from bdprice.dashboard import build, check, write
from bdprice.data import PROCESSED_DIR, ROOT


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="stop if the newest week is old or thin (used before publishing)")
    args = ap.parse_args()
    panel = pd.read_parquet(PROCESSED_DIR / "dam_weekly.parquet")
    results = pd.read_parquet(ROOT / "experiments" / "weekly_ranges" / "predictions_val.parquet")
    meta, items = build(panel, results)
    if args.check:
        check(meta, items, pd.Timestamp.today().normalize())
    out = ROOT / "dashboard" / "data"
    write(meta, items, out)
    size = sum(f.stat().st_size for f in out.rglob("*.json"))
    print(f"week {meta['week']}: {len(items)} items, {sum(len(i['series']) for i in items.values())} series, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
