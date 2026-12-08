"""Quality controls for cover features and fallback extraction from dated source text."""
import argparse
import hashlib
from pathlib import Path
import re
import unicodedata
from lxml import html
import pandas as pd
from support.filing_features import BOILER, LEAD


def valid_name(s):
    s=s.strip(" .:;,*\u200b")
    if (len(s)<3 or len(s)>58 or not s[0].isupper() or s.endswith("&")
        or re.search(r"(?i)\b(book|bookrunners?|coordinators?|managers?|offering|purchasers|prospectus|class|shares|delivery|subject|running)\b",s)):
        return ""
    return s


def normalized(s):
    s=unicodedata.normalize("NFKC",s.casefold())
    return re.sub(r"[^a-z0-9]", "",re.sub(r"\b(?:llc|inc|ltd)\.?$", "",s).strip())


def business_fallback(text):
    # Score descriptive sentences independently so a TOC heading or legal
    # table cannot consume the passage budget. Use only this issuer's source.
    text=" ".join(text.split())
    pieces=re.split(r"(?<=[.!?])\s+(?=[A-Z])",text)
    good=[]
    for s in pieces:
        if len(s)>1200:
            descriptive=re.search(r"\b(?:We|Our company|The Company) (?:are|is|provide|offer|develop|operate|serve|design|own|manufacture)\b",s)
            if descriptive:s=s[descriptive.start():]
        if (65<len(s)<1200 and not BOILER.search(s) and not re.search(r"\.{3}|_{3}|[|]{2}",s)
                and len(re.findall(r"\d",s))<len(s)*.08):
            if re.search(r"(?i)\b(product[s]?|customers?|services?|markets?|business|platform|technolog\w+|develop\w*|clients?|manufactur\w*|operat\w+|solutions?|mineral\w*|therap\w*)\b",s):
                good.append(s)
    return " ".join(" ".join(dict.fromkeys(good)).split()[:460])


def refine(src, cache):
    original=pd.read_parquet("external.parquet").dropna(subset=["stock_id"]).set_index("stock_id")
    frame=pd.read_parquet(src)
    changed=[]
    for idx,r in frame.iterrows():
        old=original.loc[r.stock_id]
        def read():
            raw=(cache/hashlib.sha256(r.source.encode()).hexdigest()).read_bytes()
            return html.fromstring(raw)
        if len(r.business)<160 or re.search(r"\.{5}|_{6}",r.business):
            tree=read()
            full=" ".join(" ".join(tree.itertext()).split())
            # Prefer the descriptive passage after a substantive section heading.
            heads=list(re.finditer(r"(?i)\b(?:prospectus summary|our business|business overview|item 1[.:]?\s+business)\b",full))
            samples=[business_fallback(full[m.end():m.end()+14000]) for m in heads[:24]]
            samples.extend([business_fallback(old.text[14000:]),business_fallback(full[:125000])])
            if not any(len(s)>150 for s in samples):
                excerpts=[]
                for m in re.finditer(r"(?i)\b(?:we (?:are (?:an? |engaged)|operate|design|provide|manufacture|develop|serve)|our (?:products|customers|business consists))\b",full):
                    phrase=full[m.start():m.start()+750].rsplit(".",1)[0]
                    if len(phrase)>100 and not BOILER.search(phrase) and phrase not in excerpts:
                        excerpts.append(phrase)
                    if len(excerpts)>=4:break
                samples.append(" ".join(" ".join(excerpts).split()[:460]))
            frame.at[idx,"business"]=max(samples,key=lambda s:min(len(s),2500))
            changed.append(r.stock_id)
        first=valid_name(r.lead)
        banks=[first] if first else []
        # An explicit role heading can identify additional joint leads. Without
        # a heading retain only the first bank printed on the cover.
        if first and LEAD.search(r.lead_evidence):
            tree=read()
            fragments=[" ".join(t.split()) for t in tree.itertext() if t.strip()]
            for i,s in enumerate(fragments):
                if not LEAD.fullmatch(s.strip(" :")):continue
                nearby=[t for t in fragments[i+1:i+22] if re.search("[a-zA-Z]",t)]
                if not nearby or normalized(nearby[0].strip("*"))!=normalized(first):continue
                for t in nearby[1:8]:
                    name=valid_name(t)
                    if not name or name.lower() not in old.text[:14000].lower():break
                    if re.search(r"\b(?:The date|Co-|dated|Executive|TABLE)\b",name,re.I):break
                    banks.append(name)
                break
        frame.at[idx,"lead"]="|".join(dict.fromkeys(normalized(s) for s in banks))
        if pd.notna(r.offer_proxy):
            cover=old.text[:14000]
            shares=re.search(r"(?i)\b\d{1,3}(?:,\d{3})+\s+(?:shares|American depositary shares)\b",cover)
            if (not shares or not re.search(r"(?i)preliminary prospectus|subject to completion|dated",cover[max(0,shares.start()-185):shares.start()])
                or not re.search(r"(?i)initial public offering",cover[shares.end():shares.end()+240])):
                frame.at[idx,"offer_proxy"]=None
    print("No extracted business passage:",frame.loc[frame.business.str.len()<100,"stock_id"].tolist())
    return frame,changed


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("file",type=Path)
    p.add_argument("cache",type=Path)
    a=p.parse_args()
    frame,changed=refine(a.file,a.cache)
    frame.to_parquet(a.file,index=False)
    print("Updated business descriptions:",*changed)
    print("Underwriter coverage:",frame.lead.ne("").sum(),"of 97")

