import pytest

from bdprice.dam_old import HEADER, parse


def table(*rows):
    cells = lambda r, t: "<tr>" + "".join(f"<{t}>{c}</{t}>" for c in r) + "</tr>"
    return "<table>" + cells(HEADER, "th") + "".join(cells(r, "td") for r in rows) + "</table>"


ROW = ["Khulna", "Bagerhat", "Sadar", "Sadar", "Green Chili", "Wholesale", "2016", "3,717.39", "4,217.39", "3,967.39"]


def test_rows_are_parsed_with_thousands_separators():
    assert parse(table(ROW))["Average Price"].tolist() == [3967.39]


def test_empty_month_is_not_an_error_but_a_missing_or_changed_table_is():
    assert parse(table()).empty
    for page in ("<h1>Server not found</h1>", table(ROW[:-1])):
        with pytest.raises(ValueError):
            parse(page)
