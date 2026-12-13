"""Build the weekly DAM panel from the downloaded daily files.

    uv run python scripts/build_weekly.py

Writes data/processed/dam_market_week.parquet and dam_weekly.parquet (git-ignored).
"""

import json

from bdprice import dam
from bdprice.dam_weekly import build
from bdprice.data import PROCESSED_DIR


def main() -> None:
    days = dam.load_days()
    long, mw, panel = build(days, json.loads(dam.LOOKUPS.read_text()))
    mw.to_parquet(PROCESSED_DIR / "dam_market_week.parquet", index=False)
    panel.to_parquet(PROCESSED_DIR / "dam_weekly.parquet", index=False)
    print(f"days {days['date'].min():%Y-%m-%d} → {days['date'].max():%Y-%m-%d}, {len(days):,} raw rows")
    print(f"dropped: spread {long['bad_spread'].mean():.2%}, outliers {long['is_outlier'].mean():.2%}")
    print(f"weeks {panel['week'].nunique()} ({panel['week'].min():%Y-%m-%d} → {panel['week'].max():%Y-%m-%d}), "
          f"{panel.groupby(['commodity_id', 'base_unit', 'price_type', 'division']).ngroups:,} series")


if __name__ == "__main__":
    main()
