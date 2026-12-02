"""Certified CFTP mean lower bound from forward coalescence of two initial labels."""

from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from math import comb

from seed_cost import solve


def pair_floor(weights,k=8,grid=10**10):
    weights=tuple(sorted(weights))
    d,total=len(weights),sum(weights)
    if d==1:
        return F(k),F(k),()
    vectors=[1]
    for c in weights:
        old=vectors
        vectors=[sum(comb(n,j)*c**j*old[n-j]
                     for j in range(max(0,n-len(old)+1),min(k-1,n)+1))
                 for n in range(len(old)+k-1)]

    def polynomial_sum(coeffs,extra_denominator):
        numerator=0
        for v in coeffs:
            numerator=numerator*total+v
        return F(numerator,total**(len(coeffs)-1+extra_denominator))

    mu=polynomial_sum(vectors,0)

    @lru_cache(None)
    def remove(excluded):
        if not excluded:
            return vectors
        c=excluded[-1]
        previous=remove(excluded[:-1])
        out=[]
        for n in range(len(previous)-k+1):
            value=previous[n]-sum(comb(n,j)*c**j*out[n-j] for j in range(1,min(k-1,n)+1))
            assert value>=0
            out.append(value)
        return out

    @lru_cache(None)
    def multiplier(excluded):
        remaining=remove(excluded)
        return polynomial_sum([comb(r+k-1,k-1)*v for r,v in enumerate(remaining)],k)

    def avoiding(winner,mask):
        # If winner is named, its raw k hits do not count as nonwinner exceptions.
        excluded=tuple(sorted(weights[i] for i in mask|{winner}))
        return weights[winner]**k*multiplier(excluded)

    types={}
    for i,j in combinations(range(d),2):
        types.setdefault((weights[i],weights[j]),(i,j))
    keys=list(types)
    index={key:i for i,key in enumerate(keys)}
    rows=[]
    for current,(i,j) in types.items():
        tr=Counter()
        absorbed=F(0)
        for w in range(d):
            pw=avoiding(w,set())
            ai=avoiding(w,{i})
            aj=avoiding(w,{j})
            both=avoiding(w,{i,j})
            unchanged=pw-ai-aj+both
            keep_i,keep_j=aj-both,ai-both
            assert min(unchanged,keep_i,keep_j,both)>=0
            tr[current]+=unchanged
            if keep_i:
                assert i!=w
                tr[tuple(sorted((weights[i],weights[w])))]+=keep_i
            if keep_j:
                assert j!=w
                tr[tuple(sorted((weights[j],weights[w])))]+=keep_j
            absorbed+=both
        assert sum(tr.values())+absorbed==1
        # Entrywise rounding down makes the comparison chain coalesce weakly sooner.
        rows.append({index[key]:F((v.numerator*grid)//v.denominator,grid) for key,v in tr.items()})
    matrix=[[F(i==j)-r.get(j,F(0)) for j in range(len(keys))] for i,r in enumerate(rows)]
    expected_blocks=solve(matrix,[[F(1)] for _ in keys])
    ix=max(range(len(keys)),key=lambda i:expected_blocks[i][0])
    return mu*expected_blocks[ix][0],mu,keys[ix]
