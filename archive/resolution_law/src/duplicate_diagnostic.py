"""Separate natural prefix-induced collisions from dependence among sampled suffixes."""
import argparse
from collections import defaultdict
from fractions import Fraction
import json
import numpy as np
from bank_common import guard
from profiles import ci,load_bank,pairs_duplicate
from run_state import save


def toy():
    # Two equiprobable distinct prefix tokens, each followed by a deterministic
    # terminal suffix. All sampled paths use independent random draws.
    weights=[Fraction(1,2)]*2
    within=sum(weights)
    unconditional=sum(w*w for w in weights)
    cross=sum(weights)
    return dict(conditional_sibling=str(within),fresh_full=str(unconditional),
                registered_excess=str(within-unconditional),base_suffix_cross=str(cross),
                conditional_excess=str(within-cross))


def summarize(run):
    m,groups,source=load_bank(run,"dev")
    assert m["cell"] in ("L1","L3") and m["purpose"]=="gate_smoke"
    by=[];bin_stats=defaultdict(list)
    for pid,rows in groups.items():
        bases={r["base_id"]:r for r in rows if r["kind"]=="base"}
        fresh=[r["gen_ids"] for r in rows if r["kind"]=="fresh"]
        children=defaultdict(list)
        for r in rows:
            if r["kind"]=="cont":children[(r["base_id"],r["tau"])].append(r)
        stats=[]
        for (b,t),rr in children.items():
            assert len(rr)==m["K"] and bases[b]["gen_len"]>t
            sibling=[r["gen_ids"] for r in rr]
            within=pairs_duplicate(sibling)
            cross=sum(seq==bases[b]["gen_ids"][t:] for seq in sibling)/len(sibling)
            triple=(within,pairs_duplicate(fresh),cross)
            stats.append(triple);bin_stats[t].append(triple)
        by.append([*np.sum(stats,axis=0),len(stats)] if stats else [0,0,0,0])
    a=np.asarray(by,dtype=float)
    bs=np.random.default_rng(84291).integers(len(a),size=(2000,len(a)))
    sums=a[bs].sum(1);assert np.all(sums[:,3]>0)
    means=a.sum(0)[:3]/a[:,3].sum()
    diff=(sums[:,0]-sums[:,2])/sums[:,3]
    register=(sums[:,0]-sums[:,1])/sums[:,3]
    return dict(inputs=[source],cell=m["cell"],eligible_prefixes=int(a[:,3].sum()),
                sibling_collision=float(means[0]),independent_unconditional_collision=float(means[1]),
                independent_base_suffix_collision=float(means[2]),registered_excess=float(means[0]-means[1]),
                registered_excess_ci95=ci(register),conditional_excess=float(means[0]-means[2]),conditional_excess_ci95=ci(diff),
                by_depth={str(t):dict(groups=len(v),mean_rates=np.mean(v,0).tolist()) for t,v in bin_stats.items()},
                role="Mechanism diagnostic. The registered excess and cutoff continue to determine the original G0 check.")


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("run");a=p.parse_args()
    if a.run=="toy": result=toy()
    else: result=summarize(a.run)
    save(guard.RUNS/f"analysis/diagnostics/duplicate_{a.run}.json",result)
