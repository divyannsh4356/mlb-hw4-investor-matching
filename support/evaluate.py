"""2025 rolling-origin validation. Use --methods names and --compare reference."""
import argparse
from collections import namedtuple

from make_vectors import CUTOFF, FINAL, Data, fit_vectors as fit_submission, unit
from support.historical_models import fit_vectors as fit_historical
from support.metrics import listing_tests, new_holdings
import numpy as np

Fold = namedtuple("Fold", "name date base end start")
FOLDS = [
    Fold("September", "2025-05-30", "2025-03-31", "2025-09-30", "2025-07-01"),
    Fold("December", "2025-08-29", "2025-06-30", "2025-12-31", "2025-10-01"),
    Fold("Late", "2025-11-28", "2025-09-30", "2025-12-31", "2025-11-29"),
]
MIXED = Fold("Mixed", "2025-08-29", "2025-06-30", "2025-12-31", "2025-08-30")
EARLY_REPORTS = Fold("October", "2025-10-31", "2025-09-30", "2025-12-31", "2025-11-01")
BASELINES = ["random", "popularity", "breadth", "industry"]


def evaluate(data, fold, method, ties="id", builder=None):
    if builder is None:
        builder = fit_submission if method == FINAL else fit_historical
    managers, stocks = builder(data, fold.date, method, fold.end)
    scores = unit(managers) @ unit(stocks).T
    before, _, _ = data.matrices(fold.base, CUTOFF)
    after, _, filed = data.matrices(fold.end, CUTOFF)
    outcomes = {}
    for q in sorted(data.f.quarter_end.unique()):
        if q < fold.start or q > fold.end:
            continue
        held, _, reporters = data.matrices(q, CUTOFF)
        prev = max([t for t in data.f.quarter_end.unique() if t < q], default="")
        candidates = (data.listed >= fold.start) & (data.listed > prev) & (data.listed <= q)
        for j in np.flatnonzero(candidates):
            outcomes[j] = held[:, j], reporters
    single, pairs = listing_tests(scores, outcomes)
    investors, groups = new_holdings(scores, before, after, filed, data.listed <= fold.base,
                                     np.zeros(len(data.ids), bool), ties)
    return (single, pairs, investors), groups


def bootstrap(result, n=3000, seed=727):
    """Issuer-cluster resampling for both IPO metrics; resample managers for T3."""
    rng = np.random.default_rng(seed)
    singles, pairs, managers = result
    js = list(singles)
    counts = rng.multinomial(len(js), np.ones(len(js))/len(js), size=n)
    a = counts @ np.array(list(singles.values())) / len(js)
    rows = [(js.index(i), js.index(j)) for i,j in pairs]
    weights = np.column_stack([counts[:,i]*counts[:,j] for i,j in rows])
    b = (weights @ np.array(list(pairs.values()))) / np.where(weights.sum(1)>0, weights.sum(1), np.nan)
    vals = np.array(list(managers.values()))
    c = rng.choice(vals, size=(n,len(vals))).mean(1)
    return np.column_stack([a,b,c])


def means(result):
    return np.array([np.mean(list(d.values())) for d in result])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--methods", nargs="+", default=BASELINES)
    parser.add_argument("--compare")
    parser.add_argument("--detail", action="store_true")
    parser.add_argument("--mixed", action="store_true", help="also score IPO pairs spanning two quarter-ends")
    parser.add_argument("--ties", choices=("id","intact"), default="id")
    args = parser.parse_args()
    data = Data()
    for fold in FOLDS + ([MIXED, EARLY_REPORTS] if args.mixed else []):
        reference = evaluate(data, fold, args.compare, args.ties)[0] if args.compare else None
        for method in args.methods:
            result, groups = evaluate(data, fold, method, args.ties)
            meanstr = " ".join(f"{v:.4f}" for v in means(result))
            print(f"{fold.name:10s} {method:16s} {meanstr}   counts", *(len(d) for d in result))
            if args.detail or reference:
                delta = (tuple({k:v-r[k] for k,v in d.items()} for d,r in zip(result,reference))
                         if reference else result)
                intervals = np.nanquantile(bootstrap(delta), [.025,.975], axis=0).T
                print("  95% intervals"+(" for difference" if reference else ""), intervals.round(4).tolist())
            if args.detail:
                print("  listing AUC", {data.ids[k]:round(v,2) for k,v in result[0].items()})
                print("  T3 by popularity", [round(np.mean([v for (i,j),v in groups.items() if j==k]),3) for k in range(4)])


if __name__ == "__main__":
    main()

