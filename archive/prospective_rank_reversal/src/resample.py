"""Task-stratified question bootstrap conditional on the published forecasts."""
import numpy as np


def sensitivity(H,frozen,rule):
    cfg=rule["bootstrap"]
    rng=np.random.default_rng(cfg["seed"]); rows=frozen["rows"]
    left=np.array([r["left"] for r in rows]);right=np.array([r["right"] for r in rows])
    direction=np.array([r["direction"] for r in rows])
    from fractions import Fraction
    weights=np.array([[float(Fraction(x)) for x in r["weights"]] for r in rows])
    primary=np.array(frozen["selected"]["heldout_increment"])
    others={k:np.array(v) for k,v in frozen["selected"].items() if k!="heldout_increment"}
    all_prec=[];all_rec=[];all_adv=[];all_counts=[]
    for _ in range(cfg["n"]):
        means=np.stack([y[rng.integers(len(y),size=len(y))].mean(0) for y in H])
        gaps=(means[:,left]-means[:,right]).T
        uniform=gaps.mean(1);weighted=(gaps*weights).sum(1)
        truth=(direction*uniform < -1.e-12)&(direction*weighted > 1.e-12)
        total=int(truth.sum());tp=int(truth[primary].sum())
        ctrl={k:int(truth[ix].sum()) for k,ix in others.items()}
        all_counts.append(dict(positive=total,primary=tp,controls=ctrl))
        all_prec.append(tp/len(primary))
        if total:all_rec.append(tp/total)
        all_adv.append((tp-max(ctrl.values()))/len(primary))
    def interval(x):
        return np.quantile(x,cfg["quantiles"]).tolist() if x else [None,None]
    return dict(precision=interval(all_prec),recall=interval(all_rec),advantage=interval(all_adv),replicates=len(all_prec),
                recall_defined=len(all_rec),seed=cfg["seed"],counts=all_counts)
