#!/usr/bin/env python3
"""Pinned 256-row, marked, always-return approximation for alpha=11/4."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
import json
from math import comb,fsum,isqrt,sqrt
from pathlib import Path
from random import SystemRandom

from binary_quantile_approx_control import S,bin_interval,ceil
from native_binary_320_skew_certificate import normal_quadratic_cdf

ALPHA,N,M,DEN=2.75,256,32,1<<32
TABLE=Path(__file__).with_name("RATIONAL_275_APPROX_256_TABLE.json")
PIN="9c88e46b6942238457f407f9330445d5e370bcbbf8f85b091e006b0ca7ae046c"

def proposal(c):
    """A higher-order shape correction, not a plug-in IID binomial."""
    x = (c + .5) / (N + 1)
    q = x**ALPHA / (x**ALPHA + (1-x)**ALPHA)
    v, w, v1 = x*(1-x), q*(1-q), 1-2*x
    g = ALPHA * w / v                   # derivative q'
    h = g * (ALPHA*(1-2*q) - v1) / v    # derivative q''
    a = M*w - M*M*g*g*v/N
    a1 = M*g*(1-2*q) - M*M*(2*g*h*v+g*g*v1)/N
    # Leading third cumulant of a mixture:
    # κ3(E[Y|C]) + 3 Cov(E[Y|C],Var[Y|C]) + Eκ3(Y|C).
    # Match the target after subtracting the first two terms.
    k3 = (M*w*(1-2*q) - M**3/N**2*(g**3*v*v1+3*g*g*h*v*v)
          - 3*M*g*a1*v/N)
    mu = M*(q + (g*(x-.5)-.5*h*v)/N)
    var = max(.25, a-1/12)           # de-rounding correction
    width = sqrt(var)
    beta = 0.
    # With sd^2 = var-2 beta^2, κ3 = 6 beta var-4 beta^3.
    for _ in range(10):
        step = (k3-(6*beta*var-4*beta**3)) / max(1e-9,6*var-12*beta**2)
        beta += min(width/20, max(-width/20, step))
        beta = min(.55*width, max(-.55*width, beta))
    sd = sqrt(var-2*beta*beta)
    cut = [0., *(normal_quadratic_cdf(j+.5, mu, sd, beta)
                 for j in range(M)), 1.]
    weights = [max(0., b-a) for a,b in zip(cut,cut[1:])]
    lo, hi = max(0, M-(N-c)), min(M,c)
    weights[lo] += fsum(weights[:lo])
    weights[:lo] = [0.]*lo
    weights[hi] += fsum(weights[hi+1:])
    weights[hi+1:] = [0.]*(M-hi)
    return weights


def build():
    result=[]
    for c in range(N//2+1):
        a,b=proposal(c),proposal(N-c)[::-1]
        z=[(x+y)*.5 for x,y in zip(a,b)]
        scale=DEN/fsum(z)
        row=[int(w*scale) for w in z]
        k=M//2 if c==N//2 else max(range(M+1),key=z.__getitem__)
        row[k]+=DEN-sum(row)
        result.append(row)
    return result


def load():
    raw=TABLE.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("changed alpha=2.75 approximation policy")
    half=[tuple(v) for v in json.loads(raw)]
    if len(half)!=N//2+1 or half[-1]!=half[-1][::-1]:
        raise ValueError("invalid approximate half rows")
    table=half+[v[::-1] for v in half[-2::-1]]
    for c,r in enumerate(table):
        if (len(r)!=M+1 or not all(type(w) is int and w>=0 for w in r) or
                sum(r)!=DEN or any(w and (b>c or M-b>N-c) for b,w in enumerate(r))):
            raise ValueError("wrong integer probability or unobserved mark requested")
    return table


def run_marked(source,label,coins=None):
    coins=SystemRandom() if coins is None else coins
    table=load()
    marks=([],[])
    for _ in range(N):
        z=source();b=label(z)
        if type(b) is not int or b not in (0,1):
            raise ValueError("binary labels required")
        marks[b].append(z)
    k=coins.randrange(DEN)
    for c,w in enumerate(table[len(marks[1])]):
        if k<w:
            y=marks[0][:M-c]+marks[1][:c]
            coins.shuffle(y)
            return tuple(y)
        k-=w
    raise ArithmeticError("invalid row weights")


def powered_interval(k,n):
    a=isqrt(isqrt(S**4*k**11))
    b=isqrt(isqrt(S**4*(n-k)**11))
    return S*a//(a+b+1),ceil(S*(a+1),a+b+1)


def tv_reflect(n,p):
    return sum(comb(n,k)*((1-p)**k*p**(n-k)-p**k*(1-p)**(n-k))
               for k in range(n//2+1,n+1))


def audit(mesh=10000):
    if mesh%100:
        raise ValueError("rational mesh must include the exact registration endpoints")
    rows=load()
    sparse=[[(b,w) for b,w in enumerate(r) if w] for r in rows]
    nr=[comb(N,c) for c in range(N+1)]
    mr=[comb(M,b) for b in range(M+1)]
    worst=(-1,None)
    for i in range(33*mesh//100,mesh//2+1):
        lq,uq=powered_interval(i,mesh)
        tl,tu=bin_interval(M,lq,uq,mr)
        pl,pu=bin_interval(N,S*i//mesh,ceil(S*i,mesh),nr)
        hi=[0]*(M+1); lo=hi.copy()
        for c,w in enumerate(sparse):
            for b,z in w:
                lo[b]+=pl[c]*z//DEN
                hi[b]+=ceil(pu[c]*z,DEN)
        err=sum(max(x-v,w-u) for x,u,v,w in zip(hi,lo,tl,tu))
        if err>worst[0]:
            worst=(err,i)
    v=F(2211,10000)
    assert F(N,4)/v<18**2
    assert F(121*M,16**2)/v**2<18**2
    bound=F(worst[0],2*S)+F(18,mesh)
    t=F(967,1000);p=t**4/(1+t**4);q=t**11/(1+t**11)
    low=(tv_reflect(M,q)-tv_reflect(192,p))/2
    assert low>F(258,10000) and bound<F(25,1000)
    return {"scope":"whole ordered group, always-return, unknown binary p",
            "raw":N,"outputs":M,"interval":[.33,.67],
            "three_burst_error_universal_lower":float(low),
            "two_point_p_for_192":float(p),
            "highest_certified_grid_tv":float(F(worst[0],2*S)),
            "uniform_error_upper":float(bound),"grid_argmax":str(F(worst[1],mesh)),
            "rows_sha256":PIN}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-table",type=Path)
    a=p.parse_args()
    if a.write_table:
        a.write_table.write_text(json.dumps(build(),separators=(",",":"))+"\n")
    else:
        print(json.dumps(audit(),indent=2,sort_keys=True))
