"""Exact conditional CFTP times and charged seed choices on small empirical supports."""

import argparse
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
import json
from pathlib import Path
from statistics import median

from deadline import block_types
from four_calls import make_counts, read_selected


def solve(matrix, rhs):
    n = len(matrix)
    a = [row.copy()+r.copy() for row,r in zip(matrix,rhs)]
    for j in range(n):
        pivot = next(i for i in range(j,n) if a[i][j])
        a[j],a[pivot]=a[pivot],a[j]
        d=a[j][j]
        a[j]=[v/d for v in a[j]]
        for i in range(n):
            if i==j or not a[i][j]:
                continue
            v=a[i][j]
            a[i]=[x-v*y for x,y in zip(a[i],a[j])]
    return [row[n:] for row in a]


@lru_cache(maxsize=None)
def expected(weights, k):
    total, size = sum(weights), len(weights)
    p = [F(w,total) for w in weights]
    sk = sum(x**k for x in p)
    pi = [x**k/sk for x in p]
    if size==1:
        return F(k), [F(k)], 1
    maps = Counter()
    mean_length = F(0)
    for (n, mapping),weight in block_types(weights,k).items():
        probability=F(weight,total**n)
        mean_length+=n*probability
        maps[mapping[:size]]+=probability
    states=[tuple(range(size))]
    index={states[0]:0}
    transitions=[]
    for state in states:
        nxt=Counter()
        for mapping, probability in maps.items():
            h=tuple(state[x] for x in mapping)
            if len(set(h))==1:
                continue
            if h not in index:
                index[h]=len(states)
                states.append(h)
            nxt[index[h]]+=probability
        transitions.append(nxt)
    nstates=len(states)
    matrix=[[F(i==j)-row[j] for j in range(nstates)] for i,row in enumerate(transitions)]
    # For an incoming map H the eventual label distribution is H_* pi, since the
    # unused infinite past is independent and has stationary label pi.
    rhs=[[sum(pi[x] for x in range(size) if h[x]==z) for z in range(size)] for h in states]
    number_mass=solve(matrix,rhs)[0]
    # Conditional on each block length the one-step transition preserves pi.
    conditional=[mean_length*v/pi_z for v,pi_z in zip(number_mass,pi)]
    ordinary=sum(pi_z*t for pi_z,t in zip(pi,conditional))
    return ordinary, conditional, nstates


def result(weights, raw_n, k):
    weights=tuple(sorted(weights,reverse=True))
    valid=sum(weights)
    m, conditional, states=expected(weights,k)
    p=[F(x,valid) for x in weights]
    sk=sum(x**k for x in p)
    early=(1+sum(sum(x**i for x in p) for i in range(1,k)))/sk
    reverse_from_p=1+sum(x*t for x,t in zip(p,conditional))
    to_raw=F(raw_n,valid)
    return {"positive_counts":weights,"n_raw":raw_n,"states":states,
            "ordinary_cftp":float(to_raw*m),"ordinary_cftp_exact":str(to_raw*m),
            "early_rejection":float(to_raw*early),
            "charged_p_seed":float(to_raw*reverse_from_p),"charged_p_seed_exact":str(to_raw*reverse_from_p),
            "charged_stationary_seed":float(2*to_raw*m),
            "seed_over_ordinary":float(reverse_from_p/m),
            "beats_cheaper_of_ordinary_and_early":reverse_from_p<min(m,early)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel",type=Path)
    parser.add_argument("p",type=Path)
    parser.add_argument("q",type=Path)
    parser.add_argument("output",type=Path)
    a=parser.parse_args()
    ids=json.loads(a.panel.read_text())["pilot"]
    pairs=make_counts(ids,read_selected(a.p,ids),read_selected(a.q,ids))
    rows=[]
    for sample in pairs:
        for source in ("p","q"):
            counts=[x[source+"_count"] for x in sample["labels"] if x[source+"_count"]]
            if 1<=len(counts)<=3:
                rows.append({"pid":sample["pid"],"source":source,**result(counts,sample["n_"+source],8)})
    # Binary equality and timing are independent for the ordinary CFTP family.
    for w in ((1,), (2,1), (1,1,1)):
        base, cond, _=expected(w,4)
        assert all(t==base for t in cond)
    report={"k":8,"scope":"all laws with 1 to 3 observed valid labels in both columns of 24 locked IDs",
            "eligible":len(rows),"total_laws":2*len(ids),
            "charged_p_seed_cheaper":sum(x["beats_cheaper_of_ordinary_and_early"] for x in rows),
            "seed_over_ordinary_median":median(x["seed_over_ordinary"] for x in rows),
            "seed_over_ordinary_range":[min(x["seed_over_ordinary"] for x in rows),max(x["seed_over_ordinary"] for x in rows)],
            "by_law":rows}
    with a.output.open("x") as stream:
        json.dump(report,stream,indent=2)
        stream.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k!="by_law"}))


if __name__=="__main__":
    main()
