#!/usr/bin/env python3
"""Independent finite rational verification of the selective two-tier theorem."""
from fractions import Fraction as F
from itertools import product
from collections import defaultdict
from math import prod


def orient_probs(bits, rho):
    a = rho/(1+rho)/len(bits)
    b = 1/(1+rho)/len(bits)
    return tuple(v for d in bits for v in ([a,b] if d==0 else [b,a]))


def posterior(allp, bits, trace, m):
    likes=[prod((p[x] for x in trace),start=F(1)) for p in allp]
    total=sum(likes)
    return total/len(allp), [sum(l for l,d in zip(likes,bits) if d[x//2]==x%2)/total
                              for x in range(2*m)]


def policy(m,rho,n,delta,target):
    bs=list(product(range(2),repeat=m))
    ps=[orient_probs(b,rho) for b in bs]
    rows=[]
    pmf=defaultdict(F)
    for trace in product(range(2*m),repeat=n):
        prob,post=posterior(ps,bs,trace,m)
        best=max(post)
        gap=max((abs(trace.count(2*j)-trace.count(2*j+1)) for j in range(m)),default=0)
        assert best == rho**gap/(1+rho**gap)
        choices=[x for x,h in enumerate(post) if h==best]
        rows.append((trace,best,choices,prob))
        pmf[best]+=prob
    assert sum(pmf.values())==1
    rem=delta
    keep={}
    hm=F()
    for v,prob in sorted(pmf.items(),reverse=True):
        picked=min(prob,rem)
        if picked:
            keep[v]=picked/prob
            hm+=picked*v
            rem-=picked
    assert rem==0
    best=hm/delta
    mix=(min(target,best)-F(1,2))/(best-F(1,2)) if best>F(1,2) else F()
    for p,b in zip(ps,bs):
        output=[F() for _ in p]
        for trace,v,choices,_ in rows:
            if v not in keep: continue
            mass=keep[v]*prod((p[x] for x in trace),start=F(1))
            for x in range(len(p)):
                output[x]+=mass*((1-mix)/len(p)+(mix/len(choices) if x in choices else 0))
        assert sum(output)==delta
        truth=[(target if b[x//2]==x%2 else 1-target)/m for x in range(len(p))]
        assert sum(abs(u/delta-t) for u,t in zip(output,truth))/2==max(F(),target-best)
    return best


if __name__=="__main__":
    total=0
    for m in (1,2,3):
        for rho in (F(3,2),F(2)):
            for n in range(5):
                for delta in (F(1,10),F(1,2),F(1)):
                    policy(m,rho,n,delta,F(5,6))
                    total+=1
    print(f"{total} configurations, verified each true orientation separately; rational exact.")
    for delta in (F(1,10),F(1,2),F(1)):
        best=policy(2,F(2),3,delta,F(5,6))
        print("M=2 rho=2 n=3 alpha=log2(5): delivery >= ",delta,
              "max heavy=",best,"minimum conditional TV=",max(F(),F(5,6)-best))
