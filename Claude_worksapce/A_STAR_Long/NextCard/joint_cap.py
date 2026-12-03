#!/usr/bin/env python3
"""Audit ordered, jointly IID integer-powered outputs from a single capped batch."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import product
from functools import lru_cache
from math import comb, factorial, prod
from cap_screen import envelope


def key(c):
    return tuple(sorted((v for v in c.values() if v), reverse=True))


@lru_cache(None)
def extend(r,k,j):
    if not j: return frozenset({r})
    out=set()
    for i in range(len(r)+1):
        v=list(r)+( [0] if i==len(r) else [] )
        v[i]+=k
        out.update(extend(tuple(sorted(v,reverse=True)),k,j-1))
    return frozenset(out)


@lru_cache(None)
def tuples(s,k,j):
    if not j:return 1
    c=Counter(dict(enumerate(s)))
    result=0
    for x,v in list(c.items()):
        if v<k:continue
        c[x]-=k
        result+=comb(v,k)*tuples(key(c),k,j-1)
        c[x]+=k
    return result


@lru_cache(None)
def denominator(r,k,j):
    return max(tuples(s,k,j) for s in extend(r,k,j))


def kernel(c,k,m):
    def collect(j, labels, ways):
        if not j:
            yield labels,F(ways,denominator(key(c),k,m))
            return
        for x,v in list(c.items()):
            if v<k:continue
            c[x]-=k
            yield from collect(j-1, labels+(x,), ways*comb(v,k))
            c[x]+=k
    return dict(collect(m,(),1))


def counts(n,d):
    if d==1:
        yield (n,)
    else:
        for j in range(n+1):
            for tail in counts(n-j,d-1):
                yield (j,)+tail


def distribution(p,n,k,m):
    out=defaultdict(F)
    for c in counts(n,len(p)):
        w=F(factorial(n),prod(factorial(v) for v in c))*prod(x**v for x,v in zip(p,c))
        row=kernel(Counter(dict(enumerate(c))),k,m)
        assert sum(row.values())<=1
        for labels,v in row.items():out[labels]+=w*v
    s=sum(out.values())
    z=sum(x**k for x in p)
    for ys in product(range(len(p)),repeat=m):
        assert out[ys]==s*prod(p[y]**k/z for y in ys), (p,n,k,m,ys)
    return s


if __name__=="__main__":
    laws={"binary_balanced":(F(1,2),F(1,2)),
          "Zipf3":(F(1,2),F(1,3),F(1,6)),
          "uniform8":(F(1,8),)*8}
    print("k=2,m=2. Joint versus baseline: best delivery across all fixed unequal independent splits.")
    for name,p in laws.items():
        for n in (4,6,8,12):
            j=distribution(p,n,2,2)
            split=max(distribution(p,i,2,1)*distribution(p,n-i,2,1) for i in range(2,n-1))
            print(name,n, f"{float(j):.7f}",f"{float(split):.7f}",
                  f"{float(j/split):.4f}x")
