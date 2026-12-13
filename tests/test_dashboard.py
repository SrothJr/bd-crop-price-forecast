import json

import pandas as pd
import pytest

from bdprice.dashboard import MIN_SERIES, build, check, write
from bdprice.weekly_ranges import backtest_ranges
from test_weekly_models import START, make_panel


def test_dashboard_files(tmp_path):
    panel = make_panel(weeks=30)
    week = [START + pd.Timedelta(weeks=w) for w in range(30)]
    results = backtest_ranges(panel, week[14:28], week[29], horizons=(1, 2))
    # one item reports from a single market in the newest week: too thin to show
    panel.loc[(panel["commodity_id"] == 5) & (panel["week"] == week[-1]), "n_markets"] = 1
    meta, items = build(panel, results)
    assert meta["week"] == "2026-07-23" and len(meta["items"]) == 29 and "5-kg" not in items
    s = items["4-kg"]["series"]["retail|Dhaka"]
    assert len(s["history"]) == len(meta["weeks"]) == 30
    for a in s["ahead"].values():
        assert a["lo"] <= a["hi"]
    assert s["ahead"][1]["own"] and s["ahead"][1]["track"][1] == 14
    assert s["ahead"][8]["track"] is None  # never scored → no track record is claimed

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
