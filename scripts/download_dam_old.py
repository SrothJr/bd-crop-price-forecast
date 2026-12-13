"""Download monthly average prices (2008 → 2023) from DAM's old portal into data/raw/dam_old/ (git-ignored).

    uv run python scripts/download_dam_old.py     # ~190 slow queries, several hours; safe to stop and restart

Months already on disk are skipped. Stops by itself if the server keeps failing.
"""

import argparse
import time

import pandas as pd
import requests

from bdprice import dam_old


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2008-01")
    ap.add_argument("--end", default="2023-10")
    ap.add_argument("--pause", type=float, default=10.0, help="seconds between requests")
    args = ap.parse_args()

    # newest first: recent years matter most if the run is cut short
    todo = [m for m in pd.period_range(args.start, args.end, freq="M")[::-1] if not dam_old.month_path(m).exists()]
    print(f"{len(todo)} months to fetch", flush=True)
    session, form, failures = None, None, 0
    while todo:
        month, t = todo[0], time.time()
        try:
            if session is None:
                session = dam_old.new_session()
                form = dam_old.open_form(session)
                time.sleep(args.pause)
            page = dam_old.fetch_month(session, *form, month)
        except (requests.RequestException, ValueError) as e:
            failures += 1
            print(f"{month}: failed ({failures} in a row): {e}", flush=True)
            if failures == 5:
                raise SystemExit("server keeps failing, stopping; run again later to continue")
            session = None  # the token or the session may have expired
            time.sleep(60 * failures)
            continue
        dam_old.save_month(page, month)
        failures = 0
        todo.pop(0)
        print(f"{month}: {len(dam_old.parse(page))} rows in {time.time() - t:.0f}s, {len(todo)} left", flush=True)
        time.sleep(args.pause)


if __name__ == "__main__":
    main()
