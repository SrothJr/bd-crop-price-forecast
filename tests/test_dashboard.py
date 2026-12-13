import json

import numpy as np
import pandas as pd
import pytest

from bdprice.dashboard import MIN_SERIES, build, check, write
from bdprice.sources import WFP_ITEMS
from test_weekly_models import START, make_panel


def test_dashboard_files(tmp_path):
    panel = make_panel(weeks=30)
    week = [START + pd.Timedelta(weeks=w) for w in range(30)]
    # one item reports from a single market in the newest week: too thin to show
    panel.loc[(panel["commodity_id"] == 5) & (panel["week"] == week[-1]), "n_markets"] = 1
    track = pd.DataFrame([("series", "4|kg|retail|Dhaka", 1, 12, 14, 0.02), ("series", "4|kg|retail|Dhaka", 2, 3, 4, 0.03),
                          ("group", "Vegetable", 2, 80, 100, 0.05)], columns=["kind", "name", "h", "hits", "n", "miss"])
    scenario = {"events": {"war": {"week": f"{week[10]:%Y-%m-%d}"}}, "effects": {}}
    tcb = pd.DataFrame({"4-kg": np.linspace(50, 60, 30), "99-kg": 1.0}, index=[f"{w:%Y-%m-%d}" for w in week])
    meta, items = build(panel, track, scenario, tcb=tcb)
    assert meta["week"] == "2026-07-23" and len(meta["items"]) == 29 and "5-kg" not in items
    s = items["4-kg"]["series"]["retail|Dhaka"]
    assert len(s["history"]) == len(meta["weeks"]) == 30
    for a in s["ahead"].values():
        assert a["lo"] <= a["p"] <= a["hi"]
    assert s["ahead"][8]["p"] == s["latest"]  # no model 8 weeks ahead
    assert s["ahead"][1]["own"] and s["ahead"][1]["track"] == [12, 14]
    assert not s["ahead"][2]["own"] and s["ahead"][2]["track"] == [80, 100]  # too few of its own → the group
    assert s["ahead"][8]["track"] is None  # never scored → no track record is claimed
    moved = panel[(panel["series"] if "series" in panel else panel["commodity_id"]) == 4]
    moved = moved[(moved["division"] == "Dhaka") & (moved["price_type"] == "retail") & (moved["week"] == week[14])]
    assert s["events"]["war"][2] == pytest.approx(np.expm1(moved["chg_4w"].iloc[0]), abs=1e-3)
    assert items["4-kg"]["tcb"]["latest"] == 60 and not WFP_ITEMS.keys() & items.keys()

    (tmp_path / "items").mkdir()
    (tmp_path / "items" / "old.json").write_text("{}")
    write(meta, items, tmp_path)
    assert not (tmp_path / "items" / "old.json").exists()
    assert json.loads((tmp_path / "index.json").read_text())["week"] == meta["week"]


def test_broken_data_is_not_published():
    meta, week = {"week": "2026-12-10"}, {"a": {"series": dict.fromkeys(range(MIN_SERIES))}}
    check(meta, week, pd.Timestamp("2026-12-18"))
    with pytest.raises(ValueError, match="days old"):
        check(meta, week, pd.Timestamp("2027-01-10"))
    with pytest.raises(ValueError, match="only 1 series"):
        check(meta, {"a": {"series": {1: 0}}}, pd.Timestamp("2026-12-18"))
