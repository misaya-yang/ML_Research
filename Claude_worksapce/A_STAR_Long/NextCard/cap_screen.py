#!/usr/bin/env python3
"""CPU entry: exhaustively audit a bounded integer sampler and screen frozen proxy laws."""
import argparse
from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import comb, exp, log, fsum
from pathlib import Path
import json
import random
import statistics


def choices(c, k):
    return {x: comb(v,k) for x,v in c.items() if v >= k}


def envelope(c,k,x):
    remainder = c.copy()
    remainder[x] -= k
    peak = max(remainder.values(), default=0)
    residual_matches = sum(choices(remainder,k).values())
    return residual_matches + comb(peak+k,k) - comb(peak,k)


def batch_draw(labels,k,rng):
    """A fixed n-draw release kernel: returns None (abstain) or an observed label."""
    c = Counter(labels)
    d = choices(c,k)
    w = sum(d.values())
    if not w:
        return None
    roll = rng.randrange(w)
    for label, slots in d.items():
        if roll < slots:
            return label if rng.randrange(envelope(c,k,label)) < w else None
        roll -= slots
    raise AssertionError("invalid position choice")


def audit():
    rng = random.Random(52103)
    assert batch_draw([0,1,2,3],2,rng) is None
    assert batch_draw([0,0],2,rng)==0
    audits = 0
    for p in [(F(1),), (F(1,2),F(1,2)), (F(2,3),F(1,3)),
              (F(1,6),F(1,3),F(1,2)), (F(1,3),)*3]:
        for n in range(2,8):
            for k in range(2,min(n,5)+1):
                masses = [F(0) for _ in p]
                for labels in product(range(len(p)), repeat=n):
                    c = Counter(labels)
                    w = F(1)
                    for x in labels:
                        w *= p[x]
                    row = {x:F(v,envelope(c,k,x)) for x,v in choices(c,k).items()}
                    assert sum(row.values()) <= 1
                    for x,v in row.items():
                        masses[x] += w*v
                z=sum(x**k for x in p)
                s=sum(masses)
                assert s > 0 and s <= min(1, comb(n,k)*z), (p,n,k,s)
                assert all(v/s == x**k/z for v,x in zip(masses,p)), (p,n,k,masses)
                audits += 1
    return audits


def escort(prob,a):
    w = [x**a for x in prob]
    z = fsum(w)
    return [x/z for x in w], z


def tv(q,r):
    return fsum(abs(x-y) for x,y in zip(q,r))/2


def optimal_adjacent(q,l,h):
    # Optimize the convex piecewise-linear loss by its weighted median.
    rs=sorted(((x-u)/(v-u),abs(v-u)) for x,u,v in zip(q,l,h) if u!=v)
    half=fsum(y for _,y in rs)/2
    weight=0.
    theta=0.
    for x,y in rs:
        weight+=y
        if weight >= half:
            theta=min(1.,max(0.,x))
            break
    return theta,tv(q,[(1-theta)*u+theta*v for u,v in zip(l,h)])


def geom_tail_bound(q, prob, ell):
    return fsum(x * exp(ell*log(1-u)) if u < 1 else 0 for x,u in zip(q,prob))


def screen(root):
    rows=[]
    for f in sorted(root.glob("*.json")):
        d=json.loads(f.read_text())
        for group in ("chunk","first_token"):
            counts=Counter()
            for x,n in d["counts"].items():
                counts[x if group=="chunk" else x.split(",")[0]]+=n
            total=sum(counts.values())
            prob=[n/total for n in counts.values()]
            q,z=escort(prob,2.75)
            lo,zlo=escort(prob,2)
            hi,zhi=escort(prob,3)
            alpha=2.75
            frac=alpha-int(alpha)
            theta,error=optimal_adjacent(q,lo,hi)
            assert error <= min(tv(q,lo),tv(q,hi))+1e-12
            rows.append(dict(context=d["context"], group=group,n=total,support=len(counts),
                             theta=theta,oracle_adjacent_tv=error,integer2_tv=tv(q,lo),
                             integer3_tv=tv(q,hi),r=fsum(x**(alpha-1) for x in prob)/z,
                             scale2=zlo**(-1/2),scale3=zhi**(-1/3),
                             mendo_conditional_tv_upper_at_512=geom_tail_bound(q,prob,512)))
    if not rows:
        raise RuntimeError("no frozen histograms found")
    summary={}
    for g in ("chunk","first_token"):
        a=[x for x in rows if x["group"]==g]
        summary[g]={"n":len(a), **{k:statistics.median(z[k] for z in a) for k in
                   ("oracle_adjacent_tv","integer2_tv","integer3_tv","r","scale2","scale3",
                    "mendo_conditional_tv_upper_at_512")},
                    "oracle_mix_le_0.01":sum(x["oracle_adjacent_tv"]<=0.01 for x in a),
                    "oracle_mix_le_0.05":sum(x["oracle_adjacent_tv"]<=0.05 for x in a)}
    return dict(summary=summary,rows=rows, warning="Frozen A100 empirical laws, not actual model truth. First token, not G4 word. Oracle mixture uses full table and assumes exact branch distributions; no claim on learned mixtures or runtime.")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--populations",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    d=dict(exact_rational_audit_cases=audit())
    if a.populations:
        d.update(screen(a.populations))
    if a.out:
        with a.out.open("x") as f:
            f.write(json.dumps(d,indent=2)+"\n")
    print(json.dumps({k:v for k,v in d.items() if k!="rows"},indent=2))
