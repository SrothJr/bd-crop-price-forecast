"""Client for DAM's old portal, market.dam.gov.bd (2008 → mid 2023). Used only to learn seasonality.

The report averages the requested date range into ONE row per market, item and price type; it has no daily
rows. One query per calendar month therefore gives a monthly average, which is all seasonality needs.
Queries are slow (~50 s), so they run one at a time with a pause.
"""

import gzip
import html
import re
import tempfile
from pathlib import Path

import certifi
import pandas as pd
import requests

from bdprice.data import RAW_DIR

URL = "https://market.dam.gov.bd/commodity_wise_report?L=E"
OLD_DIR = RAW_DIR / "dam_old" / "monthly"
# The server does not send its intermediate certificate. Add it to the trusted bundle; never disable checks.
INTERMEDIATE = Path(__file__).parent / "certs" / "sectigo_dv_r36.pem"

DIVISIONS = ["1|Dhaka", "2|Khulna", "3|Rajshahi", "4|Barisal", "5|Chittagong", "6|Sylhet", "8|Rangpur"]
PRICE_TYPES = ["4|Retail", "5|Wholesale"]
# Same ids in both portals; seasonal vegetables and spices first, a few staples as a stable reference.
ITEMS = [831, 834, 840, 837, 945, 949, 951, 958, 981, 612, 616, 797, 682, 676, 818]
HEADER = ["Division", "District", "Upazila", "Market", "Commodity", "Price Type", "Year",
          "Lowest Price", "Highest Price", "Average Price"]


def new_session() -> requests.Session:
    s = requests.Session()
    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as f:
        f.write(Path(certifi.where()).read_text() + "\n" + INTERMEDIATE.read_text())
    s.verify = f.name
    return s


def open_form(session: requests.Session) -> tuple[str, list[str]]:
    """→ (form token, the `id|label` values of ITEMS exactly as the form sends them)."""
    r = session.get(URL, timeout=120)
    r.raise_for_status()
    token = re.search(r'name="csrf_webspice_tkn" value="(\w+)"', r.text)
    options = [html.unescape(v) for v in re.findall(r'<option[^>]*value="(\d+\|[^"]*)"', r.text)]
    wanted = {f"{i}|" for i in ITEMS}
    labels = [o for o in options if o.split("|")[0] + "|" in wanted]
    missing = set(ITEMS) - {int(o.split("|")[0]) for o in labels}
    if not token or missing:
        raise ValueError(f"form changed: token {bool(token)}, items missing {sorted(missing)}")
    return token[1], labels


def fetch_month(session: requests.Session, token: str, labels: list[str], month: pd.Period) -> str:
    form = [("csrf_webspice_tkn", token), ("filter", "Filter Data"),
            ("date_from", f"{month.start_time:%Y-%m-%d}"), ("date_end", f"{month.end_time:%Y-%m-%d}")]
    form += [("Division_id[]", d) for d in DIVISIONS] + [("Commodity_id[]", c) for c in labels]
    form += [("PriceType_id[]", p) for p in PRICE_TYPES]
    r = session.post(URL, data=form, timeout=400)
    r.raise_for_status()
    parse(r.text)  # raises if this is not a report page
    return r.text


def parse(page: str) -> pd.DataFrame:
    """Report rows. An empty month still has the header row; a page without it is an error."""
    rows = [[html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"(?s)<t[dh]\b.*?</t[dh]>", tr)]
            for tr in re.findall(r"(?s)<tr\b.*?</tr>", page)]
    if HEADER not in rows:
        raise ValueError("no report table in the response")
    body = rows[rows.index(HEADER) + 1:]
    if bad := [r for r in body if len(r) != len(HEADER)]:
        raise ValueError(f"unexpected row: {bad[0]}")
    out = pd.DataFrame(body, columns=HEADER)
    for c in HEADER[-3:]:
        out[c] = pd.to_numeric(out[c].str.replace(",", ""))
    return out


def month_path(month: pd.Period, folder: Path = OLD_DIR) -> Path:
    return folder / f"{month}.html.gz"


def save_month(page: str, month: pd.Period, folder: Path = OLD_DIR) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    tmp = month_path(month, folder).with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(page.encode(), mtime=0))
    tmp.replace(month_path(month, folder))
