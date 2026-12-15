# 🧅 What will it cost next week?

**Weekly food price forecasts for Bangladesh: 222 items, every division, in English and বাংলা.**

[![Live dashboard](https://img.shields.io/badge/live-dashboard-e0115f?style=flat-square)](https://srothjr.github.io/bd-crop-price-forecast/)
[![Updates](https://img.shields.io/badge/updates-twice%20a%20week-ffc42e?style=flat-square)](.github/workflows/update-dashboard.yml)
![Python](https://img.shields.io/badge/python-3.12-00535c?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-555?style=flat-square)

**→ [Open the dashboard](https://srothjr.github.io/bd-crop-price-forecast/)**

<p align="center">
  <img src="docs/demo.gif" alt="Picking an item, switching horizons, the price chart and the fuel section on the dashboard" width="70%">
</p>

The price of onions, chili or eggs in a Bangladeshi bazaar can jump in a week. Pick an item and the dashboard
shows today's typical price, a prediction for 1 to 8 weeks ahead, a range the price will most likely stay in, and
an honest record of how past predictions turned out. It runs for free, has no server, and refreshes itself every
Monday and Friday with the latest government market data.

<p>
  <img src="docs/dashboard-desktop.png" alt="Dashboard on a laptop: onion price today, next week's prediction, likely range and price history" width="68%">
  <img src="docs/dashboard-mobile.png" alt="The same dashboard on a phone" width="28%">
</p>

## What the data says

**1. For most foods, today's price is the best guess for next week.** Rice, lentils and oil barely move from
week to week, and no model beat "it stays the same" for them. That's a useful answer in itself, and the
dashboard says so instead of pretending to know more.

**2. Vegetables and spices are where a forecast helps.** Compared with simply taking today's price, the model
cuts the error by about 8% one week ahead and 7% two weeks ahead. Almost all of that gain comes from
vegetables and spices. Two signals do the work: whether the latest day's price differs from the week's
typical price, and wholesale prices, which tend to move before retail does.

**3. The ranges keep their promise.** Each range is built to hold the real price 8 times out of 10. On weeks
the model had never seen, it held 82–85% of the time, and it does so for most items, not just on average.

**4. World oil prices hardly reach the bazaar. Bangladesh's own fuel price hikes do.** Fifteen years of
prices show no reliable link to world crude oil, because the government sets pump prices and changes them
rarely. The big diesel hike of August 2022 (+42.5%) is another story: in the following months, eggs and
farm chicken cost 10–16% more than usual for that time of year, and rice about 5% more. None of the 10–14
normal years we compared came close.

**5. Price swings follow the calendar.** Harvests, the monsoon, Ramadan and Eid move vegetable prices far more
than any fuel or world-market effect we could measure.

## How well does it predict?

Everything below was measured once, on 1,606 price series over 25 weeks (June–December 2026) that played no
part in building the model. "Error" is how far the predicted price change was from the real one.

| Weeks ahead | Our prediction | Today's price as the guess | Range held the price |
|---:|---:|---:|---:|
| 1 | **2.1%** | 2.3% | 84% |
| 2 | **4.3%** | 4.6% | 84% |
| 4 | 7.3% | 7.6% | 82% |
| 8 | 8.6% (today's price) | 8.6% | 85% |

The model wins clearly at 1 and 2 weeks. At 4 weeks the difference could be luck, and at 8 weeks the
dashboard simply shows today's price, because the model didn't beat it.

## How it works

```mermaid
flowchart LR
  A["DAM market prices<br/>~120 markets, daily"] --> B["Clean & check<br/>typos, stale prices"]
  T["TCB (Dhaka) & WFP<br/>for comparison"] --> F
  B --> C["Weekly prices<br/>item × division"]
  C --> D["Forecast model<br/>+ 80% ranges"]
  H["2008–2023 history<br/>+ fuel price hikes"] --> E["Fuel study"]
  D --> F["Small JSON files"]
  E --> F
  F --> G["Static dashboard<br/>GitHub Pages"]
```

- **Data:** about 120 markets of the Department of Agricultural Marketing (DAM) report daily retail and
  wholesale prices. They are combined into one weekly price per item, division and price type.
- **Model:** a gradient-boosted tree model (scikit-learn), retrained at every update. It predicts how far the
  price will move away from the latest day's price.
- **Ranges:** built from past forecast errors and scaled to each item's own volatility, so tomatoes get wide
  ranges and rice gets narrow ones.
- **Updates:** a GitHub Actions job runs every Monday and Friday. It downloads only the new days, runs the
  tests, retrains, rebuilds the data and publishes the site. There is no server to maintain or pay for.

## Research notes: what I learned

The finished dashboard hides a lot of dead ends. These are the lessons that changed the outcome, roughly in
the order I hit them.

### Pick the right baseline before celebrating
- **The bar to beat was higher than it looked.** Early on, last week's price change seemed to predict the next
  one. But changes in weekly *averages* are correlated even when prices move completely at random
  (Working, 1960). Once the baseline used the latest *day's* price instead of the weekly average, most of the
  apparent skill vanished. Every model since has been judged against that stricter baseline.
- **"No change" is very hard to beat.** The first version forecast monthly prices from WFP data. No model,
  feature set or amount of history beat "the price stays the same" there. Ablation runs showed that simpler
  models did better than complex ones, and that 20 years of history did no better than 2.

### Measure the thing users care about
- **Markets come and go.** A plain average price jumps when a cheap market stops reporting. Forecasting that
  average would mean forecasting who reports, not what things cost. So the target is the price change
  *within the same markets*, which doesn't move when the market mix changes.
- **Averages hide failures.** One shared range for all items was right 80% of the time overall, but it held
  rice prices 99% of the time and vegetables only 52%. Results are always reported per item group.

### Keep the test honest
- **Freeze the rules before looking.** Validation (Jan–Jun 2026) and test (Jun–Dec 2026) windows were fixed in
  advance. Every design choice was made on validation. The test was run once, and it is now used up: any
  future change needs new weeks to be judged on.
- **Confidence intervals can be overconfident too.** With only 25 test weeks, few periods are truly
  independent. A simulation showed that the "95%" intervals at 8 weeks covered the truth only about half the
  time. That's why the wins are claimed at 1–2 weeks only.
- **No peeking in the cleaning code.** Every data-quality rule (typos, stale prices, thin weeks) uses only data
  up to that week, so the exact same code runs inside the backtest without leaking the future.
- **Watch the library defaults.** scikit-learn's early stopping holds out a random sample, which mixes past and
  future in a time series, so it is switched off. One regularisation setting quietly made the model underfit a
  clean trend; a test now guards against it.

### Find the real cause, not the convenient one
- **World oil was the wrong variable.** Bangladesh's pump prices are set by the government. Fitting food prices
  on world crude oil found "significant" effects only as often as chance would. The useful event was the
  domestic diesel hike itself.
- **Don't mistake seasons for shocks.** The fuel study compares each hike with the same months in normal
  years. Each normal year is also treated as a fake "hike" (a placebo test), to see how often an ordinary year
  moves as much.
- **Two sources that agree may be one source.** WFP's prices matched DAM's almost perfectly, most likely because
  WFP reuses DAM data. That agreement confirms nothing.
- **Hand-labelled "shock levels" sound good but don't work.** With a handful of big events in 20 years, such
  labels can't be learned, and labels assigned after seeing prices quietly leak the answer.

### Engineering lessons
- **Undocumented sources break quietly.** The DAM API returns nothing for date ranges, so it is queried day by
  day. The old portal averages any date range into one row, so history comes month by month. Each source got
  its own probe before any pipeline was built on it.
- **Fix security problems instead of switching checks off.** One government site doesn't send its full
  certificate chain. The fix was to add the missing certificate to the trusted bundle, never to disable
  verification.
- **Keep only what you need.** One endpoint also returns growers' names and phone numbers. The downloader keeps an
  explicit allow-list of fields and never stores the rest.
- **Say what you don't know.** The dashboard labels a range "very uncertain" when it is wider than half the
  price, shows each item's own track record, and says plainly when there's no data to answer a question.

## Limitations

- Prices are typical market prices for a division, not the price in one shop. Quality and variety differ.
- The detailed daily data starts in June 2025, so yearly seasonality and festivals aren't part of the forecast
  yet. They're the next thing to add, judged on weeks after December 2026.
- The fuel study rests on a few hikes, and 2022 also brought a falling taka and expensive animal feed. It
  describes what happened rather than predicting what the next hike will do.

## Data

- **DAM** (Department of Agricultural Marketing, Government of Bangladesh): daily retail and wholesale prices from
  about 120 markets in all 8 divisions, from the public report pages of moa-services.com. Monthly averages from
  2008–2023 for 15 items come from the older portal at market.dam.gov.bd.
- **TCB** (Trading Corporation of Bangladesh): daily retail prices for Dhaka city, from tcb.gov.bd.
- **WFP** Bangladesh Food Prices: monthly prices from 1998, via the
  [Humanitarian Data Exchange](https://data.humdata.org/dataset/wfp-food-prices-for-bangladesh) (CC BY-IGO).
- **World prices:** World Bank Pink Sheet and daily Brent crude oil from FRED.
- **Fuel price changes:** as reported by The Daily Star, The Financial Express, The Business Standard and the
  Centre for Policy Dialogue.

## Run it yourself

```bash
uv sync                                        # Python 3.12 environment
uv run pytest -q                               # 75 tests
uv run python scripts/download_dam.py          # daily DAM prices (first run is long, then incremental)
uv run python scripts/download_tcb.py          # TCB prices for Dhaka
uv run python scripts/download_wfp.py && uv run python scripts/build_dataset.py   # WFP monthly prices
uv run python scripts/build_weekly.py          # weekly prices by item, division and price type
uv run python scripts/build_dashboard_data.py  # forecasts → dashboard/data/
python3 -m http.server -d dashboard            # open http://localhost:8000
```

<details>
<summary>Experiments and studies</summary>

```bash
uv run python scripts/run_weekly_backtest.py --run weekly_models --models  # weekly models (validation window)
uv run python scripts/run_weekly_ranges.py                                 # 80% ranges and their coverage
uv run python scripts/download_dam_old.py                                  # 2008–2023 history (several hours, resumable)
uv run python scripts/fit_drivers.py                                       # world oil effects
uv run python scripts/fuel_hikes.py                                        # diesel-hike event study
uv run python scripts/run_backtest.py --run gbm --gbm                      # earlier monthly WFP models
uv run python scripts/run_ablations.py                                     # one-change-at-a-time experiments
```

Results: `experiments/weekly_models/`, `experiments/weekly_ranges/`, `experiments/fuel/`, `experiments/drivers/`.
</details>

```
scripts/      downloads and pipeline entry points
src/bdprice/  cleaning, features, models, backtests, studies, dashboard data
tests/        pytest suite (cleaning rules, no-look-ahead checks, model sanity)
experiments/  result summaries
notebooks/    exploration
dashboard/    the static site (plain HTML, CSS and JavaScript, no build step)
docs/         screenshots and demo
```

## License

Code: MIT. Fonts in `dashboard/fonts/`: SIL Open Font License. Data: see the sources above.
