"""Write the dashboard's JSON files to dashboard/data/.

    uv run python scripts/build_weekly.py            # DAM panel
    uv run python scripts/download_tcb.py            # optional: TCB prices
    uv run python scripts/download_wfp.py && uv run python scripts/build_dataset.py   # optional: WFP prices
    uv run python scripts/build_dashboard_data.py
"""

import argparse
import json

import pandas as pd

from bdprice import tcb
from bdprice.dashboard import build, check, write
from bdprice.data import PROCESSED_DIR, ROOT
from bdprice.sources import wfp_monthly


def optional(name: str, load):
    """The other sources are extras: if one is missing or broken, publish without it."""
    try:
        return load()
    except Exception as e:  # noqa: BLE001
        print(f"WARNING: {name} left out: {type(e).__name__}: {e}")
        return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="stop if the newest week is old or thin (used before publishing)")
    args = ap.parse_args()
    exp = ROOT / "experiments"
    study = json.loads((exp / "fuel" / "verdicts.json").read_text())
    war = json.loads((exp / "drivers" / "events.json").read_text())["events"]["war"]
    scenario = {"events": {**study["recent"], "war": war}, "fuel": study["verdicts"]}
    sheets = optional("TCB", tcb.load)
    meta, items = build(
        pd.read_parquet(PROCESSED_DIR / "dam_weekly.parquet"), pd.read_csv(exp / "track_record.csv"), scenario,
        tcb=sheets if sheets is not None and len(sheets) else None,
        wfp=optional("WFP", lambda: wfp_monthly(pd.read_parquet(PROCESSED_DIR / "prices_clean.parquet"))),
    )
    if args.check:
        check(meta, items, pd.Timestamp.today().normalize())
    out = ROOT / "dashboard" / "data"
    write(meta, items, out)
    size = sum(f.stat().st_size for f in out.rglob("*.json"))
    print(f"week {meta['week']}: {len(items)} items, {sum(len(i['series']) for i in items.values())} series, "
          f"{sum('tcb' in i for i in items.values())} with TCB, {sum('wfp' in i for i in items.values())} with WFP, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
