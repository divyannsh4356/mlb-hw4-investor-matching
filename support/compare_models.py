"""Run paired comparisons and append the actual scores and intervals to a Markdown log."""
import argparse
from pathlib import Path
from support.evaluate import FOLDS, EARLY_REPORTS, Fold, evaluate, means, bootstrap
from support.variants import Data, attach, build
import numpy as np

POOLED=Fold("Pooled","2025-06-30","2025-03-31","2025-12-31","2025-07-01")
JUNE=Fold("June","2025-05-30","2025-03-31","2025-06-30","2025-04-01")


def interval(deltas):
    if not deltas[0]:
        vals=np.array(list(deltas[2].values()))
        r=np.random.default_rng(727).choice(vals,(3000,len(vals))).mean(1)
        return np.array([[np.nan,np.nan],[np.nan,np.nan],np.quantile(r,[.025,.975])])
    return np.nanquantile(bootstrap(deltas),[.025,.975],axis=0).T


def run(methods,folds,data,log):
    with log.open("a",encoding="utf8") as out:
        group_stats=[]
        print("\n| Window | Option | IPO AUC | Pair accuracy | New-holding AUC |",file=out)
        print("|---|---|---:|---:|---:|",file=out)
        for fold in folds:
            baseline=evaluate(data,fold,"current",builder=build)[0]
            for method in methods:
                result,groups=evaluate(data,fold,method,builder=build)
                diff=tuple({k:v-r[k] for k,v in d.items()} for d,r in zip(result,baseline))
                values=[np.mean(list(d.values())) if d else float("nan") for d in result]
                ci=interval(diff)
                cells=[f"{v:.4f} [{lo:+.4f}, {hi:+.4f}]" if np.isfinite(v) else "—" for v,(lo,hi) in zip(values,ci)]
                if fold==POOLED:cells[-1]="—"
                line="| "+" | ".join([fold.name,method]+cells)+" |"
                print(line,file=out,flush=True)
                print(line,flush=True)
                if method in ("current","selected") and fold!=POOLED:
                    q=[np.mean([v for (i,j),v in groups.items() if j==k]) for k in range(4)]
                    group_stats.append(f"{fold.name}, {method}: "+", ".join(f"{v:.4f}" for v in q))
        if group_stats:
            print("\nTest 3 manager-group means, from least to most popular.\n",file=out)
            for row in group_stats:
                print("- "+row,file=out)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("methods",nargs="+")
    p.add_argument("--features",type=Path)
    p.add_argument("--log",type=Path,default=Path(__file__).with_name("experiments.md"))
    p.add_argument("--confirm",action="store_true")
    a=p.parse_args()
    run(a.methods,[EARLY_REPORTS,JUNE] if a.confirm else [*FOLDS[:2],POOLED,FOLDS[2]],attach(Data(),a.features),a.log)

