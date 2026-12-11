"""Download WFP Bangladesh food price data from the Humanitarian Data Exchange (HDX).

Source: https://data.humdata.org/dataset/wfp-food-prices-for-bangladesh
License: CC BY-IGO (credit WFP / HDX in the README).

Resource URLs are looked up through the HDX CKAN API each run, so the script
keeps working if WFP re-uploads the files under new resource ids.
"""

from pathlib import Path

import requests

DATASET_ID = "wfp-food-prices-for-bangladesh"
API = "https://data.humdata.org/api/3/action/package_show"
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
WANTED = {"wfp_food_prices_bgd.csv", "wfp_markets_bgd.csv"}


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    meta = requests.get(API, params={"id": DATASET_ID}, timeout=30)
    meta.raise_for_status()
    resources = meta.json()["result"]["resources"]

    for res in resources:
        filename = res["url"].rsplit("/", 1)[-1]
        if filename not in WANTED:
            continue
        resp = requests.get(res["url"], timeout=120)
        resp.raise_for_status()
        out = RAW_DIR / filename
        out.write_bytes(resp.content)
        print(f"saved {out.relative_to(RAW_DIR.parents[1])} ({len(resp.content) / 1024:.0f} KiB)")


if __name__ == "__main__":
    main()
