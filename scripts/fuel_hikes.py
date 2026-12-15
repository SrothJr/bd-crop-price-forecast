"""Event study: food prices after Bangladesh's diesel price hikes. Writes experiments/fuel/ (committed; the dashboard reads it).

    uv run python scripts/fuel_hikes.py    # needs the old-portal history (scripts/download_dam_old.py)
"""

import json

import numpy as np

from bdprice import drivers, fuel
from bdprice.data import ROOT


def main() -> None:
    t = fuel.event_table(drivers.old_portal())
    out = ROOT / "experiments" / "fuel"
    out.mkdir(parents=True, exist_ok=True)
    t.assign(excess=t["excess"].round(4)).to_csv(out / "events.csv", index=False)
    v = fuel.verdicts(t)
    (out / "verdicts.json").write_text(json.dumps({"hikes": fuel.HIKES, "recent": fuel.RECENT, "verdicts": v}, indent=1))

    show = t.assign(excess=lambda d: (100 * np.expm1(d["excess"])).round(1),
                    beaten=lambda d: d["higher"].astype(str) + "/" + d["clean_years"].astype(str))
    lines = ["# Food prices after diesel price hikes (old portal, monthly, 2008-2023)", "",
             "`excess` = % change after the hike minus the usual change in the same months of clean years (no fuel price "
             "change), averaged over the group. `beaten` = clean years whose own excess was at least as high / clean years. "
             "0/n means no normal year rose that much. Many cells are tested, so expect a few 1/n by chance.", ""]
    for pt in ("retail", "wholesale"):
        p = show[show["price_type"] == pt].pivot_table(index=["group", "hike"], columns="months",
                                                        values=["excess", "beaten"], aggfunc="first")
        lines += [f"## {pt.title()}", "", p.to_markdown(), ""]
    lines += ["## Dashboard verdicts (Aug 2022 hike, 1-2 months)", "", "```", json.dumps(v, indent=1), "```", ""]
    (out / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines[-4 - len(json.dumps(v, indent=1).splitlines()):]))


if __name__ == "__main__":
    main()
