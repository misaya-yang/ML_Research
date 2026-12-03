#!/usr/bin/env python3
"""A sample-only confidence envelope for escort event mass, no sparse plug-in TV."""
from collections import Counter
from math import fsum, log, log1p


def kl(y,p):
    if p==0:return float("inf") if y else 0.
    if p==1:return float("inf") if y<1 else 0.
    return (y*log(y/p) if y else 0.) + ((1-y)*log((1-y)/(1-p)) if y<1 else 0.)


def binomial_ci(k,n,delta):
    y=k/n
    t=log(2/delta)/n
    a,b=0.,y
    for _ in range(55):
        v=(a+b)/2
        if kl(y,v)>t:a=v
        else:b=v
    lo=a
    a,b=y,1.
    for _ in range(55):
        v=(a+b)/2
        if kl(y,v)>t:b=v
        else:a=v
    return lo,b


def support_cap(n,delta):
    # Vacuity permitted: Pr(any unobserved label has p>u) <= (1-u)^n/u.
    a,b=0.,1.
    for _ in range(55):
        v=(a+b)/2
        if n*log1p(-v)-log(v)>log(delta):a=v
        else:b=v
    return b


def event_bounds(discovery, validation, event, alpha=2.75, delta=.05):
    if not discovery or not validation or alpha<=1 or not 0<delta<1:
        raise ValueError("valid independent discovery, validation, alpha>1 and delta required")
    support=sorted(set(discovery))
    v=Counter(validation)
    ci={x:binomial_ci(v[x],len(validation),delta/(2*len(support))) for x in support}
    u=support_cap(len(discovery),delta/2)
    tail=u**(alpha-1)*max(0.,1-fsum(lo for lo,hi in ci.values()))
    ell=[0.,0.]; hi=[0.,0.]
    for x,(a,b) in ci.items():
        idx=int(bool(event(x))); ell[idx]+=a**alpha;hi[idx]+=b**alpha
    lower=ell[1]/(ell[1]+hi[0]+tail) if ell[1]>0 else 0.
    upper=(hi[1]+tail)/(hi[1]+tail+ell[0]) if ell[0]>0 else 1.
    return lower,upper,tail


if __name__=="__main__":
    assert support_cap(8192,.025)<support_cap(64,.025)
    u=event_bounds([0]*3+[1]*3,[0,1]*3,lambda x:x==0)
    d=event_bounds([0,1]*4096,[0,1]*4096,lambda x:x==0)
    assert 0<=u[0]<=d[0]<.5<d[1]<=u[1]<=1
    print("fixed symmetric sanity inputs, not coverage simulation or real-model data")
    print("6+6:",u,"8192+8192:",d)
