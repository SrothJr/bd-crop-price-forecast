# Bangladesh Crop Price Forecast

Forecasting monthly food and crop prices across Bangladeshi markets. The project covers data
collection, cleaning, exploratory analysis, forecasting models with backtesting, and a static dashboard
that updates automatically.

> 🚧 Work in progress.

## Data

- **WFP Bangladesh Food Prices**: monthly retail and wholesale prices from 1998 onward for 124 markets
  (rice, wheat flour, lentils, edible oils, vegetables, eggs, fish and more).
  Source: [Humanitarian Data Exchange](https://data.humdata.org/dataset/wfp-food-prices-for-bangladesh),
  World Food Programme, licensed CC BY-IGO.

- **DAM market prices** (Department of Agricultural Marketing, Government of Bangladesh): daily wholesale and
  retail prices from about 120 markets in all 8 divisions, from the public report pages of moa-services.com. Older monthly averages (2008–2023) for 15 items come from
  market.dam.gov.bd (`scripts/download_dam_old.py`, several hours).

- **TCB** (Trading Corporation of Bangladesh): daily retail prices for Dhaka city, from tcb.gov.bd.
- **World prices:** World Bank Pink Sheet; daily Brent oil from FRED.

## Setup

```bash
uv sync                               # create .venv and install dependencies
uv run python scripts/download_wfp.py # fetch the raw data into data/raw/
uv run python scripts/build_dataset.py # clean it into data/processed/
uv run python scripts/download_dam.py  # daily DAM market prices (first run: long; then incremental)
uv run python scripts/build_weekly.py  # weekly panel by item, division and price type
uv run pytest -q                      # run the tests
uv run python scripts/run_backtest.py --run gbm --gbm  # backtest baselines + model (validation window)
uv run python scripts/run_weekly_backtest.py --run weekly_models --models  # weekly backtest (validation window)
uv run python scripts/run_weekly_ranges.py # 80% price ranges and their coverage (validation window)
uv run python scripts/download_tcb.py      # second source: TCB prices for Dhaka city
uv run python scripts/fit_drivers.py       # oil effects for the what-if section (needs download_dam_old.py)
uv run python scripts/build_dashboard_data.py # forecasts → dashboard/data/ (after the two scripts above)
python3 -m http.server -d dashboard   # open http://localhost:8000
uv run python scripts/run_ablations.py # one-change-at-a-time model experiments
uv run jupyter lab                    # explore notebooks/
```

## Project layout

```
scripts/      data download and pipeline entry points
src/bdprice/  reusable cleaning, feature and model code
notebooks/    exploration and model experiments
tests/        pytest suite (cleaning rules, no-look-ahead checks, model sanity)
experiments/  backtest summaries (predictions are git-ignored)
data/         raw (git-ignored) and processed data
dashboard/    static web dashboard, English and Bangla (no build step)
```

## License

Code: MIT. Fonts in `dashboard/fonts/`: SIL Open Font License. Data: see source licenses above.
