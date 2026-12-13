"""Estimate how oil moves food prices and write experiments/drivers/ (committed; the dashboard reads it).

    uv run python scripts/fit_drivers.py    # needs the old-portal history and the weekly market data

Downloads the World Bank price sheet and daily Brent (FRED) first.
"""

import json

import numpy as np
import pandas as pd
import requests

from bdprice import drivers
from bdprice.data import ROOT

BRENT_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU&cosd=2004-01-01"
# last complete market week before each escalation between the US and Iran
EVENTS = {"war": {"week": "2026-02-26", "date": "2026-02-28"}, "flare": {"week": "2026-07-02", "date": "2026-07-07"}}


def main() -> None:
    drivers.DRIVERS.mkdir(parents=True, exist_ok=True)
    for name, url in (("pinksheet.xlsx", drivers.PINK_SHEET_URL), ("brent.csv", BRENT_URL)):
        r = requests.get(url, timeout=90)
        r.raise_for_status()
        (drivers.DRIVERS / name).write_bytes(r.content)

    old = drivers.old_portal()
    e = drivers.estimate([old, drivers.new_portal()], drivers.world())
    out = ROOT / "experiments" / "drivers"
    out.mkdir(parents=True, exist_ok=True)
    names = {int(x.split("|")[0]): x.split("|")[1].strip() for x in drivers.OLD_LABELS}
    e.insert(1, "name", e["item"].map(names))
    e.round(4).to_csv(out / "effects.csv", index=False)

    brent = pd.read_csv(drivers.DRIVERS / "brent.csv", index_col=0, parse_dates=True).iloc[:, 0].resample("W-THU").mean()
    for ev in EVENTS.values():
        start = pd.Timestamp(ev["week"])
        ev["oil"] = {h: round(float(brent[start + pd.Timedelta(weeks=h)] / brent[start] - 1), 3) for h in (1, 2, 4, 8)}
    meta = {"events": EVENTS, "history": [str(old["month"].min()), str(old["month"].max())],
            "oil_now": round(float(brent.dropna().iloc[-1]), 1)}
    (out / "events.json").write_text(json.dumps(meta, indent=1))

    oil = e[e["driver"] == "oil"].assign(t=lambda x: x["beta"] / x["se"])
    print(meta, f"\n{oil['n_months'].median():.0f} months per item; |t| > 2 in {(oil['t'].abs() > 2).sum()} of {len(oil)} fits "
          f"(about {0.05 * len(oil):.0f} expected by chance)")
    print((oil[oil["price_type"] == "retail"].pivot(index="name", columns="months", values=["beta", "se", "effect", "effect_se"])).round(3).to_string())
    print("effect of oil +50%, in % of the food price:", (np.log(1.5) * oil["effect"] * 100).abs().describe()[["mean", "max"]].round(2).to_dict())


if __name__ == "__main__":
    main()
