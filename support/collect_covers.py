"""Collect ONLY 2025 public 13F cover pages. Append metadata to external.parquet."""
from concurrent.futures import ThreadPoolExecutor
import json
import sys
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

import pandas as pd
from support.collect_filings import BASE, CACHE, get


def collect(args):
    manager, cik, dates = args
    query = urlencode(dict(ciks=cik, forms="13F-HR", dateRange="custom",
                           startdt="2025-04-01", enddt="2025-11-28"))
    hits = json.loads(get("https://efts.sec.gov/LATEST/search-index?"+query))["hits"]["hits"]
    rows = []
    for hit in hits:
        src = hit["_source"]
        date = src["file_date"]
        q = src["period_ending"]
        if (q,date) not in dates or src["form"] != "13F-HR" or cik not in src["ciks"]:
            continue
        assert date <= "2025-11-28" and q in ("2025-03-31","2025-06-30","2025-09-30")
        acc, filename = hit["_id"].split(":",1)
        if filename.lower().split("/")[-1] != "primary_doc.xml":
            continue
        url = f"{BASE}/{int(cik)}/{acc.replace('-', '')}/primary_doc.xml"
        root = ET.fromstring(get(url))
        tags = {el.tag.split("}")[-1]:el.text for el in root.iter()}
        if pd.Timestamp(tags["reportCalendarOrQuarter"]).date().isoformat() != q:
            continue
        if not tags.get("tableEntryTotal") or not tags.get("tableValueTotal"):
            continue
        rows.append(dict(manager_id=manager, quarter_end=q, publication_date=date,
                         source=url, positions=int(tags["tableEntryTotal"]),
                         dollars=int(tags["tableValueTotal"])))
    return rows


def merge():
    companies = pd.read_parquet("external.parquet").dropna(subset=["stock_id"])
    covers = pd.read_parquet(CACHE/"covers.parquet")
    external = pd.concat([companies, covers], ignore_index=True)
    external.to_parquet("external.parquet", index=False)
    print("Saved",len(companies),"company filings and",len(covers),"cover pages")


if __name__ == "__main__" and "--merge-only" in sys.argv:
    merge()
elif __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    managers = pd.read_csv("data/manager_info.csv",dtype=str)
    filings = pd.read_csv("data/filings.csv",dtype=str)
    tasks = [(r.manager_id, r.sec_cik.zfill(10), set(zip(g.quarter_end,g.filing_date)))
             for r in managers.itertuples() for g in [filings[filings.manager_id==r.manager_id]]]
    def safe(task):
        try:
            return collect(task)
        except Exception as exc:
            print(task[0],type(exc).__name__,str(exc)[:120],flush=True)
            return []
    with ThreadPoolExecutor(4) as pool:
        rows = [r for chunk in pool.map(safe,tasks) for r in chunk]
    covers = pd.DataFrame(rows)
    if not covers.empty:
        # Company collection can finish independently; merge in a separate offline step.
        covers.to_parquet(CACHE/"covers.parquet",index=False)
        merge()
    print("Cover rows",len(covers),flush=True)

