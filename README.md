# Bangladesh Crop Price Forecast

**What will onions, rice or soybean oil cost next week?** This project forecasts weekly bazaar prices for
222 food items across Bangladesh's divisions, 1 to 8 weeks ahead. Each forecast comes with a calibrated
80% price range and an honest track record. It runs as a free static dashboard in English and Bangla that
updates itself twice a week.

**Live dashboard: https://srothjr.github.io/bd-crop-price-forecast/**

<p>
  <img src="docs/dashboard-desktop.png" alt="Dashboard on a laptop: onion price today, next week's prediction, likely range and price history" width="68%">
  <img src="docs/dashboard-mobile.png" alt="The same dashboard on a phone" width="28%">
</p>

## What the dashboard shows

- **Today's price** for an item, by division and by retail or wholesale. This is the typical price across the
  markets that reported that week.
- **A prediction for 1, 2, 4 or 8 weeks ahead, with an 80% likely range.** Each item also shows how its past
  forecasts went, for example "the price landed inside the range 22 of 25 times".
- **Price history** with past predictions and ranges drawn next to what actually happened.
- **A second and third source** for comparison: TCB's Dhaka city prices and WFP's monthly prices.
- **"Does fuel make food dearer?"** What 15 years of prices say about this kind of item after Bangladesh's
  diesel price hikes, and what its price did after the 2026 hikes.
- **Where it is cheapest:** the latest price in each division.

## Results

The models were tested once on a held-out window that played no part in any design decision: forecasts made
from 2026-06-18, for target weeks up to 2026-12-10, on 1,606 division series. Error is the mean absolute
error of the predicted price change, in %.

| Weeks ahead | Model | Latest day's price | Last week's price | Model vs latest day (95% CI) |
|---:|---:|---:|---:|:---|
| 1 | **2.11%** | 2.30% | 3.05% | −0.19 pts (−0.28 to −0.10) |
| 2 | **4.29%** | 4.61% | 5.16% | −0.31 pts (−0.49 to −0.16) |
| 4 | 7.25% | 7.60% | 7.88% | not significant |
| 8 | 8.39% | 8.59% | 8.68% | not significant, so the dashboard shows the latest price |

- The bar to beat is **the latest day's price**, which is what a shopper already sees. The model beats it
  1–2 weeks ahead. Almost all of the gain comes from vegetables and spices. Staples like rice and lentils are
  so sticky that no model beats "no change".
- **The 80% ranges are calibrated:** they covered 83.9 / 83.5 / 82.0 / 85.1% of outcomes at 1 / 2 / 4 / 8
  weeks.
- The dashboard uses the model only where it won on test, and the latest price everywhere else.

Full tables: `experiments/weekly_models/summary_test.md` and `experiments/weekly_ranges/summary_test.md`.

## Method

**Data pipeline.** Daily prices from about 120 DAM markets are cleaned and aggregated into an
item × unit × price type × division weekly panel. Typos are caught with peer-median outlier checks. Stale
runs, where a market reports the same number for weeks, are flagged. Every cleaning rule is *as-of safe*:
a row's flags depend only on data up to that week, so the same code runs inside the backtest without
leaking the future.

**Target.** The log change in price over the next *h* weeks, measured only over markets that reported at
both ends. Markets join and leave the reports, and a plain average would treat that as a price move.

**Model.** One gradient-boosted tree model per horizon (`HistGradientBoostingRegressor`), refit at every
forecast week, pooled over all items. Its signals are recent same-market changes for:
- the division itself;
- all other divisions, leave-one-out, so a series' own noise doesn't leak in;
- the item's wholesale price, which tends to move before retail;
- the gap between the latest day and the week's median.

**Ranges.** Quantiles of past forecast errors, each divided by the series' own typical weekly move, then
scaled back up. A short series borrows the typical move of its item group. One pooled range is right on
average but too wide for rice and too narrow for tomatoes. Quantile gradient boosting gave narrower ranges,
but more individual series ended up badly covered. The scaled method left the fewest series badly covered (0.5%
covered less than 60% of the time at 1 week, against 1.4% for boosting). That matters more to someone
checking one item.

**Evaluation.**
- **Rolling-origin backtest.** At each forecast week the models see only data up to that week.
- **Separate validation and test windows**, with a purged boundary between them.
- **Paired comparisons** against the simple baselines, with block-bootstrap confidence intervals. A model
  counts as "better" only when the interval excludes zero.
- **A single test run.** All design choices were frozen on the validation window first.

**Fuel hikes.** World oil prices turned out to be the wrong driver: Bangladesh's pump prices are set by the
government and change rarely, in steps. Monthly oil elasticities fitted on 2008–2023 were no more often
significant than chance. The event is therefore the domestic diesel hike itself (2011, 2013, Nov 2021,
Aug 2022, plus the 2016 cut). For each hike, prices from the month before to 1–3 months after are compared with
the same calendar months in years with no fuel price change, so the season is not counted as the hike. Each clean
year also serves as a placebo "hike", which shows how often a normal year moves as much.
- After the 42.5% hike of August 2022, eggs and farm chicken rose 10–16% more than usual over 1–3 months, and
  rice about 5% more in the first month. No clean year moved that much, in retail or wholesale prices.
  2022 also brought a falling taka and expensive imported feed, so not all of it was fuel.
- Lentils, soybean oil, vegetables and spices showed nothing beyond their seasonal swings, and the smaller
  hikes left no clear mark.

Full tables: `experiments/fuel/summary.md` (`scripts/fuel_hikes.py`).

**Earlier monthly work.** The project started as a monthly model on WFP data (`scripts/run_backtest.py`,
`experiments/gbm/`). There the latest price was hard to beat: with one point a month, a year of test data is
only 12 forecasts per series. Weekly DAM data is shorter, from mid-2025, but it gives many more forecasts to
test on, and it is the cadence shoppers care about.

## Data

- **DAM market prices** (Department of Agricultural Marketing, Government of Bangladesh): daily wholesale and
  retail prices from about 120 markets in all 8 divisions, from the public report pages of moa-services.com.
  Older monthly averages (2008–2023) for 15 items come from market.dam.gov.bd (`scripts/download_dam_old.py`,
  several hours).
- **TCB** (Trading Corporation of Bangladesh): daily retail prices for Dhaka city, from tcb.gov.bd.
- **WFP Bangladesh Food Prices**: monthly retail and wholesale prices from 1998 onward for 124 markets.
  Source: [Humanitarian Data Exchange](https://data.humdata.org/dataset/wfp-food-prices-for-bangladesh),
  World Food Programme, licensed CC BY-IGO.
- **World prices:** World Bank Pink Sheet; daily Brent oil from FRED.

## How it updates

The GitHub Actions workflow `.github/workflows/update-dashboard.yml` runs on Mondays and Fridays. It runs the
tests, downloads only the days that are new (the raw data is cached), refits the models, writes the forecast
JSON and deploys the static site to GitHub Pages. There is no server, so nothing can go to sleep, and it costs
nothing to run.

## Run it yourself

```bash
uv sync                                     # create .venv and install dependencies
uv run pytest -q                            # run the tests
uv run python scripts/download_dam.py       # daily DAM prices (first run is long, then incremental)
uv run python scripts/download_tcb.py       # TCB prices for Dhaka city
uv run python scripts/download_wfp.py       # WFP monthly prices
uv run python scripts/build_weekly.py       # weekly panel by item, division and price type
uv run python scripts/download_dam_old.py    # monthly history 2008-2023 (several hours, resumable)
uv run python scripts/fit_drivers.py        # world oil effects (needs the history above)
uv run python scripts/fuel_hikes.py         # diesel-hike event study for the fuel section
uv run python scripts/build_dashboard_data.py  # forecasts → dashboard/data/
python3 -m http.server -d dashboard         # open http://localhost:8000
```

Experiments:

```bash
uv run python scripts/run_weekly_backtest.py --run weekly_models --models  # weekly models (validation window)
uv run python scripts/run_weekly_ranges.py                                 # 80% ranges and their coverage
uv run python scripts/build_dataset.py && uv run python scripts/run_backtest.py --run gbm --gbm  # monthly WFP models
uv run python scripts/run_ablations.py                                     # one-change-at-a-time experiments
uv run jupyter lab                                                         # explore notebooks/
```

## Project layout

```
scripts/      data download and pipeline entry points
src/bdprice/  cleaning, features, models, backtests, dashboard data
notebooks/    exploration and model experiments
tests/        pytest suite (cleaning rules, no-look-ahead checks, model sanity)
experiments/  backtest summaries (predictions are git-ignored)
dashboard/    static web dashboard, English and Bangla (no build step)
docs/         screenshots
```

## License

Code: MIT. Fonts in `dashboard/fonts/`: SIL Open Font License. Data: see the source licenses above.
