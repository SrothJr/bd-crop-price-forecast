"""Build the processed datasets from data/raw/.

    uv run python scripts/build_dataset.py

Writes to data/processed/:
- prices_clean.parquet     retail rows, normalised, with quality flags (outliers already dropped)
- national_monthly.parquet one row per commodity/unit/month: median price, market count, coverage flags
- series_summary.csv       per item: history length and forecast origin (small, committed to git)
- fx_monthly.parquet       implied BDT/USD rate from 2010
"""

from bdprice.clean import clean_prices
from bdprice.data import PROCESSED_DIR, load_raw
from bdprice.panel import forecast_origin, implied_fx, national_panel, series_scope


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    raw = load_raw()
    clean = clean_prices(raw)
    panel = national_panel(clean)
    summary = (
        forecast_origin(panel)
        .merge(series_scope(clean), on=["commodity", "unit"], how="left")
        .fillna({"scope": "discontinued", "recent_markets": 0})
        .sort_values(["scope", "months_observed"], ascending=[True, False])
    )

    clean.to_parquet(PROCESSED_DIR / "prices_clean.parquet", index=False)
    panel.to_parquet(PROCESSED_DIR / "national_monthly.parquet", index=False)
    summary.to_csv(PROCESSED_DIR / "series_summary.csv", index=False)
    implied_fx(clean).to_frame().to_parquet(PROCESSED_DIR / "fx_monthly.parquet")

    retail = (raw["pricetype"] == "Retail").sum()
    print(f"raw rows {len(raw):,} | retail {retail:,} | clean {len(clean):,} "
          f"(dropped {retail - len(clean)} outliers) | stale-flagged {clean['is_stale'].sum():,}")
    print(f"national panel: {panel[['commodity', 'unit']].drop_duplicates().shape[0]} series, "
          f"{len(panel):,} rows, {(panel['n_markets'] == 0).sum()} gap months, "
          f"{panel['is_thin'].sum()} thin months blanked")
    print("scope:", summary["scope"].value_counts().to_dict())
    print(f"history: {(summary['months_observed'] >= 120).sum()} series with 10+ years, "
          f"{(summary['months_observed'] < 24).sum()} with < 24 months")


if __name__ == "__main__":
    main()
