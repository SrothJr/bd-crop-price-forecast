"""TCB (Trading Corporation of Bangladesh) daily retail prices for Dhaka city: a second opinion next to DAM.

TCB publishes one spreadsheet per day. One per week is enough here, and keeps the number of requests low.
"""

import html
import io
import re
import unicodedata
from datetime import date

import pandas as pd

from bdprice.dam_old import new_session  # noqa: F401  (same missing intermediate certificate as DAM)
from bdprice.data import RAW_DIR

LIST_URL = "https://tcb.gov.bd/pages/daily-rmps?page={page}&page_size=100"
TCB_DIR = RAW_DIR / "tcb"
DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
HEADER, TODAY, UNIT = "পণ্যের নাম", "অদ্যকার মূল্য", "মাপের একক"

# dashboard item → (how the TCB row starts, words its unit must contain, units per pack)
ITEMS = {
    "831-kg": ("পিঁয়াজ (দেশী)", "কেজি", 1), "834-kg": ("রসুন (দেশী)", "কেজি", 1), "836-kg": ("রসুন (আমদানি)", "কেজি", 1),
    "840-kg": ("আদা (আমদানি)", "কেজি", 1), "945-kg": ("আলু", "কেজি", 1),
    "797-kg": ("মশুর ডাল (ছোট", "কেজি", 1), "798-kg": ("মশুর ডাল (বড়", "কেজি", 1),
    "616-kg": ("চাল (মোটা)", "কেজি", 1), "627-kg": ("আটা সাদা (খোলা)", "কেজি", 1), "628-kg": ("আটা (প্যাকেট)", "কেজি", 1),
    "736-kg": ("ময়দা (খোলা)", "কেজি", 1), "738-kg": ("ময়দা (প্যাকেট)", "কেজি", 1),
    "818-litre": ("সয়াবিন তেল (লুজ)", "লিটার", 1), "822-litre": ("পাম অয়েল (লুজ)", "লিটার", 1),
    "21008-litre": ("সয়াবিন তেল (বোতল)", "১ লিটার", 1), "759-kg": ("চিনি", "কেজি", 1),
    "677-kg": ("গরু", "কেজি", 1), "2998-kg": ("মুরগী(ব্রয়লার)", "কেজি", 1), "682-piece": ("ডিম (ফার্ম)", "হালি", 4),
    "837-kg": ("কাঁচা মরিচ", "কেজি", 1), "949-kg": ("বেগুন", "কেজি", 1),
}


def squash(s) -> str:
    """Compare names without spaces and in one Unicode form (য় and ড় can be stored in two ways)."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", str(s)))


def parse_list(page: str) -> list[tuple[date, str]]:
    """→ (day, spreadsheet URL), newest first. Days published only as PDF are skipped."""
    out = []
    for row in re.findall(r"(?s)<tr\b.*?</tr>", html.unescape(page)):
        day = re.search(r'publish_date">\s*<span>\s*(\S+?)\s*</span>', row)
        link = re.search(r'https://objectstorage[^"\'<>\s]+\.xlsx', row)
        if day and link:
            d, m, y = map(int, day[1].translate(DIGITS).split("-"))
            out.append((date(y, m, d), link[0]))
    return out


def one_per_week(days: list[tuple[date, str]], first: date) -> dict[str, tuple[date, str]]:
    """The latest file of each Friday-Thursday week, keyed by that week's Thursday."""
    weeks = {}
    for day, url in sorted(days):
        if day >= first:
            weeks[f"{pd.Timestamp(day).to_period('W-THU').end_time:%Y-%m-%d}"] = (day, url)
    return weeks


def parse_sheet(content: bytes) -> dict[str, float]:
    """→ {dashboard item: middle of today's lowest and highest price}."""
    x = pd.read_excel(io.BytesIO(content), header=None)
    top = next((i for i, v in x[0].items() if squash(v) == squash(HEADER)), None)
    if top is None or squash(UNIT) not in squash(x.iat[top, 1]) or not squash(x.iat[top, 2]).startswith(squash(TODAY)):
        raise ValueError("TCB sheet layout changed")
    body = x.iloc[top + 1:, :4]
    names, units = body[0].map(squash), body[1].map(squash)
    low, high = (pd.to_numeric(body[c], errors="coerce") for c in (2, 3))
    out = {}
    for key, (name, unit, size) in ITEMS.items():
        hit = names.str.startswith(squash(name)) & units.str.contains(squash(unit), regex=False) & (low > 0) & (high >= low)
        if hit.any():
            i = hit.idxmax()
            out[key] = float((low[i] + high[i]) / 2 / size)
    return out


def load() -> pd.DataFrame:
    """week × item prices from the saved sheets."""
    rows = {p.stem: parse_sheet(p.read_bytes()) for p in sorted(TCB_DIR.glob("*.xlsx"))}
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("week").sort_index()
