#!/usr/bin/env python3
"""Exact rational partition packing compiled once for a small fixed draw cap."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import product
from math import comb, prod
from cap_screen import envelope


def partitions(n, ceiling=None):
    if n == 0:
        yield ()
        return
    for a in range(min(n,n if ceiling is None else ceiling),0,-1):
        for r in partitions(n-a,a):
            yield (a,)+r


def constraint_table(n,k):
    by_r=defaultdict(list)
    table=[]
    for c in partitions(n):
        z=Counter()
        for i,v in enumerate(c):
            if v < k: break
            r=tuple(sorted((x for x in c[:i]+(v-k,)+c[i+1:] if x),reverse=True))
            z[r]+=comb(v,k)
        if z:
            row=len(table)
            table.append(z)
            for r,m in z.items():
                by_r[r].append((row,m))
    return table,by_r


def compile_packing(n,k):
    if not 1 <= k <= n <= 24:
        raise ValueError("packing precompute restricted to n<=24")
    table,by_r=constraint_table(n,k)
    ref={}
    for r in sorted(by_r):
        c=Counter(dict(enumerate(r)))
        c[len(r)]=k
        ref[r]=F(1,envelope(c,k,len(r)))
    w=dict(ref)
    sl=[1-sum(coef*w[r] for r,coef in row.items()) for row in table]
    assert min(sl)>=0
    for r in sorted(by_r,reverse=True):
        step=min(sl[row]/m for row,m in by_r[r])
        w[r]+=step
        for row,m in by_r[r]:
            sl[row]-=m*step
    assert all(w[r]>=ref[r] for r in w)
    assert all(sum(coef*w[r] for r,coef in row.items())<=1 for row in table)
    return ref,w


def audit():
    cells=0
    for n in range(2,8):
        for k in range(2,min(n,4)+1):
            ref,w=compile_packing(n,k)
            for p in [(F(1,2),F(1,2)),(F(2,3),F(1,3)),(F(1,6),F(1,3),F(1,2))]:
                masses=[F() for _ in p]
                for z in product(range(len(p)),repeat=n):
                    c=Counter(z)
                    pz=prod((p[x] for x in z),start=F(1))
                    for x,v in c.items():
                        if v<k:continue
                        r=tuple(sorted((a-k*(y==x) for y,a in c.items() if a-k*(y==x)),reverse=True))
                        masses[x]+=pz*comb(v,k)*w[r]
                d=sum(masses)
                assert d>0 and d<=1
                assert all(a/d==b**k/sum(y**k for y in p) for a,b in zip(masses,p))
                cells+=1
                if n==6 and k==2 and len(p)==2 and p[0]==p[1]:
                    special=d
    before,after=compile_packing(6,2)
    assert after[2,2]==F(7,45) and before[2,2]==F(1,7)
    return cells, before[2,2],after[2,2],special


if __name__=="__main__":
    cells,before,after,special=audit()
    print(f"{cells} finite exhaustive distribution comparisons; exact conditional law.")
    print(f"n=6,k=2, residual (2,2): h from {before} to {after}; new delivery at p=.5 = {special}")
    for n in (6,12,24):
        ref,learned=compile_packing(n,2)
        print(f"n={n}: improved {sum(ref[r]<v for r,v in learned.items())}/{len(ref)} residual partitions; "
              f"max local multiplier={float(max(v/ref[r] for r,v in learned.items())):.3f}")
