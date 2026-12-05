#!/usr/bin/env python3
"""A same-budget 320-raw always-return comparator on the broad source band."""
import hashlib
import json
import struct
from bisect import bisect_right
from fractions import Fraction
from math import comb
from random import SystemRandom

from approx_power_local_fisher_demo import table
from binary_quantile_approx_control import S,bin_interval,q_interval,ceil

N,M,DEN=320,128,1<<32
ROW_SHA='69f0e689336edb175212e93da62edd28d71d56bfe81bf2ffaeb9f0952ae74d33'

def compile_rows():
    r=table(N,M,True)
    rows=[]
    for v in r[:N//2+1]:
        if len(rows)==N//2:
            v=[(x+y)/2 for x,y in zip(v,reversed(v))]
        u=[int(x*DEN) for x in v]
        u[max(range(M+1),key=lambda j:v[j])]+=DEN-sum(u)
        c=len(rows)
        low,high=max(0,M-(N-c)),min(M,c)
        if low:
            u[low]+=sum(u[:low]); u[:low]=[0]*low
        if high<M:
            u[high]+=sum(u[high+1:]); u[high+1:]=[0]*(M-high)
        assert min(u)>=0 and max(u)<=DEN and sum(u)==DEN
        rows.append(u)
    rows.extend(x[::-1] for x in rows[-2::-1])
    assert len(rows)==N+1 and rows[N//2]==rows[N//2][::-1]
    digest=hashlib.sha256(b''.join(struct.pack('>Q',x) for row in rows for x in row)).hexdigest()
    if digest!=ROW_SHA:
        raise ValueError("compiled rows differ from the pinned certificate")
    return rows,digest


def sampler():
    rows,_=compile_rows()
    tables=[]
    for row in rows:
        s=0; vs=[]
        for w in row:
            s+=w
            vs.append(s)
        tables.append(vs)
    def run(draw_bit,rng=None):
        rng=SystemRandom() if rng is None else rng
        n=0
        for _ in range(N):
            u=draw_bit()
            if type(u) is not int or u not in (0,1):
                raise ValueError("nonbinary oracle")
            n+=u
        j=bisect_right(tables[n],rng.getrandbits(32))
        y=[1]*j+[0]*(M-j)
        rng.shuffle(y)
        return tuple(y)
    return run


def sampler_marked(label):
    """Only select distinct original rows; the provider defines its labels."""
    run=sampler()
    def wrapped(draw_row,rng=None):
        unused={0:[],1:[]}
        def proxy():
            row=draw_row()
            z=label(row)
            if type(z) is not int or z not in (0,1):
                raise ValueError("nonbinary label")
            unused[z].append(row)
            return z
        return tuple(unused[z].pop() for z in run(proxy,rng))
    return wrapped


def certify():
    rows,digest=compile_rows()
    nz=[[(i,v) for i,v in enumerate(row) if v] for row in rows]
    ax=[comb(N,k) for k in range(N+1)]
    ay=[comb(M,k) for k in range(M+1)]
    worst=(0,0); grid=4000
    for k in range(grid//5,grid//2+1):
        xl,xu=bin_interval(N,S*k//grid,ceil(S*k,grid),ax)
        ql,qu=q_interval(k,grid); yl,yu=bin_interval(M,ql,qu,ay)
        lo=[0]*(M+1); hi=lo.copy()
        for c,row in enumerate(nz):
            for b,w in row:
                lo[b]+=xl[c]*w//DEN
                hi[b]+=ceil(xu[c]*w,DEN)
        z=sum(max(a-d,c-b) for a,b,c,d in zip(hi,lo,yu,yl))
        worst=max(worst,(z,k))
    # Product order-pair second-score L2 gives √(2n(n−1))/v.
    # Bound gradients across [.2,.8], where q∈[1/9,8/9].
    v,w=Fraction(4,25),Fraction(8,81)
    L=Fraction(3,8)/v
    Q=Fraction(3,8)*(Fraction(3,2)*Fraction(7,9)+Fraction(3,5))/v**2
    assert M/w<37**2
    assert Fraction(142,100)*(N/v+L**2*M/w)+37*Q < 16000
    grid_upper=Fraction(worst[0],2*S)
    upper=lambda x: ceil(x.numerator*10**12,x.denominator)/10**12
    return {"raw":N,"outputs":M,"source_interval":[.2,.8],"always_return":True,
       "row_sha256":digest,"mesh":str(Fraction(1,grid)),"grid_points_half":1201,
       "grid_worst_p":worst[1]/grid,"grid_upper":upper(grid_upper),
       "full_word_TV_upper":upper(grid_upper+Fraction(16000,16*grid**2))}

if __name__=="__main__":
    print(json.dumps(certify(),indent=2,sort_keys=True))
