"""Second-round candidates. All fitted statistics use only the decision-date snapshot."""
from dataclasses import dataclass, replace
from pathlib import Path
import numpy as np
import pandas as pd
from make_vectors import (Data, similarity, ownership, graph_scores, peer_affinity,
                          tables, unit, standard)


@dataclass(frozen=True)
class Choice:
    rank: int = 12
    cold_rank: int = 12
    popularity: float = .15
    shape: float = 1.
    past: float = .75
    text: str = "original"
    semantic_blend: bool = False
    learned: bool = False
    extra: str = ""
    ridge: float = .5
    signal: tuple = (.55,.25,.20)
    flow: bool = False
    shared_padding: bool = False
    rebuy: float = 0.
    warm_only: bool = False
    history: float = 0.
    augment: float = 0.
    aug_min: int = 5
    final_propensity: bool = False


BASE = Choice()
CHOICES = {
    "current":BASE, "shape_only":replace(BASE,past=0), "half_past":replace(BASE,past=.375),
    "no_propensity":replace(BASE,shape=0,past=0), "past_only":replace(BASE,shape=0,past=.375),
    "rank8":replace(BASE,rank=8),"rank10":replace(BASE,rank=10),
    "cold8":replace(BASE,cold_rank=8), "cold8_foreign":replace(BASE,cold_rank=8,extra="foreign"),
    "cf_prop":replace(BASE,cold_rank=8,extra="foreign",final_propensity=True),
    **{f"hist{h}":replace(BASE,cold_rank=8,extra="foreign",history=h) for h in (.5,.75,1.5,3,6)},
    **{f"aug{w}":replace(BASE,cold_rank=8,extra="foreign",history=.75,augment=w) for w in (.25,.5,1,2)},
    **{f"cf_warm{r}":replace(BASE,cold_rank=8,extra="foreign",final_propensity=True,rebuy=r,warm_only=True) for r in (1,2,4,8,16)},
    **{f"cf_rebuy{r}":replace(BASE,cold_rank=8,extra="foreign",final_propensity=True,rebuy=r) for r in (.5,1,2,4,8)},
    **{f"cf_s{s}_p{p}":replace(BASE,cold_rank=8,extra="foreign",shape=s,past=p) for s in (0,.5,1) for p in (.75,1.5,3,6)},
    "pop0":replace(BASE,popularity=0), "pop_half":replace(BASE,popularity=.075),
    "one_pad":replace(BASE,shared_padding=True), "clean":replace(BASE,text="business"),
    "learned":replace(BASE,text="business",learned=True),
    "ridge_low":replace(BASE,ridge=.25),"ridge_high":replace(BASE,ridge=1.),
    "presence":replace(BASE,signal=(.75,.25,0)), "history":replace(BASE,signal=(.35,.45,.20)),
    "buy_flow":replace(BASE,flow=True),
}
for name in ("bge","e5","gte"):
    CHOICES[name]=replace(BASE,text=name)
    CHOICES[name+"_blend"]=replace(BASE,text=name,semantic_blend=True)
for name in ("lead","foreign","exchange","state","offer"):
    CHOICES[name]=replace(BASE,extra=name)


def attach(data, folder=None):
    # Each feature is derived from, and carries the date of, the original filing.
    if folder is not None:
        frame=pd.read_parquet(folder/"hw4_features.parquet").set_index("stock_id").reindex(data.ids)
        assert frame.source.equals(data.external.source.reindex(data.ids))
        assert frame.publication_date.equals(data.external.publication_date.reindex(data.ids))
        for col in ("business","lead","exchange","offer_proxy"):
            data.external[col]=frame[col].fillna("" if col!="offer_proxy" else 0)
        for name in ("bge","e5","gte"):
            if (folder/(name+".npy")).exists():
                data.external[name]=list(np.load(folder/(name+".npy")))
    return data


PORTFOLIOS=Path("C:/Users/ASUS/AppData/Local/Temp/hw4_portfolios")
IPO_CUSIPS=Path("C:/Users/ASUS/AppData/Local/Temp/claude/s/203033131335/scratchpad/ipo_cusips.csv")


def ipo_history(data,cutoff,months=24):
    # Distinct recent-IPO securities in each manager's full 13F reports filed by the cutoff.
    if not hasattr(data,"portfolio"):
        p=pd.read_parquet(PORTFOLIOS/"portfolios.parquet",columns=["manager_id","quarter_end","filing_date","cusip"])
        p["ipo_date"]=p.cusip.map(pd.read_csv(IPO_CUSIPS).groupby("cusip").date.min())
        data.portfolio=p[p.ipo_date.notna()]
    q=data.portfolio[data.portfolio.filing_date<=cutoff]
    recent=(q.ipo_date<=q.quarter_end)&(pd.to_datetime(q.ipo_date)>pd.to_datetime(q.quarter_end)-pd.DateOffset(months=months))
    n=q[recent].groupby("manager_id").cusip.nunique().reindex(data.managers).fillna(0).to_numpy(float)
    return np.clip(standard(np.log1p(n)),-3,3)


def full_matrix(data,cutoff,min_holders):
    # Latest full 13F report per manager filed by the cutoff; securities outside the 197.
    if not hasattr(data,"full"):
        p=pd.read_parquet(PORTFOLIOS/"portfolios.parquet",columns=["manager_id","quarter_end","filing_date","cusip","title"])
        known=set(pd.read_csv("C:/Users/ASUS/AppData/Local/Temp/claude/s/203033131335/scratchpad/universe_cusips.csv").cusip)
        data.full=p[~p.cusip.isin(known)]
    q=data.full[data.full.filing_date<=cutoff]
    q=q[q.quarter_end==q.groupby("manager_id").quarter_end.transform("max")]
    m=pd.crosstab(q.manager_id,q.cusip).clip(upper=1).reindex(data.managers).fillna(0)
    m=m.loc[:,m.sum(0)>=min_holders].to_numpy(float)
    m=m/(.08+m.mean(0))**.35
    m-=m.mean(0); m-=m.mean(1,keepdims=True)
    return m


def gated(data,cutoff,through):
    f=data.external.reindex(data.ids).copy()
    future=data.listed>cutoff
    dates=f.publication_date.to_numpy(str)
    visible=(data.listed<=through) & np.where(future,dates<data.listed,dates<=cutoff)
    return f,visible


def text_kernel(data,cutoff,fit,through,name):
    if name=="original":
        return similarity(data,cutoff,fit,"text",through)
    key=(name,cutoff,through,fit.tobytes())
    if key in data.kernels:return data.kernels[key]
    f,visible=gated(data,cutoff,through)
    if name=="business":
        from copy import copy
        clean=copy(data)
        clean.external=data.external.assign(text=data.external.business)
        clean.kernels={}
        kernel=similarity(clean,cutoff,fit,"text",through)
    else:
        v=unit(np.stack(f[name].values))
        v[~visible | (f.business.fillna("").str.len().to_numpy()<100)]=0
        kernel=np.maximum(v[fit]@v.T,0)**3
    data.kernels[key]=kernel
    return kernel


def learned_profile(kernel,fit,residual):
    # Kernel ridge. Choose lambda by exact leave-one-training-issuer-out squared
    # error, using the diagonal of the inverse. No IPO outcome enters the choice.
    k=kernel[:,fit]
    candidates=[]
    for penalty in (.1,1.,10.):
        inverse=np.linalg.inv(k+penalty*np.eye(len(k)))
        alpha=inverse@residual.T
        loo=alpha/np.diag(inverse)[:,None]
        candidates.append((np.mean(loo**2),penalty,alpha))
    return min(candidates,key=lambda x:x[0])[2].T@kernel


def build(data,cutoff,method,through):
    z=CHOICES[method]
    held,value,hist=data.snapshot(cutoff)
    fit=(data.listed<=cutoff)&held.any(0)
    x=held[:,fit].astype(float)
    residual=ownership(held,value,hist,fit,z.signal)
    training=graph_scores(residual,z.ridge)
    if z.rebuy:
        # Previously reported but not held in the latest report: a manager-specific re-entry signal.
        ever=sum(h for h,_,_ in hist)[:,fit]>0
        prev=(ever&~held[:,fit]).astype(float)
        boosted=training+z.rebuy*training.std()*prev
        if not z.warm_only:
            training=boosted
    text=text_kernel(data,cutoff,fit,through,z.text)
    sector=similarity(data,cutoff,fit,"industry",through)
    if z.semantic_blend:
        word=text_kernel(data,cutoff,fit,through,"business")
        # Normalize peer mass independently for each query before mixing.
        text=.5*text/np.maximum(text.sum(0),.01)+.5*word/np.maximum(word.sum(0),.01)
    peers=data.listed[fit]!=""
    affinity=peer_affinity(residual,x,peers,text,sector)
    if z.learned:
        affinity=learned_profile(.5*text+.5*sector/7,fit,residual)
    if z.extra:
        f,visible=gated(data,cutoff,through)
        if z.extra=="foreign":
            vals=np.where(f.form.str.startswith("F-")|f.text.str.contains("American depositary shares",case=False),"foreign","domestic")
        elif z.extra=="offer":
            amounts=pd.to_numeric(f.offer_proxy,errors="coerce").fillna(0).to_numpy()
            vals=np.where(amounts>0,np.where(amounts>=1e8,"large","small"),"")
        else:
            vals=f[z.extra].fillna("").astype(str).str.casefold().to_numpy()
        vals=np.where(visible,vals,"")
        match=(vals[fit,None]==vals[None,:])&(vals[None,:]!="")
        if z.extra=="lead":
            groups=[set(v.split("|")) if v else set() for v in vals]
            match=np.array([[bool(groups[i]&g) for g in groups] for i in np.flatnonzero(fit)])
        # Require three different previous owned IPOs for a lead-bank comparison.
        selected=peers if z.extra in ("lead","offer","exchange","foreign") else np.ones(len(x.T),bool)
        w=match[selected].astype(float)
        if w.size:
            mass=w.sum(0)
            adj=residual[:,selected]@w/(4+mass)
            affinity+=np.where(mass>=3,adj,0)
    profile,ipo,_=data.manager_profile(cutoff,value,hist)
    popularity=z.popularity*np.log1p(held.sum(0))
    if z.flow and len(hist)>1:
        buys=np.zeros(len(fit))
        exposure=np.zeros(len(fit))
        for (old,_,f0),(new,_,f1) in zip(hist,hist[1:]):
            eligible=(f0&f1)[:,None]&~old
            exposure+=eligible.sum(0)
            buys+=(eligible&new).sum(0)
        popularity[fit]+=.3*np.log((buys[fit]+1)/(exposure[fit]+25))
    propensity=z.past*ipo if (z.final_propensity and ipo.any()) else z.shape*profile+z.past*ipo
    if z.history:
        propensity=z.history*ipo_history(data,cutoff)
    a,b=tables(training,affinity,fit,z.rank,popularity,propensity,.35)
    if z.augment:
        from make_vectors import factors
        extra=full_matrix(data,cutoff,z.aug_min)
        extra*=z.augment*np.linalg.norm(training)/max(np.linalg.norm(extra),1e-9)
        u,sv,_=factors(np.column_stack([training,extra]),z.rank)
        sc=np.sqrt(np.maximum(sv,1e-9))
        a[:,:z.rank]=u*sc/100
        b[:,:z.rank]=(affinity.T@u)/sc/100
        b[fit,:z.rank]=(training.T@u)/sc/100
        a[:,-2]=np.sqrt(np.maximum(0,1-(a[:,:14]**2).sum(1)))
        b[:,-1]=np.sqrt(np.maximum(0,1-(b[:,:14]**2).sum(1)))
    if z.rebuy and z.warm_only:
        # Keep the basis (and every IPO vector); re-project only stocks with owners.
        from make_vectors import factors
        u,sv,_=factors(training,z.rank)
        b[fit,:z.rank]=(boosted.T@u)/np.sqrt(np.maximum(sv,1e-9))/100
        b[fit,-1]=np.sqrt(np.maximum(0,1-(b[fit,:14]**2).sum(1)))
    if z.cold_rank < z.rank:
        b[~fit,z.cold_rank:z.rank]=0
        b[~fit,-1]=np.sqrt(1-(b[~fit,:14]**2).sum(1))
    if z.shared_padding:
        b[:,-2]=b[:,-1]
        b[:,-1]=0
    return a,b

