"""Generate notebooks/01_eda.ipynb from the cell list below.

Keeping the notebook source in a plain .py file makes diffs readable. Rebuild and execute with:

    uv run python scripts/build_eda_notebook.py
    uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_eda.ipynb
"""

from pathlib import Path

import nbformat as nbf

OUT = Path(__file__).resolve().parents[1] / "notebooks" / "01_eda.ipynb"

cells: list[tuple[str, str]] = []


def md(text: str) -> None:
    cells.append(("md", text.strip()))


def code(text: str) -> None:
    cells.append(("code", text.strip()))


# ---------------------------------------------------------------------------
md("""
# 01 · Exploratory data analysis: WFP Bangladesh food prices

**Goal:** understand the data well enough to decide (a) how to clean it and (b) which series can be
forecast at all. EDA tells you what the cleaning and modelling code has to handle; it is not there to make pretty charts.

Each section asks one question, answers it with code, and ends with a **Finding** in bold.
The last section collects the findings into decisions for `src/bdprice/`.

> 📘 **Pattern** boxes explain a general habit that is worth reusing in other projects.
""")

md("## 0 · Setup")
code("""
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path.cwd().resolve().parent if Path.cwd().name == "notebooks" else Path.cwd().resolve()
RAW = ROOT / "data" / "raw"

pd.set_option("display.max_columns", 30)
pd.set_option("display.width", 160)

# Fixed colours per commodity: the same commodity keeps the same colour in every chart.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]
INK, INK_2, GRID = "#191919", "#666666", "#e6e6e6"
sns.set_theme(style="white", rc={
    "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "lines.linewidth": 2, "figure.dpi": 110, "axes.titlelocation": "left",
    "axes.titleweight": "bold", "axes.titlecolor": INK,
})
""")

# ---------------------------------------------------------------------------
md("""
## 1 · Load and check the raw file

> 📘 **Pattern: check the data before you trust what the docs say about it.**
> `PLAN.md` says row 2 of the CSV holds HXL tags (`#date`, `#adm1+name`, ...) and must be skipped.
> HDX files often have that row, but the file is regenerated on every download. Check the file you
> actually have, and make the loader **detect** the row instead of always skipping it. If you always
> skip row 2 and the HXL row is gone, you silently drop one real observation.
""")
code("""
first_rows = pd.read_csv(RAW / "wfp_food_prices_bgd.csv", nrows=3)
first_rows
""")
code("""
def load_prices(path: Path = RAW / "wfp_food_prices_bgd.csv") -> pd.DataFrame:
    \"\"\"Read the WFP price CSV, dropping the HXL tag row only if present.\"\"\"
    df = pd.read_csv(path)
    if df.iloc[0].astype(str).str.startswith("#").any():
        df = df.iloc[1:].reset_index(drop=True)
    df["date"] = pd.to_datetime(df["date"])
    df["price"] = pd.to_numeric(df["price"])
    return df

df = load_prices()
print(df.shape)
df.dtypes
""")
md("""
**Finding:** this download has **no HXL row**. All 34,490 rows are data. Types parse cleanly: no
missing values (next cell), one currency (BDT), and every date falls on the **15th**. WFP stores a
*monthly* price on a mid-month date. It is not a daily observation.
""")
code("""
print("missing values per column:", df.isna().sum().sum())
print("day-of-month values:", df["date"].dt.day.unique())
print("currencies:", df["currency"].unique())
print("date range:", df["date"].min().date(), "->", df["date"].max().date())
""")

# ---------------------------------------------------------------------------
md("""
## 2 · What does one row mean? (the *grain*)

> 📘 **Pattern: find the grain first.** The grain is the set of columns that uniquely identifies a row.
> Every later step (pivots, joins, lags, "one series per ...") depends on it. If you get it wrong,
> a pivot silently averages duplicates or a lag jumps between two different series.
>
> Test a candidate key with `df.duplicated(key).sum() == 0`.
""")
code("""
KEY = ["date", "market", "commodity", "unit", "pricetype"]
print("duplicates on", KEY, "->", df.duplicated(KEY).sum())
print("duplicates without unit ->", df.duplicated(["date", "market", "commodity", "pricetype"]).sum())
print("duplicates without pricetype ->", df.duplicated(["date", "market", "commodity", "unit"]).sum())
""")
md("""
**Finding:** one row = **one monthly price for one (market, commodity, unit, price type)**.
`unit` and `pricetype` are both part of the key: the same commodity in the same market can appear
as a `100 KG` wholesale price *and* a `KG` retail price. So a **series** is
`(market, commodity, unit, pricetype)`.
""")

# ---------------------------------------------------------------------------
md("## 3 · Categorical columns: what are we mixing?")
code("""
for col in ["pricetype", "unit", "priceflag", "category"]:
    print(df[col].value_counts().to_string(), "\\n")
""")
md("""
**Findings:**
- **97.5% Retail.** Wholesale is only 867 rows, all at the old single `Dhaka` market and all in `100 KG`.
  → We forecast **retail** prices; wholesale is too thin.
- **Units are mixed:** `KG`, `L`, `1 piece`, `100 KG`, `500 G`, `12 KG` ... Never compare prices across units.
  Within retail, the main commodities each use a single unit, so for those the unit is constant.
- **`priceflag`:** `actual` = a price collected in a market; `aggregate` = WFP computed it from
  sub-market or weekly data. About 27% are aggregates. They are still valid prices; we keep the flag
  as a column and do not filter on it.
""")

# ---------------------------------------------------------------------------
md("""
## 4 · Coverage over time

> 📘 **Pattern: count before you average.** A national average price over time looks like one clean
> line, but if the *set of markets* behind it changes, the line can move only because the mix changed.
> Always plot **how many** markets/commodities stand behind each point first.
""")
code("""
yearly = df.groupby(df["date"].dt.year).agg(
    rows=("price", "size"), markets=("market", "nunique"), commodities=("commodity", "nunique")
)
fig, axes = plt.subplots(1, 3, figsize=(13, 3.2), sharex=True)
for ax, col in zip(axes, yearly.columns):
    ax.bar(yearly.index, yearly[col], color=SERIES[0], width=0.8)
    ax.set_title(f"{col} per year")
fig.tight_layout()
yearly.T
""")
md("""
**Finding: the dataset is three different datasets stacked on top of each other.**

| Period | Markets | Commodities | What it is |
|---|---|---|---|
| 1998–2003 | 1 (`Dhaka`) | 2 | Wholesale rice and wheat only |
| 2004–2019 | ~7 | ~6–8 | The 6 **division** markets + Dhaka, staple foods |
| 2020–2023 | ~65 | 4–6 | Switch to **district (Sadar)** markets, staples only |
| 2024– | ~65–114 | ~67 | Same district markets, **many more commodities** (vegetables, eggs, meat, fish...) |

Only the 4 staples go back far enough for seasonal models. The vegetables etc. have about 2 years,
which is too short to learn seasonality from per series.
""")

# ---------------------------------------------------------------------------
md("""
## 5 · Markets: three different kinds

Market names give away their type: `... Division` markets are aggregates for a whole division
(2004–2020). `... Sadar` and named upazila markets are towns (2020+). A few markets are in the
**Rohingya response area** (Ukhia, Teknaf, Bhashan Char, Cox's Bazar), where WFP has run its biggest
operation since 2017. Prices there may behave differently from the rest of the country.
""")
code("""
RESPONSE_AREA = {"Ukhia Market", "Teknaf Market", "Bhashan Char", "Cox`s Bazar Sadar"}

def market_type(name: str) -> str:
    if name.endswith("Division"):
        return "division"
    if name in RESPONSE_AREA:
        return "response area"
    if name == "Dhaka":
        return "dhaka (legacy)"
    return "district / upazila"

df["market_type"] = df["market"].map(market_type)
df.groupby("market_type").agg(
    markets=("market", "nunique"), rows=("price", "size"), first=("date", "min"), last=("date", "max")
)
""")
md("""
**Finding:** division markets stop in mid-2020 (apart from one stray 2026 milk row) and district markets start then. There is **no market
that runs through the whole period**, so a single long per-market series does not exist. To get a long
history we need a **national** series (median across markets per month). That works only if we watch
out for the change in market mix (section 9).
""")

md("""
### 5b · Messy market names

> 📘 **Pattern: normalise keys before you group by them.** Bangla place names have several English
> spellings. If two spellings of one market stay separate, each half looks like a series with a gap.
""")
code("""
import difflib

info = df.groupby("market").agg(admin2=("admin2", "first"), market_id=("market_id", "first"),
                                first=("date", "min"), last=("date", "max"), rows=("price", "size"))

def similar_pairs(names, cutoff=0.8):
    return sorted({tuple(sorted((a, b))) for a in names
                   for b in difflib.get_close_matches(a, names, n=3, cutoff=cutoff) if a != b})

# Attempt 1: compare every market name with every other one
naive = similar_pairs(list(info.index))
print(f"naive matching: {len(naive)} candidate pairs, e.g.")
for a, b in naive[:6]:
    print(f"   {a:18s} ({info.loc[a, 'admin2']:13s}) ~ {b:18s} ({info.loc[b, 'admin2']})")
""")
code("""
# Attempt 2: only compare names inside the same district (admin2)
blocked = [p for _, g in info.groupby("admin2") for p in similar_pairs(list(g.index))]
info.loc[[m for p in blocked for m in p]]
""")
md("""
**Finding:** naive fuzzy matching gives **mostly false positives**: `Faridpur Sadar ~ Gazipur Sadar`
(the shared "Sadar" inflates the similarity score), and `Amtali ~ Amtoli` are really two towns in
different districts (Barguna and Brahmanbaria). Comparing only **within the same district**
(*blocking*, a standard record-linkage trick) leaves one real pair: `Sirajgonj Sadar` (2020-07 → 2026-01)
and `Sirajganj Sadar` (from 2026-09). One stops, the other starts, same district. WFP renamed the market
and gave it a **new `market_id`**, so the id does not help either.

> 📘 **Pattern:** fuzzy matching only *suggests* candidates; **a human decides**. Save the decisions as an
> explicit dict in `src/bdprice/` (`{"Sirajganj Sadar": "Sirajgonj Sadar"}`). Do not run fuzzy logic inside
> the pipeline. Its results change when new names show up.
""")

# ---------------------------------------------------------------------------
md("""
## 6 · Which series are long enough to forecast?

A useful rule of thumb: you need **at least 2–3 full years** of monthly data to estimate yearly
seasonality, and more for a meaningful backtest (training window + several test origins).
""")
code("""
retail = df[df["pricetype"] == "Retail"]
series = retail.groupby(["commodity", "unit"]).agg(
    rows=("price", "size"), markets=("market", "nunique"), first=("date", "min"), last=("date", "max")
)
series["months"] = retail.groupby(["commodity", "unit"])["date"].nunique()
series.sort_values("months", ascending=False).head(15)
""")
md("""
**Finding:** four retail staples cover 2004/05 → 2026 (~250 months):
**Rice (coarse), Wheat flour, Lentils (masur), Oil (palm)**. Everything else starts in 2024.
These four are the **core forecasting targets**. The 2024+ commodities can still go on the dashboard
(latest prices, map), and later into a *global* model that learns across many short series.
""")
code("""
CORE = ["Rice (coarse)", "Wheat flour", "Lentils (masur)", "Oil (palm)"]
COLOR = dict(zip(CORE, SERIES))
core = retail[retail["commodity"].isin(CORE)].copy()
core.groupby("commodity")["unit"].unique()
""")

# ---------------------------------------------------------------------------
md("""
## 7 · Outliers and data-entry errors

> 📘 **Pattern: judge a value against its peers, not against a global threshold.** 200 BDT is
> normal for lentils and absurd for rice. Compare each price with the **median of the same commodity,
> unit and month across markets**. A ratio far from 1 is suspicious. The median is robust: one wild
> value barely moves it, while a mean would be dragged along.
""")
code("""
r = retail.copy()
grp = r.groupby(["commodity", "unit", "date"])["price"]
r["peer_median"] = grp.transform("median")
r["peers"] = grp.transform("size")
r["ratio"] = r["price"] / r["peer_median"]
r = r[r["peers"] >= 5]  # a median of 2 values is not a reliable reference

print(r["ratio"].describe(percentiles=[0.001, 0.01, 0.5, 0.99, 0.999]).round(2).to_string())
suspects = r[(r["ratio"] > 3) | (r["ratio"] < 1 / 3)]
print(f"\\n{len(suspects)} suspects out of {len(r)} rows ({len(suspects) / len(r):.2%})")
cols = ["date", "market", "commodity", "unit", "price", "peer_median", "ratio"]
suspects[cols].sort_values("date").round({"price": 2, "peer_median": 2, "ratio": 2})
""")
md("""
**Finding:** 98% of prices are within 0.65–1.5× the peer median, so the data is mostly clean.
The 23 extreme cases look like entry errors:
- **Extra digits / shifted decimal:** sugar 5,804 BDT/kg in Chittagong (peer median ≈117), broiler 3,473 BDT/kg,
  palm oil 680 BDT/L, lentils 11 BDT/kg.
- **Unit mix-up:** brown egg 375 BDT "per piece" in Jamalpur. That is a tray price, not one egg.
- **A whole market-month on another scale:** Patuakhali Sadar, 2025-03: *every* commodity is at about 0.16×.
  This is a batch error, not a price movement.

→ Cleaning rule: flag `ratio > 3 or < 1/3` (with ≥ 5 peers) and **drop**. These are too few (0.08%) to
be worth repairing. A ratio works better than a z-score here: price spreads differ by commodity, and the
ratio needs no distributional assumption.
""")

md("""
### 7b · Frozen values

Rajshahi potatoes appear three times above at exactly **62.50**. A price that never moves is a second
kind of error: the enumerator, or a form default, **carries the last value forward**.

> 📘 **Pattern: run-length check.** Group a series into runs of identical consecutive values
> (`diff().ne(0).cumsum()` gives every run an id). Count the long runs.
""")
code("""
key = ["market", "commodity", "unit"]
s = retail.sort_values("date").copy()
s["run_id"] = s.groupby(key)["price"].diff().ne(0).groupby([s[k] for k in key]).cumsum()
runs = (s.groupby(key + ["run_id"])
          .agg(length=("price", "size"), price=("price", "first"), start=("date", "min"), end=("date", "max"))
          .reset_index())
long_runs = runs[runs["length"] >= 6].sort_values("length", ascending=False)
print(f"{len(long_runs)} runs of ≥ 6 identical consecutive prices, covering {long_runs['length'].sum()} rows")
long_runs.drop(columns="run_id").head(10)
""")
md("""
**Finding:** about 300 frozen runs, many of them in the core staples (e.g. Thakurgaon lentils at 112.50
for 26 months while the national median fell from about 110 to about 90). Some prices are genuinely sticky (salt), but most
of these are carried-forward values. A single market's series is therefore **not reliable** for
forecasting. The **national median** across ~60 markets dilutes them. → Add an `is_stale` flag (run ≥ 6)
and exclude those rows from per-market modelling.
""")

# ---------------------------------------------------------------------------
md("""
## 8 · National price history of the four staples

We use the **median across markets** per month, after dropping the suspects. The median is robust to the
remaining odd markets.
""")
code("""
clean_core = core.drop(index=suspects.index, errors="ignore")
national = clean_core.groupby(["date", "commodity"])["price"].median().unstack()[CORE]
n_markets = clean_core.groupby(["date", "commodity"])["market"].nunique().unstack()[CORE]

def plot_lines(frame, title, ylabel, ax=None, logy=False):
    ax = ax or plt.subplots(figsize=(12, 4.2))[1]
    ends = []
    for c in frame.columns:
        s = frame[c].dropna()
        ax.plot(s.index, s.values, color=COLOR[c], label=c)
        ends.append((c, s.index[-1], s.values[-1]))
    if logy:
        ax.set_yscale("log")
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.margins(x=0.08)
    # Direct labels at line ends, pushed apart in screen pixels so they never overlap.
    # Axis limits are computed lazily, so fix them first or the pixel positions are wrong.
    ax.autoscale_view()
    ax.set_ylim(ax.get_ylim())
    to_px, to_data = ax.transData, ax.transData.inverted()
    placed = []
    for c, x, y in sorted(ends, key=lambda e: e[2]):
        px = to_px.transform((mdates.date2num(x), y))
        if placed and px[1] - placed[-1] < 16:
            px[1] = placed[-1] + 16
        placed.append(px[1])
        ax.annotate(c, (x, to_data.transform(px)[1]), xytext=(6, 0), textcoords="offset points",
                    va="center", color=INK, fontsize=9)
    return ax

ax = plot_lines(national, "National median retail price (BDT per kg / litre)", "BDT")
ax.axvline(pd.Timestamp("2020-07-01"), color=INK_2, ls="--", lw=1)
ax.text(pd.Timestamp("2020-08-01"), ax.get_ylim()[1] * 0.95, "division → district markets",
        color=INK_2, fontsize=8, va="top")
plt.show()
""")
md("""
**Findings:**
- Prices rose **2.5–4×** over 20 years, with two big shocks: the **2007–08 global food crisis**
  (palm oil 39 → 85 BDT/L, rice 16 → 30 BDT/kg in yearly averages) and **2021–23** (edible oil
  around the Ukraine war and Indonesia's export ban; wheat flour from 35 to 61 BDT/kg).
- The sharp spikes in late 2025 are **not real**. Section 9 explains why.
- Shocks are **commodity-specific**: lentils peaked in 2016 while oil fell. A model needs a
  separate level per commodity.
- The series are **non-stationary** (there is a trend and the level shifts). That is why we model
  **changes or ratios** (e.g. log-returns, ratio to last value) more than raw levels, and why seasonal
  naive is a strong baseline.
""")

md("""
> 📘 **Pattern: use a log scale (or log returns) for prices.** A 10 BDT rise means a lot at 30 BDT and
> little at 150 BDT. On a log axis, equal *percentage* moves have equal height, so the two crises become
> comparable. Forecast errors in % (MAPE/sMAPE) follow the same logic.
""")
code("""
plot_lines(national, "Same data, log scale: equal height = equal % change", "BDT (log)", logy=True)
plt.show()
""")

# ---------------------------------------------------------------------------
md("""
## 9 · Gaps, and is the 2020 market switch a break in the series?
""")
code("""
full_idx = pd.date_range("2005-10-15", national.index.max(), freq="MS") + pd.Timedelta(days=14)
gaps = national.reindex(full_idx).isna()
print("missing months since 2005-10 per commodity:\\n", gaps.sum().to_string())

fig, ax = plt.subplots(figsize=(12, 2.4))
ax.imshow(gaps.T.values, aspect="auto", cmap=plt.matplotlib.colors.ListedColormap(["#cce3fd", "#0e3d7e"]),
          extent=[0, len(full_idx), len(CORE), 0], interpolation="nearest")
ax.set_yticks(np.arange(len(CORE)) + 0.5, CORE)
ticks = [i for i, d in enumerate(full_idx) if d.month == 1 and d.year % 2 == 0]
ax.set_xticks(ticks, [full_idx[i].year for i in ticks])
ax.set_title("Missing months (dark = no price that month)")
ax.grid(False)
plt.show()
""")
code("""
# Markets behind each national median value
ax = plot_lines(n_markets, "Number of markets behind each monthly median", "markets")
plt.show()
""")
md("""
Look at the late-2025 and 2026 drops: in **Nov 2025 only ~4 markets** reported (usually ~50), and the
last two months are still being filled in. The median of 4 markets is not the same statistic as the
median of 50. Those months cause the palm-oil and wheat-flour **spikes in late 2025** in the section 8 chart.
These are artifacts, not price moves.

> 📘 **Pattern: a minimum-coverage rule (and the "ragged edge").** An aggregate is only valid if enough
> units stand behind it. Compare each month's market count with the *typical* count around it (a rolling
> median). The most recent months of almost any collected dataset are incomplete. If you forecast from a
> half-reported month, the error is in the data, not the model.
>
> **Choosing the threshold is a judgement call, so look at the counts before you pick one.** My first try
> was "blank if < 50% of typical". It also blanked rice in **every Jan–Apr of 2021–23**, when rice is
> collected in only 7–18 of ~45 markets. That is a reporting schedule, and a median of 7+ markets is still
> usable. Blanking the same calendar months each year would also distort the seasonality estimate in
> section 10. The broken months look different: **≤ 4 markets out of ~40**, or 1 out of 6.
""")
code("""
typical = n_markets.rolling(13, center=True, min_periods=1).median()
# "Lost almost all its usual markets": < 15% of typical, or ≤ 2 markets where ≥ 5 is normal
thin = (n_markets < 0.15 * typical) | ((n_markets <= 2) & (typical >= 5))
print("months blanked for thin coverage (markets that month / typical):")
for c in CORE:
    print(f"  {c:16s}", [f"{d:%Y-%m} ({n_markets.loc[d, c]:.0f}/{typical.loc[d, c]:.0f})" for d in thin.index[thin[c]]])

monthly_idx = pd.date_range(national.index.min(), national.index.max(), freq="MS") + pd.Timedelta(days=14)
national = national.mask(thin).reindex(monthly_idx)
last_complete = national.dropna(how="any").index.max()
national = national.loc[:last_complete]
print("last month with all four staples:", last_complete.date())

ax = plot_lines(national, "National median after the coverage rule (used from here on)", "BDT")
plt.show()
""")
md("""
Does the national level **jump** because the market set changed? A tempting check is "the 6 months
before the switch vs the 6 months after":
""")
code("""
switch = pd.Timestamp("2020-07-15")
w = clean_core[(clean_core["date"] >= "2020-01-01") & (clean_core["date"] < "2021-01-01")]
w = w.assign(half=np.where(w["date"] < switch, "Jan–Jun 2020", "Jul–Dec 2020"))
w.pivot_table(index="commodity", columns="half", values="price", aggfunc="median").round(1)
""")
md("""
Rice jumps from 33.5 to 42.5 (+27%). Is that the market switch? **We can't tell from this table**:
it changes the market set *and* the time period at once, and 2020 is the COVID lockdown year.

> 📘 **Pattern: compare on the overlap.** To check whether two sources measure the same thing, compare
> them **in the same months**. Then time cannot explain the difference. Division and district markets
> both reported in May–Jul 2020:
""")
code("""
overlap = clean_core[clean_core["date"].between("2020-05-01", "2020-07-31")]
overlap = overlap[overlap["market_type"].isin(["division", "district / upazila"])]
(overlap.pivot_table(index=["commodity", "date"], columns="market_type", values="price", aggfunc="median")
        .round(1).rename(columns=str))
""")
md("""
**Findings:**
- On the overlap months the two market sets mostly agree within ~5% (the largest gap is palm oil in July
  2020, 9%), and the differences go in both directions. **The switch is not a systematic break.** The rice jump was a real price rise during the 2020 lockdown. So a single national
  median series 2005 → 2026 is **usable**. We still keep a `regime` column (pre/post 2020-07) for the backtest.
- Gaps are **short and scattered** (≤ 6 months per commodity in 20 years). Interpolating gaps of 1–2
  months is fine; longer gaps stay missing.
- The odd rice dip in **April 2020 (22.5 BDT**, between 32.5 and 39) came from **a single market**
  reporting during the lockdown. The coverage rule above blanks it. The peer-ratio rule from section 7
  could not catch it: with one market there are no peers.
""")

# ---------------------------------------------------------------------------
md("""
## 10 · Seasonality

> 📘 **Pattern: remove the trend before you look for seasonality.** If you average raw prices by
> calendar month, inflation makes later months look more expensive and the result is mostly trend.
> Divide each price by its **centred 12-month rolling mean** first. What remains is the seasonal +
> irregular part, and averaging that by month shows the seasonal shape.
""")
code("""
logp = np.log(national.interpolate(limit=2))
trend = logp.rolling(12, center=True, min_periods=10).mean()
detrended = (logp - trend).dropna(how="all")
seasonal = np.expm1(detrended.groupby(detrended.index.month).mean()) * 100  # % above/below trend

fig, axes = plt.subplots(1, 4, figsize=(14, 3.2), sharey=True)
months = list("JFMAMJJASOND")
for ax, c in zip(axes, CORE):
    vals = seasonal[c]
    ax.bar(range(12), vals, color=COLOR[c], width=0.75)
    ax.axhline(0, color=INK_2, lw=0.8)
    ax.set_xticks(range(12), months)
    ax.set_title(c, fontsize=10)
axes[0].set_ylabel("% vs 12-month trend")
fig.suptitle("Average seasonal pattern (2005–2026)", x=0.01, ha="left", fontweight="bold")
fig.tight_layout()
plt.show()
seasonal.round(1).T
""")
code("""
# How strong is seasonality compared with everything else?
# Share of detrended variance explained by the month-of-year mean.
resid = detrended - detrended.groupby(detrended.index.month).transform("mean")
strength = 1 - resid.var() / detrended.var()
strength.round(2).rename("seasonal share of detrended variance")
""")
md("""
**Findings (this went against my expectations, which is the point of checking):**
- Seasonality is **weak for all four staples**: about ±2% around the trend, and only about **5–15%** of the
  detrended variation is explained by the calendar month.
- **Rice** shows the expected harvest signal: lowest in **May–Jun** as the **Boro** harvest (the biggest
  rice crop) reaches markets, and highest in Feb–Mar, the lean months before it.
- **Wheat flour** has the strongest pattern: cheaper Jun–Aug, dearer Nov–Mar. Most of it is imported, so this
  probably reflects import and world-market timing more than the small domestic harvest.
- Compared with the trend moves (tens of %), the seasonal effect is minor. For 1–3 month forecasts the
  **recent level and momentum** will matter most. So *last value* is likely a harder baseline to beat than
  *seasonal naive*, and we report both.
""")

# ---------------------------------------------------------------------------
md("""
## 11 · Inflation: year-on-year change

> 📘 **Pattern: compare with the same month last year (YoY).** Computing `pct_change(12)` on a
> monthly series removes seasonality and shows the inflation rate. It is also the natural lag-12 feature
> for the model.
""")
code("""
yoy = national.reindex(full_idx).interpolate(limit=2).pct_change(12, fill_method=None) * 100
ax = plot_lines(yoy, "Year-on-year price change (%)", "% YoY")
ax.axhline(0, color=INK_2, lw=0.8)
plt.show()
yoy.loc["2022"].mean().round(1).rename("avg YoY % in 2022")
""")
md("""
**Finding:** year-on-year swings of **±20–70%** are normal for these staples, and they come in
**episodes** that last a year or more: 2007–08, 2010–11, rice in 2017 (the spring *haor* flash floods
destroyed much of the Boro crop in the north-east) and 2020–23. Within an episode the direction persists
for months, which is why lagged changes (momentum) are useful features. The turning points
(e.g. early 2009, 2023) are where every model will make its biggest errors, so the backtest must
cover at least one of them.
""")

# ---------------------------------------------------------------------------
md("""
## 12 · Dhaka vs other divisions

The 2004–2020 division panel gives 6 parallel long series. Is Dhaka more expensive than the rest?
For each month we compute each division's price relative to the cross-division mean.
""")
code("""
div = core[core["market_type"] == "division"].drop(index=suspects.index, errors="ignore").copy()
div["division"] = div["market"].str.replace(" Division", "", regex=False)
div["rel"] = div["price"] / div.groupby(["commodity", "date"])["price"].transform("mean") * 100 - 100
rel = div.pivot_table(index="division", columns="commodity", values="rel", aggfunc="median")[CORE]

fig, ax = plt.subplots(figsize=(7, 3.4))
sns.heatmap(rel, annot=True, fmt=".1f", center=0, cmap=sns.diverging_palette(250, 10, as_cmap=True),
            cbar_kws={"label": "% vs mean of divisions"}, linewidths=2, linecolor="white", ax=ax)
ax.set_title("Typical price gap by division, 2004–2020 (median %)")
ax.set_xlabel("")
ax.set_ylabel("")
plt.show()
""")
code("""
# The same comparison for the district era (2020+), grouped by division (admin1) of each market
dist = core[(core["market_type"] == "district / upazila") & (core["date"] >= "2020-07-01")]
dist = dist.drop(index=suspects.index, errors="ignore").copy()
dist["rel"] = dist["price"] / dist.groupby(["commodity", "date"])["price"].transform("median") * 100 - 100
dist.pivot_table(index="admin1", columns="commodity", values="rel", aggfunc="median")[CORE].round(1)
""")
md("""
**Finding:** regional gaps are **small**: within about ±6% in both the division era and after
2020, with Sylhet the most expensive and Rajshahi/Rangpur (the northern surplus regions) the cheapest.
Dhaka is not systematically more expensive. Practical consequences:
- A national forecast is a sensible main product, and regional prices can be shown as a stable
  offset from it.
- For a global model across markets, `market` / `division` as a feature mostly captures a
  small level offset.
""")

# ---------------------------------------------------------------------------
md("""
## 13 · Summary: decisions for cleaning and modelling

| # | Finding | Decision |
|---|---|---|
| 1 | No HXL row in current download | Loader **detects** the row instead of always skipping it. Fix the note in `PLAN.md`. |
| 2 | Grain = date × market × commodity × unit × pricetype | Series key = `(market, commodity, unit, pricetype)`; assert uniqueness in the pipeline. |
| 3 | 97.5% retail; wholesale = 1 market | Forecast **retail** only. |
| 4 | Market regimes: division (≤2020-06), district (2020-07+), response area | Add `market_type` and `regime` columns. |
| 5 | One market renamed (Sirajgonj → Sirajganj Sadar, new id); fuzzy matches otherwise false | Explicit, reviewed merge map in `src/bdprice/`. |
| 6 | Only 4 staples have 20+ years | Core targets: **rice (coarse), wheat flour, lentils (masur), palm oil**. |
| 7 | 0.08% entry errors (digits, unit, batch) | Drop rows with peer-median ratio > 3 or < 1/3 (≥ 5 peers). |
| 8 | ~300 frozen runs (same price ≥ 6 obs.) | `is_stale` flag; per-market series unreliable → national median. |
| 9 | Strong trend, level shifts, % changes matter | Model in **log** space; evaluate with MAPE/sMAPE. |
| 10 | 2020 market switch is not a break (overlap agrees) | One national series 2005→2026, plus a `regime` column. |
| 11 | Some months have very few markets (Nov 2025: 4 of ~40; Apr 2020 rice: 1) and the latest months are incomplete | Blank months with < 15% of typical markets (or ≤ 2 where ≥ 5 is normal); forecast from the last complete month. |
| 12 | Short scattered gaps | Interpolate gaps ≤ 2 months; leave longer gaps missing. |
| 13 | Seasonality weak (±2%), clearest for rice and wheat flour | Month features + lag-12; *last value* and *seasonal naive* baselines. |
| 14 | Regional gaps small (about ±6%) and stable | National median = main target; regional offsets for the dashboard. |

**Next step:** move the loader, the market-name map, the outlier rule and the national-panel builder
into `src/bdprice/` with tests, and write `data/processed/national_monthly.parquet`.
""")


def build() -> None:
    nb = nbf.v4.new_notebook()
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.cells = [nbf.v4.new_markdown_cell(s) if k == "md" else nbf.v4.new_code_cell(s) for k, s in cells]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    nbf.write(nb, OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    build()
