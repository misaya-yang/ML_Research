"""Pinned always-return binary comparator; entire ordered-group error, not marginal."""
import argparse
from fractions import Fraction
import json
from math import comb, isqrt
from random import SystemRandom

M = 128
S = 1 << 512


def ceil(a,b):
    return (a+b-1)//b


def edges(n):
    assert n>=M
    a=[comb(n,c) for c in range(n+1)]
    b=[comb(M,y) << (n-M) for y in range(M+1)]
    result=[[] for _ in a]
    c=y=0
    x=a[0]; z=b[0]
    while c<=n and y<=M:
        h=min(x,z)
        result[c].append((y,h))
        x-=h; z-=h
        if not x:
            c+=1
            if c<=n:
                x=a[c]
        if not z:
            y+=1
            if y<=M:
                z=b[y]
    assert c==n+1 and y==M+1
    assert all(sum(w for _,w in row)==a[i] for i,row in enumerate(result))
    return a,result


def sampler(n=288):
    """Return a callback-based sampler; exactly n bits, no fitting or abstention."""
    mass,table=edges(n)
    def run(sample_bit, rng=None):
        rng=SystemRandom() if rng is None else rng
        c=0
        for _ in range(n):
            bit=sample_bit()
            if bit not in (0,1):
                raise ValueError("binary oracle required")
            c+=bit
        u=rng.randrange(mass[c])
        for y,width in table[c]:
            if u<width:
                output=[1]*y+[0]*(M-y)
                rng.shuffle(output)
                return tuple(output)
            u-=width
        raise AssertionError("count intervals do not partition their input")
    return run


def power(base,n,upper):
    y=[S]
    for _ in range(n):
        z=y[-1]*base
        y.append(ceil(z,S) if upper else z//S)
    return y


def bin_interval(n,L,U,coeff):
    a=power(L,n,False); b=power(U,n,True)
    x=power(S-U,n,False); y=power(S-L,n,True)
    return ([(a[j]*x[n-j]//S)*coeff[j] for j in range(n+1)],
            [ceil(b[j]*y[n-j],S)*coeff[j] for j in range(n+1)])


def q_interval(numer,denom):
    a=isqrt(S*S*numer**3)
    b=isqrt(S*S*(denom-numer)**3)
    return S*a//(a+b+1),ceil(S*(a+1),a+b+1)


def certify(n, mesh):
    mass,table=edges(n)
    mc=[comb(M,b) for b in range(M+1)]
    worst=0; arg=None
    for u in range(mesh//2,11*mesh//20+1):
        lq,uq=q_interval(u,mesh)
        tl,tu=bin_interval(M,lq,uq,mc)
        pl,pu=bin_interval(n,S*u//mesh,ceil(S*u,mesh),mass)
        lo=[0]*(M+1); up=lo.copy()
        for c,row in enumerate(table):
            for b,w in row:
                lo[b]+=pl[c]*w//mass[c]
                up[b]+=ceil(pu[c]*w,mass[c])
        err=sum(max(x-v,w-u) for x,u,v,w in zip(up,lo,tl,tu))
        if err>worst:
            worst,arg=err,u
    tv_grid=Fraction(worst,2*S)
    # Raw-count Lipschitz ≤ sqrt(n)/(2 sqrt(.2475)) < 17.1
    # Target-count Lipschitz ≤ (1.5 sqrt(128))/(4*.2475) < 17.2.
    v=Fraction(99,400)
    assert Fraction(n,4)/v < Fraction(171,10)**2
    assert Fraction(9*M,64)/v**2 < Fraction(172,10)**2
    assert Fraction(171+172,10)<35
    tv_bound=tv_grid+Fraction(35,2*mesh)
    return {"M":M,"n":n,"interval":["9/20","11/20"],"fixed_point_bits":512,
            "mesh":str(Fraction(1,mesh)),"certified_grid_tv_upper":float(tv_grid),
            "argmax_grid_p":str(Fraction(arg,mesh)),
            "certified_uniform_whole_batch_tv_upper":float(tv_bound),
            "nonzero_overlaps":sum(map(len,table)),"always_return":True}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n",type=int,choices=(272,288),required=True)
    a=ap.parse_args()
    print(json.dumps(certify(a.n,100000 if a.n==288 else 50000),sort_keys=True))
