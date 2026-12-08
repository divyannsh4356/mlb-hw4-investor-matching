"""Offline parsing of the exact SEC HTML already identified in external.parquet."""
import argparse
import hashlib
import tempfile
from pathlib import Path
import re
from bisect import bisect_left
from lxml import html
import pandas as pd
import numpy as np

BOILER = re.compile(r"(?i)underwrit|registration statement|securities act|forward.looking|risk factors|prospectus|commission file|you should|table of contents|incorporated by reference|par value|per share|unaudited|financial statements|exhibit index|tax purposes|legal counsel|offering price")
HEAD = re.compile(r"(?i)^(?:item\s*(?:1|4)\.?\s*[-.:–]?\s*)?(?:our business|business overview|company overview|our company|overview|business|business description|business of the company|general overview)[\s.:]*$")
LEAD = re.compile(r"(?i)lead (?:joint )?book[- ]?runn(?:ing managers?|ers?)|joint book[- ]?runn(?:ing managers?|ers?)|sole book[- ]?runn(?:ing manager|er)")
DELIVERY = re.compile(r"(?i)(?:deliver(?:y|ed)?|ready for delivery)[^.]{0,220}?(?:20(?:25|26)\s*\.|20(?:25|26)(?=\s+[A-Z]))")


def parse(raw, ipo):
    tree = html.fromstring(raw)
    for el in tree.xpath("//script|//style|//*[local-name()='ix:header']|//*[@style]"):
        if el.tag in ("script","style","ix:header") or "display:none" in el.get("style","").replace(" ",""):
            if el.getparent() is not None:
                el.drop_tree()
    chunks = [" ".join(t.split()) for t in tree.itertext() if t.strip()]
    joined = " ".join(chunks)
    blocks = []
    for e in tree.xpath("//p|//div[not(descendant::div or descendant::p)]|//td[not(descendant::p or descendant::div)]"):
        s = " ".join(" ".join(e.itertext()).split())
        if s:
            blocks.append(s)
    candidates = []
    for i,h in enumerate(blocks):
        h = re.sub(r"(?i)^item\s+[14][.:\s-]*","",h)
        if not HEAD.fullmatch(h):
            continue
        paragraphs = []
        for s in blocks[i+1:i+21]:
            if len(s)>140 and not BOILER.search(s) and s not in paragraphs:
                paragraphs.append(s)
            if len(paragraphs)>=5:break
        if paragraphs:
            candidates.append((int(h.lower() != "overview")," ".join(paragraphs)))
    if candidates:
        business = max(candidates,key=lambda v:(v[0],min(len(v[1]),2800)))[1]
    else:
        factual = [s for s in blocks if len(s)>160 and not BOILER.search(s) and re.search(r"(?i)\b(?:we|company)\s+(?:provide|offer|develop|operate|manufacture|design|serve|sell|is a|are a)",s)]
        business = " ".join(dict.fromkeys(factual[:7]))
    business = " ".join(business.split()[:460])
    lead, evidence = "", ""
    cover = joined[:26000]
    if ipo:
        # Extract the first named bank beneath a bookrunner heading or the delivery sentence.
        ends = []
        for piece in chunks:
            ends.append((ends[-1] if ends else -1)+len(piece)+1)
            if ends[-1]>26500:break
        for match in list(LEAD.finditer(cover))+list(DELIVERY.finditer(cover)):
            k = bisect_left(ends,match.end()-1)
            rem = chunks[k][match.end()-(ends[k]-len(chunks[k])):].strip(" .,;:–")
            following = ([rem] if rem else []) + chunks[k+1:k+12]
            for s in following:
                s=s.strip(" .,;:–")
                if not s or LEAD.fullmatch(s) or not re.search("[A-Za-z]",s):continue
                if (len(s)>58 or len(s)<3 or s[0].islower() or
                    re.search(r"(?i)\b(?:page|table|contents|shares|offering|exchange|neither|delivery|prospectus|lead manager|joint|bookrunner|securities commission|manager|through|stock|subject)\b",s)):
                    break
                if s.casefold() in joined[28000:].casefold():
                    lead=s
                    evidence=cover[max(match.start()-25,0):match.end()+220]
                break
            if lead:break
    exchange = re.search(r"(?i)(?:listed|listing|list|trade|trading).{0,100}?\b(Nasdaq|New York Stock Exchange|NYSE American)\b",cover)
    amount = re.search(r"(?i)\b(\d{1,3}(?:,\d{3})+)\s+(?:shares|American depositary shares)\b",cover)
    price = re.search(r"(?i)(?:between|range of)\s*\$\s*([\d.]+)\s*(?:and|to)\s*\$\s*([\d.]+)",cover)
    proceeds = None
    if amount and price:
        proceeds = int(amount[1].replace(",",""))*(float(price[1].rstrip("."))+float(price[2].rstrip(".")))/2
    return dict(business=business,lead=lead,lead_evidence=evidence,
                exchange=exchange[1].lower() if exchange else "",offer_proxy=proceeds)


def freeze(folder):
    """Join by issuer and verify provenance before freezing research features."""
    from support.encode_filings import MODELS
    frame=pd.read_parquet(folder/"hw4_features.parquet")
    assert frame.stock_id.is_unique
    for name,(_,revision) in MODELS.items():
        vectors=np.load(folder/(name+".npy"),allow_pickle=False)
        assert len(vectors)==len(frame) and np.isfinite(vectors).all()
        frame[name]=list(vectors)
        frame[name+"_revision"]=revision
    original=pd.read_parquet("external.parquet")
    keys=["stock_id","source","publication_date"]
    assert len(original.dropna(subset=["stock_id"]).merge(frame,on=keys))==len(frame)==197
    original=original.drop(columns=[c for c in frame if c in original and c not in keys])
    result=original.merge(frame,on=keys,how="left",validate="many_to_one")
    assert len(result)==len(original)
    with tempfile.TemporaryDirectory(dir=".") as tmp:
        frozen=Path(tmp)/"external.parquet"
        result.to_parquet(frozen,index=False)
        assert frozen.stat().st_size<100_000_000
        assert len(pd.read_parquet(frozen,columns=keys))==len(original)
        frozen.replace("external.parquet")


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    parser.add_argument("output",type=Path,nargs="?")
    parser.add_argument("--freeze",action="store_true")
    args=parser.parse_args()
    if args.freeze:
        freeze(args.cache)
        raise SystemExit(0)
    x=pd.read_parquet("external.parquet").dropna(subset=["stock_id"])
    c=pd.read_csv("data/companies.csv").set_index("stock_id")
    rows=[]
    for r in x.itertuples():
        key=hashlib.sha256(r.source.encode()).hexdigest()
        item=parse((args.cache/key).read_bytes(), c.at[r.stock_id,"status"]!="established")
        rows.append(dict(stock_id=r.stock_id,source=r.source,publication_date=r.publication_date,**item))
    pd.DataFrame(rows).to_parquet(args.output,index=False)

