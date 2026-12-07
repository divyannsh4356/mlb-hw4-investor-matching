"""Optional online collection. make_vectors.py never imports this script."""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode

from lxml import html
import pandas as pd
import requests

CACHE = Path(tempfile.gettempdir()) / "hw4_sec_dated_v2"
LOCK = threading.Lock()
NEXT = 0.
BASE = "https://www.sec.gov/Archives/edgar/data"


def get(url):
    global NEXT
    key = CACHE / hashlib.sha256(url.encode()).hexdigest()
    if key.exists():
        return key.read_bytes()
    for attempt in range(3):
        with LOCK:
            time.sleep(max(0., NEXT - time.monotonic()))
            NEXT = time.monotonic() + .35
        try:
            reply = requests.get(url, headers={"User-Agent": os.environ["HW4_SEC_AGENT"]},
                                 timeout=(10, 45), allow_redirects=False)
            if reply.status_code == 404:
                return b""
            reply.raise_for_status()
            if reply.status_code != 200:
                raise ValueError("Unexpected redirect")
            key.write_bytes(reply.content)
            return reply.content
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))


def tag(body, name):
    match = re.search(fr"<{name}>([^\r\n<]+)", body, re.I)
    return match[1].strip() if match else ""


def extract(raw):
    tree = html.fromstring(raw)
    for el in tree.xpath("//*[local-name()='ix:header' or local-name()='script' or local-name()='style' or @style]"):
        if el.tag in ("ix:header", "script", "style") or "display:none" in el.get("style", "").replace(" ", ""):
            if el.getparent() is not None:
                el.drop_tree()
    s = " ".join(" ".join(tree.itertext()).split())
    # Keep cover information and sections following a substantial heading occurrence.
    chunks = [s[:14000]]
    for pattern in [r"\bprospectus summary\b", r"\bour (?:business|company)\b", r"item 1\.?\s+business\b", r"\bbusiness overview\b"]:
        hits = list(re.finditer(pattern, s[:1000000], re.I))
        if hits:
            preferred = next((m for m in hits if not re.match(r"\s*[.\d]", s[m.end():m.end()+12])), hits[-1])
            chunks.append(s[preferred.end():preferred.end()+7000])
    return " ".join(chunks)


def collect(company):
    cik = str(int(company["sec_cik"])).zfill(10)
    listed = company["listing_date"]
    end = dt.date.fromisoformat(listed) - dt.timedelta(days=1) if listed else dt.date(2025, 5, 30)
    forms = ["S-1,F-1", "10-12B,10-12G,F-4,S-4,10-K,20-F"] if listed else ["10-K,20-F,40-F"]
    for form in forms:
        query = urlencode(dict(ciks=cik, forms=form, dateRange="custom",
                               startdt=str(end-dt.timedelta(days=750)), enddt=str(end)))
        url = "https://efts.sec.gov/LATEST/search-index?" + query
        found = json.loads(get(url))["hits"]["hits"]
        for hit in found:
            src = hit["_source"]
            acc, filename = hit["_id"].split(":", 1)
            assert src["file_date"] <= str(end) and cik in src["ciks"]
            root = f"{BASE}/{int(cik)}/{acc.replace('-', '')}/"
            header_url = root + acc + ".hdr.sgml"
            header = get(header_url).decode(errors="replace")
            filed = tag(header, "FILING-DATE")
            accepted = tag(header, "ACCEPTANCE-DATETIME")[:8]
            if not filed or not accepted:
                continue
            public = dt.datetime.strptime(max(filed, accepted), "%Y%m%d").date()
            if public > end or src["file_date"].replace("-", "") != filed:
                continue
            filer = next((s for s in re.findall(r"<FILER>(.*?)</FILER>", header, re.S|re.I)
                          if tag(s, "CIK") == cik), None)
            if not filer:
                continue
            raw = get(root + filename)
            return dict(stock_id=company["stock_id"], publication_date=str(public),
                        form=src["form"], source=root+filename, header_source=header_url,
                        sic=tag(filer, "ASSIGNED-SIC"), office=tag(filer, "ORGANIZATION-NAME"),
                        state=tag(filer.split("<BUSINESS-ADDRESS>")[-1], "STATE"),
                        text=extract(raw) if raw else "")
    return None


def main():
    CACHE.mkdir(exist_ok=True)
    with open("data/companies.csv", encoding="utf8") as f:
        companies = list(csv.DictReader(f))
    def safe(row):
        try:
            result = collect(row)
            print(row["stock_id"], result["publication_date"] if result else "no eligible document", flush=True)
            return result
        except Exception as exc:
            print(row["stock_id"], type(exc).__name__, str(exc)[:250], flush=True)
    with ThreadPoolExecutor(4) as pool:
        rows = [r for r in pool.map(safe, companies) if r is not None]
    if rows:
        pd.DataFrame(rows).sort_values("stock_id").to_parquet("external.parquet", index=False)


if __name__ == "__main__":
    main()

