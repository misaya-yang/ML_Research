#!/usr/bin/env python3
"""Bounded raw-draw evaluation of Algorithm 1; unbounded exactness is not in question."""
from fractions import Fraction as F
from itertools import product
from math import prod


def capped_cftp(trace,k,labels):
    # Last index represents all unseen labels. It is never a returned label.
    g=list(range(labels+1))
    hits={}
    for x in trace:
        hits[x]=hits.get(x,0)+1
        if hits[x]==k:
            g=[g[z] if z in hits and z!=x else g[x] for z in range(labels+1)]
            if len(set(g))==1:
                return g[0]
            hits.clear()
    return None


def masses(p,k,n):
    m=[F() for _ in p]
    for trace in product(range(len(p)),repeat=n):
        x=capped_cftp(trace,k,len(p))
        if x is not None:
            m[x]+=prod(p[y] for y in trace)
    return m


if __name__=="__main__":
    p=(F(1,2),F(1,3),F(1,6))
    q=[x*x/sum(y*y for y in p) for x in p]
    m=masses(p,2,6)
    s=sum(m); d=[v/s for v in m]
    err=sum(abs(x-y) for x,y in zip(d,q))/2
    assert d==[F(144,223),F(190,669),F(47,669)] and err==F(9,3122)
    print("p=",list(map(str,p)),"q2=",list(map(str,q)))
    print("CFTP by raw cap 6, delivery =",s,"conditional =",list(map(str,d)),"TV =",err)
