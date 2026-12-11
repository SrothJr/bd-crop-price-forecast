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

## Setup

```bash
uv sync                               # create .venv and install dependencies
uv run python scripts/download_wfp.py # fetch the raw data into data/raw/
uv run jupyter lab                    # explore notebooks/
```

## Project layout

```
scripts/      data download and pipeline entry points
src/bdprice/  reusable cleaning, feature and model code
notebooks/    exploration and model experiments
data/         raw (git-ignored) and processed data
dashboard/    static web dashboard (deployed to GitHub Pages)
```

## License

Code: MIT. Data: see source licenses above.
