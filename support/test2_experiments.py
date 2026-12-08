"""Chronological Test 2 experiments using dated industry codes from earlier IPOs."""
import argparse
from pathlib import Path

from support.compare_models import POOLED, interval
from support.evaluate import EARLY_REPORTS, FOLDS, evaluate
from make_vectors import Data, COLD_RANK, RADIUS, fit_vectors
import numpy as np
import pandas as pd

CANDIDATES = ("baseline", "sector_half", "sector_full", "first_quarter", "sector_only")


def audience(data, cutoff, through, first_quarter):
    """Estimate the excess concentration of each manager in each IPO industry."""
    q = data.recent_ipo_positions(cutoff)
    if first_quarter:
        first_available = q.groupby("ipo_cik").quarter_end.transform("min")
        first_calendar = pd.to_datetime(q.ipo_date).dt.to_period("Q").dt.end_time.dt.strftime("%Y-%m-%d")
        q = q[(q.quarter_end == first_available) & (first_available == first_calendar)]
    codes = q.drop_duplicates("ipo_cik").set_index("ipo_cik").ipo_sic
    present = pd.crosstab(q.manager_id, q.ipo_cik).clip(upper=1).reindex(data.managers, fill_value=0)
    if present.shape[1] == 0:
        return np.zeros(data.shape)
    x = present.to_numpy(float)
    labels = codes.reindex(present.columns).fillna("").to_numpy(str)
    n = x.sum(0)
    # Remove each manager's overall IPO breadth before estimating industry tastes.
    expected = np.outer(x.sum(1) / max(x.sum(), 1), n)
    excess = (x-expected)/np.sqrt(.02+n/len(x))
    f = data.external.reindex(data.ids)
    date = f.publication_date.to_numpy(str)
    future = data.listed > cutoff
    visible = (data.listed <= through) & np.where(future, date < data.listed, date <= cutoff)
    target = np.where(visible, f.sic.to_numpy(str), "")
    exact = (labels[:,None] == target[None,:]) & (target != "")
    prefix = np.array([k[:2] for k in labels])
    target_prefix = np.array([k[:2] for k in target])
    broad = (prefix[:,None] == target_prefix[None,:]) & (target_prefix != "")
    weights = (2*exact+broad) * (n[:,None] >= 2)
    return excess @ weights / (6 + weights.sum(0))


def build(data, cutoff, method, through):
    cache = getattr(data, "_matching_cache", {})
    data._matching_cache = cache
    key = (cutoff, through)
    if key not in cache:
        cache[key] = fit_vectors(data, cutoff, through=through)
    manager, stock = cache[key]
    if method == "baseline":
        return manager, stock
    affinity = audience(data,cutoff,through,first_quarter=method=="first_quarter")
    held,_,_ = data.snapshot(cutoff)
    cold = (data.listed > cutoff) | ~held.any(0)
    directions = manager[:,:COLD_RANK]*RADIUS
    norms = np.linalg.norm(directions,axis=0)
    projection = (affinity[:,cold].T @ directions) / np.maximum(norms**2,1e-9) / RADIUS
    stock = stock.copy()
    if method=="sector_only":
        stock[cold,:COLD_RANK] = projection
    else:
        weight = 1. if method=="sector_full" else .5
        stock[cold,:COLD_RANK] += weight*projection
    stock[cold,-1] = np.sqrt(1 - (stock[cold,:14]**2).sum(1))
    return manager, stock


def report(data, methods, folds, out):
    print("| Window | Method | IPO AUC | Pair accuracy | New-holding AUC |",file=out)
    print("|---|---|---:|---:|---:|",file=out)
    for fold in folds:
        base = evaluate(data,fold,"baseline",builder=build)[0]
        for method in methods:
            val = evaluate(data,fold,method,builder=build)[0]
            diffs = tuple({k:v-old[k] for k,v in x.items()} for x,old in zip(val,base))
            ci = interval(diffs)
            fields = [f"{np.mean(list(x.values())):.4f} [{lo:+.4f}, {hi:+.4f}]"
                      for x,(lo,hi) in zip(val,ci)]
            if fold == POOLED:
                fields[-1] = "—"
            print("| "+" | ".join([fold.name,method]+fields)+" |",file=out,flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=Path("external.parquet"))
    p.add_argument("--log",type=Path,required=True)
    p.add_argument("--confirm",action="store_true")
    p.add_argument("--methods",nargs="+",choices=CANDIDATES,default=CANDIDATES)
    args = p.parse_args()
    data = Data(external_path=args.external)
    with args.log.open("w",encoding="utf8") as f:
        report(data,args.methods,[EARLY_REPORTS,FOLDS[2]] if args.confirm else [*FOLDS[:2],POOLED],f)


if __name__ == "__main__":
    main()
