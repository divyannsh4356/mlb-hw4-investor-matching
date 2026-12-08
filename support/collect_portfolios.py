"""Optional online collection of the 200 managers' full 13F portfolios and of recent IPO dates.

make_vectors.py never imports this script. Requests carry the User-Agent in HW4_SEC_AGENT,
stay below 10 per second and are cached outside the repository.

Outputs (in the scratch folder given on the command line):
  portfolios.parquet  one row per manager, quarter-end, CUSIP: value, shares, issuer name, filing date
  ipos.parquet        one row per company that filed a 424B4 prospectus with no earlier
                      10-K, 10-Q, 20-F or 40-F: CIK, name, ticker, SIC, date and exact 424B4 URL
Only reports filed on or before 2026-03-02 are kept.
"""
import argparse
import json
import re
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
import hashlib
import os
import tempfile

import pandas as pd

CUTOFF = "2026-03-02"
PERIODS = ("2024-12-31", "2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31")
CACHE = Path(os.environ.get("TEMP", "/tmp")) / "hw4_sec_dated_v2"
LOCK = threading.Lock()
NEXT = [0.]
SEARCH = "https://efts.sec.gov/LATEST/search-index?"
ARCHIVES = "https://www.sec.gov/Archives/edgar/data/"


def get(url):
    import requests

    key = CACHE / hashlib.sha256(url.encode()).hexdigest()
    if key.exists():
        return key.read_bytes()
    for attempt in range(4):
        with LOCK:
            time.sleep(max(0., NEXT[0] - time.monotonic()))
            NEXT[0] = time.monotonic() + .15          # at most ~6.7 requests per second
        try:
            r = requests.get(url, headers={"User-Agent": os.environ["HW4_SEC_AGENT"]},
                             timeout=(10, 60), allow_redirects=False)
            if r.status_code == 404:
                return b""
            r.raise_for_status()
            if r.status_code != 200:
                raise ValueError(f"Unexpected SEC response for {url}: {r.status_code}")
            key.write_bytes(r.content)
            return r.content
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(2 ** (attempt + 1))


def filing_hits(forms, start, end, cik=None, fetch=get):
    """Fetch only date-bounded filing metadata. Keep the cached 424B4 query form."""
    if not start <= end <= CUTOFF:
        raise ValueError(f"Invalid SEC filing window: {start} to {end}")
    params = dict(forms=forms, dateRange="custom", startdt=start, enddt=end)
    if cik is not None:
        params["ciks"] = f"{int(cik):010d}"
    offset = 0
    while True:
        page = {**params, "from": offset} if offset else params
        response = json.loads(fetch(SEARCH + "q=&" + urlencode(page)))["hits"]
        batch = response["hits"]
        for hit in batch:
            src = hit["_source"]
            if not start <= src["file_date"] <= end:
                raise ValueError("SEC search returned a filing outside the requested dates")
            if cik is not None and params["ciks"] not in src["ciks"]:
                raise ValueError("SEC search returned a different CIK")
            yield hit
        offset += len(batch)
        if not batch or offset >= response["total"]["value"]:
            break


def info_table(cik, accession):
    folder = f"{ARCHIVES}{int(cik)}/{accession.replace('-', '')}/"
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
    reports = {}
    for hit in filing_hits("13F-HR", "2025-01-01", CUTOFF, cik):
        src = hit["_source"]
        period = src["period_ending"]
        if src["form"] == "13F-HR" and period in PERIODS and period < src["file_date"]:
            item = (src["file_date"], src["adsh"])
            reports[period] = min(reports.get(period, item), item)
    out = []
    for period, (date, accession) in sorted(reports.items()):
        rows = info_table(cik, accession)
        for r in rows:
            r.update(manager_id=mid, quarter_end=period, filing_date=date,
                     source=f"{int(cik)}/{accession}")
        out += rows
    print(mid, len(reports), "reports", len(out), "rows", flush=True)
    return out


def prospectuses(start="2023-01-01", end="2025-12-31", fetch=get):
    """All 424B4 filings, month by month, from EDGAR full-text search."""
    hits = []
    months = pd.date_range(start, end, freq="MS")
    for m in months:
        lo, hi = m.date(), (m + pd.offsets.MonthEnd(0)).date()
        for hit in filing_hits("424B4", max(start, str(lo)), min(end, str(hi)), fetch=fetch):
            s = hit["_source"]
            if s["form"] != "424B4":
                continue
            accession, filename = hit["_id"].split(":", 1)
            names = s.get("display_names") or [""]
            for i, cik in enumerate(s.get("ciks", [])):
                # The first filing CIK locates the archive even for a co-registrant.
                archive_cik = int(s["ciks"][0])
                hits.append(dict(cik=int(cik), name=names[min(i, len(names)-1)],
                                 sic=(s.get("sics") or [""])[0], date=s["file_date"],
                                 accession=accession,
                                 prospectus_url=f"{ARCHIVES}{archive_cik}/{accession.replace('-', '')}/{filename}"))
    return pd.DataFrame(hits)


def first_offerings(p):
    """Keep issuers whose first periodic report came after their first 424B4: an IPO."""
    p = p.sort_values("date").drop_duplicates("cik")
    keep = []
    def check(row):
        periodic = filing_hits("10-K,10-Q,20-F,40-F,10-KT", "1994-01-01", row.date, row.cik)
        if next(periodic, None) is None:
            return row._asdict()
    with ThreadPoolExecutor(4) as pool:
        for r in pool.map(check, p.itertuples(index=False)):
            if r:
                keep.append(r)
    return pd.DataFrame(keep)


SUFFIXES = {"INC", "CORP", "CORPORATION", "CO", "LTD", "LIMITED", "PLC", "HOLDINGS", "HLDGS", "HOLDING",
            "GROUP", "GRP", "THE", "CLASS", "CL", "A", "B", "COM", "ORD", "SHS", "NEW", "SA", "NV", "AG",
            "LLC", "LP", "TRUST", "INCORPORATED", "COMPANY", "ADS", "ADR", "SPONSORED", "SPON", "N", "V",
            "S", "DE", "OF", "AND", "&", "HLDG"}
ABBREVIATIONS = {"FINL": "FINANCIAL", "SVCS": "SERVICES", "MED": "MEDICAL",
                 "RES": "RESOURCES", "INS": "INSURANCE", "ED": "EDUCATION"}


def name_key(name):
    """First two distinctive words of a company name, ignoring legal suffixes and share classes."""
    return " ".join(issuer_words(name)[:2])


def issuer_words(name):
    name = re.sub(r"\(.*", "", str(name)).upper().replace(".", "").replace(",", "")
    return [ABBREVIATIONS.get(w,w) for w in re.findall(r"[A-Z0-9]+", name) if w not in SUFFIXES]


def compatible_name(a, b):
    """Allow a truncated suffix after normalization, while rejecting shared prefixes."""
    shorter, longer = sorted((a, b), key=len)
    return longer.startswith(shorter) and len(shorter) >= .65*len(longer)


def cached_fetch(url):
    """Read an already cached bounded prospectus search without going online."""
    return (CACHE / hashlib.sha256(url.encode()).hexdigest()).read_bytes()


def supplied_match_dates(portfolios, holdings):
    """Earliest date both reports make the matched CUSIP observable."""
    agg = portfolios.groupby(["manager_id", "quarter_end", "cusip"], as_index=False).agg(
        value=("value", "sum"), sec_date=("filing_date", "max"))
    linked = holdings.merge(agg, left_on=["manager_id", "quarter_end", "value_usd"],
                            right_on=["manager_id", "quarter_end", "value"])
    available = linked["filing_date"].where(linked["filing_date"] >= linked["sec_date"],
                                            linked["sec_date"])
    return linked.assign(available=available).groupby("cusip").available.min()


def match_ipo_issuers(portfolios, ipo):
    """Use the earliest published, unambiguous alias per CUSIP."""
    aliases = portfolios[["cusip", "issuer", "filing_date", "quarter_end"]].drop_duplicates()
    aliases = aliases.assign(key=aliases.issuer.map(name_key),
                             full_name=aliases.issuer.map(lambda v: " ".join(issuer_words(v))))
    names = ipo.assign(key=ipo.name.map(name_key),
                       catalog_name=ipo.name.map(lambda v: " ".join(issuer_words(v))))
    candidates = aliases[aliases.key.ne("")].merge(names, on="key")
    compatible = [compatible_name(a,b) for a,b in zip(candidates.full_name,candidates.catalog_name)]
    candidates = candidates.loc[compatible]
    candidates = candidates[candidates.date <= candidates.quarter_end].copy()
    # A pre-offering report of the same CUSIP contradicts a name-only match.
    # Evaluate that check with reports known on the date the alias is observed.
    history = (aliases.groupby(["cusip", "filing_date"], as_index=False).quarter_end.min()
               .sort_values(["cusip", "filing_date"]))
    history["first_held"] = (pd.to_datetime(history.quarter_end)
                             .groupby(history.cusip).cummin().dt.strftime("%Y-%m-%d"))
    candidates = candidates.merge(history[["cusip", "filing_date", "first_held"]],
                                  on=["cusip", "filing_date"], validate="many_to_one")
    candidates = candidates[candidates.date <= candidates.first_held].copy()
    candidates["exact"] = candidates.full_name == candidates.catalog_name
    # If two issuers share a short key, require a uniquely stronger name match.
    group = candidates.groupby(["cusip", "filing_date"])
    best = candidates[candidates.exact == group.exact.transform("max")]
    best = best[best.groupby(["cusip", "filing_date"]).cik.transform("nunique") == 1]
    return (best.sort_values(["filing_date", "cik"], kind="stable").drop_duplicates("cusip")
            .rename(columns={"filing_date": "ipo_match_date"}))


def freeze(scratch, destination=Path("external.parquet"), source=Path("external.parquet")):
    """Freeze the dated reports and exact prospectus sources without going online."""
    p = pd.read_parquet(scratch / "portfolios.parquet")
    ipo = pd.read_parquet(scratch / "ipos.parquet")
    p = p[p.quarter_end.isin(PERIODS) & (p.filing_date <= CUTOFF)
          & (p.quarter_end < p.filing_date) & p.cusip.ne("")]
    ipo = ipo[ipo.date <= CUTOFF]
    if "prospectus_url" not in ipo:
        # Backfill from the previously cached, server-filtered 424B4 index.
        keys = ["cik", "date", "name", "sic"]
        indexed = prospectuses(fetch=cached_fetch).drop_duplicates(keys)
        ipo = ipo.merge(indexed[keys+["accession", "prospectus_url"]], on=keys,
                        how="left", validate="one_to_one")
    if ipo.prospectus_url.isna().any():
        raise ValueError("No exact dated 424B4 source for one or more classified issuers")
    ipo = ipo[ipo.sic != "6770"]
    match_columns = ["cik", "date", "sic", "accession", "prospectus_url", "ipo_match_date"]
    match = match_ipo_issuers(p, ipo)
    rows = p.merge(match[["cusip"]+match_columns], on="cusip")
    rows = rows[rows.date <= rows.quarter_end]
    cik_acc = rows.source.str.split("/", expand=True)
    out = pd.DataFrame(dict(
        manager_id=rows.manager_id, quarter_end=rows.quarter_end, publication_date=rows.filing_date,
        source="https://www.sec.gov/Archives/edgar/data/" + cik_acc[0] + "/" + cik_acc[1].str.replace("-", "") + "/",
        cusip=rows.cusip, ipo_date=rows.date, ipo_cik=rows.cik.astype(str), ipo_sic=rows.sic,
        ipo_accession=rows.accession, ipo_match_date=rows.ipo_match_date,
        header_source=rows.prospectus_url))
    out = out.groupby(["manager_id", "quarter_end", "cusip"], as_index=False).first()
    # Keep the match date on each row; an early fold may not know the match yet.
    h = pd.read_csv("data/holdings.csv")
    known = supplied_match_dates(p, h[h.filing_date <= CUTOFF])
    full = p.drop_duplicates(["manager_id", "quarter_end", "cusip"])
    acc = full.source.str.split("/", expand=True)
    full = pd.DataFrame(dict(manager_id=full.manager_id, quarter_end=full.quarter_end, publication_date=full.filing_date,
                             source="https://www.sec.gov/Archives/edgar/data/" + acc[0] + "/" + acc[1].str.replace("-", "") + "/",
                             cusip=full.cusip, supplied_match_date=full.cusip.map(known), table="position"))
    out["table"] = "ipo_position"
    external = pd.read_parquet(source)
    if "cusip" in external:
        external = external[external.cusip.isna()]
    external = pd.concat([external, out, full], ignore_index=True)
    with tempfile.TemporaryDirectory(dir=destination.resolve().parent) as tmp:
        frozen = Path(tmp) / "external.parquet"
        external.to_parquet(frozen, index=False)
        if frozen.stat().st_size >= 100_000_000:
            raise ValueError("external.parquet exceeds the assignment limit")
        frozen.replace(destination)
    print("froze", len(out), "IPO position rows and", len(full), "full-portfolio position rows", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--output", type=Path, default=Path("external.parquet"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--freeze", action="store_true")
    mode.add_argument("--ipos", action="store_true")
    args = parser.parse_args()
    scratch = args.scratch
    CACHE = args.cache
    scratch.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    if args.freeze:
        freeze(scratch, args.output)
    elif args.ipos:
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
