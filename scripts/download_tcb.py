"""Download one TCB price sheet per week (Dhaka city, retail) into data/raw/tcb/ (git-ignored)."""

import time
from datetime import date

import pandas as pd

from bdprice import tcb

FIRST = date(2025, 6, 13)


def main() -> None:
    session, days, page = tcb.new_session(), [], 1
    have = {p.stem for p in tcb.TCB_DIR.glob("*.xlsx")}
    while True:
        r = session.get(tcb.LIST_URL.format(page=page), timeout=90)
        r.raise_for_status()
        new = tcb.parse_list(r.text)
        days += new
        # stop at the start of our history, or as soon as only weeks already on disk remain
        if not new or new[-1][0] < FIRST or f"{pd.Timestamp(new[-1][0]).to_period('W-THU').end_time:%Y-%m-%d}" in have:
            break
        page += 1
        time.sleep(3)
    if not days:
        raise SystemExit("no price sheets found: the TCB page may have changed")
    weeks = tcb.one_per_week(days, FIRST)
    newest = max(weeks)
    todo = {w: v for w, v in weeks.items() if w not in have or w == newest}  # this week's sheet is still replaced daily
    tcb.TCB_DIR.mkdir(parents=True, exist_ok=True)
    for week, (day, url) in sorted(todo.items()):
        r = session.get(url, timeout=90)
        r.raise_for_status()
        try:
            n = len(tcb.parse_sheet(r.content))
        except ValueError as e:
            print(f"{week}: skipped, {e}", flush=True)
            continue
        (tcb.TCB_DIR / f"{week}.xlsx").write_bytes(r.content)
        print(f"{week}: sheet of {day}, {n} items", flush=True)
        time.sleep(2)


if __name__ == "__main__":
    main()
