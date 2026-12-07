"""Optional online collection of the 200 managers' full 13F portfolios and of recent IPO dates.

make_vectors.py never imports this script. Requests carry the User-Agent in HW4_SEC_AGENT,
stay below 10 per second and are cached outside the repository.

Outputs (in the scratch folder given on the command line):
  portfolios.parquet  one row per manager, quarter-end, CUSIP: value, shares, issuer name, filing date
  ipos.parquet        one row per company that filed a 424B4 prospectus with no earlier
                      10-K, 10-Q, 20-F or 40-F: CIK, name, ticker, SIC, first 424B4 date
Only reports filed on or before 2026-03-02 are kept.
"""
import json
import re
import sys
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
import hashlib
import os

import pandas as pd
import requests

CUTOFF = "2026-03-02"
PERIODS = ("2024-12-31", "2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31")
CACHE = Path(os.environ.get("TEMP", "/tmp")) / "hw4_sec_dated_v2"
LOCK = threading.Lock()
NEXT = [0.]
SESSION = requests.Session()


def get(url):
    key = CACHE / hashlib.sha256(url.encode()).hexdigest()
    if key.exists():
        return key.read_bytes()
    for attempt in range(4):
        with LOCK:
            time.sleep(max(0., NEXT[0] - time.monotonic()))
            NEXT[0] = time.monotonic() + .15          # at most ~6.7 requests per second
        try:
            r = SESSION.get(url, headers={"User-Agent": os.environ["HW4_SEC_AGENT"]}, timeout=(10, 60))
            if r.status_code == 404:
                return b""
            r.raise_for_status()
            key.write_bytes(r.content)
            return r.content
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(2 ** (attempt + 1))


def recent_filings(cik):
    js = json.loads(get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json"))
    pages = [js["filings"]["recent"]]
    for extra in js["filings"].get("files", []):
        pages.append(json.loads(get("https://data.sec.gov/submissions/" + extra["name"])))
    rows = []
    for p in pages:
        rows += [dict(zip(p.keys(), v)) for v in zip(*p.values())]
    return pd.DataFrame(rows)


def info_table(cik, accession):
    folder = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-', '')}/"
    index = json.loads(get(folder + "index.json") or b'{"directory":{"item":[]}}')
    names = [i["name"] for i in index["directory"]["item"] if i["name"].lower().endswith(".xml")
             and i["name"].lower() != "primary_doc.xml"]
    rows = []
    for name in names:
        root = ET.fromstring(get(folder + name))
        for entry in root.iter():
            if entry.tag.split("}")[-1] != "infoTable":
                continue
            t = {el.tag.split("}")[-1]: (el.text or "").strip() for el in entry.iter()}
            if t.get("putCall"):
                continue
            rows.append(dict(cusip=t.get("cusip", "").upper(), issuer=t.get("nameOfIssuer", ""),
                             title=t.get("titleOfClass", ""), value=float(t.get("value") or 0),
                             shares=float(t.get("sshPrnamt") or 0), kind=t.get("sshPrnamtType", "")))
        if rows:
            break
    return rows


def manager(task):
    mid, cik = task
    f = recent_filings(cik)
    if "form" not in f:
        print(mid, "no filings listed for CIK", cik, flush=True)
        return []
    f = f[(f.form == "13F-HR") & f.reportDate.isin(PERIODS) & (f.filingDate <= CUTOFF)]
    out = []
    for period, g in f.groupby("reportDate"):
        first = g.sort_values(["filingDate", "accessionNumber"]).iloc[0]
        rows = info_table(cik, first.accessionNumber)
        for r in rows:
            r.update(manager_id=mid, quarter_end=period, filing_date=first.filingDate,
                     source=f"{int(cik)}/{first.accessionNumber}")
        out += rows
    print(mid, len(f), "reports", len(out), "rows", flush=True)
    return out


def prospectuses(start="2023-01-01", end="2025-12-31"):
    """All 424B4 filings, month by month, from EDGAR full-text search."""
    hits = []
    months = pd.date_range(start, end, freq="MS")
    for m in months:
        lo, hi = m.date(), (m + pd.offsets.MonthEnd(0)).date()
        offset = 0
        while True:
            q = urlencode(dict(forms="424B4", dateRange="custom", startdt=str(lo), enddt=str(hi), **({"from": offset} if offset else {})))
            js = json.loads(get("https://efts.sec.gov/LATEST/search-index?q=&" + q))
            batch = js["hits"]["hits"]
            for h in batch:
                s = h["_source"]
                for i, cik in enumerate(s.get("ciks", [])):
                    hits.append(dict(cik=int(cik), name=(s.get("display_names") or [""])[min(i, len(s.get("display_names", [""])) - 1)],
                                     sic=(s.get("sics") or [""])[0] if s.get("sics") else "", date=s["file_date"]))
            offset += len(batch)
            if not batch or offset >= js["hits"]["total"]["value"]:
                break
    return pd.DataFrame(hits)


def first_offerings(p):
    """Keep issuers whose first periodic report came after their first 424B4: an IPO."""
    p = p.sort_values("date").drop_duplicates("cik")
    keep = []
    def check(row):
        f = recent_filings(row.cik)
        if "form" not in f:
            return None
        periodic = f[f.form.isin(["10-K", "10-Q", "20-F", "40-F", "10-KT"])]
        if periodic.empty or periodic.filingDate.min() > row.date:
            return row._asdict()
    with ThreadPoolExecutor(4) as pool:
        for r in pool.map(check, p.itertuples(index=False)):
            if r:
                keep.append(r)
    return pd.DataFrame(keep)


SUFFIXES = {"INC", "CORP", "CORPORATION", "CO", "LTD", "LIMITED", "PLC", "HOLDINGS", "HLDGS", "HOLDING",
            "GROUP", "GRP", "THE", "CLASS", "CL", "A", "B", "COM", "ORD", "SHS", "NEW", "SA", "NV", "AG",
            "LLC", "LP", "TRUST", "INCORPORATED", "COMPANY", "ADS", "ADR", "SPONSORED", "SPON", "N", "V",
            "S", "DE", "OF", "AND", "&"}


def name_key(name):
    """First two distinctive words of a company name, ignoring legal suffixes and share classes."""
    name = re.sub(r"\(.*", "", str(name)).upper().replace(".", "").replace(",", "")
    return " ".join([w for w in re.findall(r"[A-Z0-9]+", name) if w not in SUFFIXES][:2])


def freeze(scratch):
    """Append dated 13F positions in recent IPOs to external.parquet (blank-check companies excluded)."""
    p = pd.read_parquet(scratch / "portfolios.parquet")
    ipo = pd.read_parquet(scratch / "ipos.parquet")
    ipo = ipo[ipo.sic != "6770"].assign(key=lambda x: x.name.map(name_key))
    keys = p.drop_duplicates("cusip")[["cusip", "issuer"]].assign(key=lambda x: x.issuer.map(name_key))
    match = keys.merge(ipo[["cik", "key", "date"]], on="key").sort_values("date").drop_duplicates("cusip")
    rows = p.merge(match[["cusip", "cik", "date"]], on="cusip")
    rows = rows[rows.filing_date <= CUTOFF]
    cik_acc = rows.source.str.split("/", expand=True)
    out = pd.DataFrame(dict(
        manager_id=rows.manager_id, quarter_end=rows.quarter_end, publication_date=rows.filing_date,
        source="https://www.sec.gov/Archives/edgar/data/" + cik_acc[0] + "/" + cik_acc[1].str.replace("-", "") + "/",
        cusip=rows.cusip, ipo_date=rows.date, ipo_cik=rows.cik.astype(str),
        header_source="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=424B4&CIK=" + rows.cik.astype(str)))
    out = out.groupby(["manager_id", "quarter_end", "cusip"], as_index=False).first()
    # Every position outside the 197 supplied stocks. A supplied stock's CUSIP is the one whose
    # (manager, quarter, value) rows match holdings.csv; matched CUSIPs are dropped.
    h = pd.read_csv("data/holdings.csv")
    agg = p.groupby(["manager_id", "quarter_end", "cusip"], as_index=False).value.sum()
    known = set(h.merge(agg, left_on=["manager_id", "quarter_end", "value_usd"],
                        right_on=["manager_id", "quarter_end", "value"]).cusip)
    full = p[~p.cusip.isin(known) & (p.filing_date <= CUTOFF)].drop_duplicates(["manager_id", "quarter_end", "cusip"])
    acc = full.source.str.split("/", expand=True)
    full = pd.DataFrame(dict(manager_id=full.manager_id, quarter_end=full.quarter_end, publication_date=full.filing_date,
                             source="https://www.sec.gov/Archives/edgar/data/" + acc[0] + "/" + acc[1].str.replace("-", "") + "/",
                             cusip=full.cusip, table="position"))
    out["table"] = "ipo_position"
    external = pd.read_parquet("external.parquet")
    if "cusip" in external:
        external = external[external.cusip.isna()]
    external = pd.concat([external, out, full], ignore_index=True)
    external.to_parquet("external.parquet", index=False)
    print("froze", len(out), "IPO positions and", len(full), "other positions", flush=True)


if __name__ == "__main__":
    scratch = Path(sys.argv[1])
    scratch.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    if "--freeze" in sys.argv:
        freeze(scratch)
    elif "--ipos" in sys.argv:
        p = prospectuses()
        p.to_parquet(scratch / "prospectuses.parquet", index=False)
        print("424B4 issuers", p.cik.nunique(), flush=True)
        ipo = first_offerings(p)
        ipo["ticker"] = ipo.name.str.extract(r"\(([A-Z0-9.\-, ]+)\)\s*\(CIK")[0].fillna("")
        ipo.to_parquet(scratch / "ipos.parquet", index=False)
        print("IPOs", len(ipo), flush=True)
    else:
        m = pd.read_csv("data/manager_info.csv", dtype=str)
        with ThreadPoolExecutor(4) as pool:
            rows = [r for chunk in pool.map(manager, zip(m.manager_id, m.sec_cik)) for r in chunk]
        pd.DataFrame(rows).to_parquet(scratch / "portfolios.parquet", index=False)
        print("rows", len(rows), flush=True)
