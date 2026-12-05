"""Sample-only marked Poisson packets. Vendor of proposal/wave/sample only.
Source: poisson_joint_exact.py in the December 5 P4 bundle. Reference analysis uses
ideal real clocks; this implementation uses finite floating point, with no proved
roundoff TV bound. No accelerated path that can read p is included.
"""
from collections import Counter, defaultdict
import math

def falling(x,h):
    if x<h:return 0
    out=1
    for j in range(h):out*=x-j
    return out


def proposal(src,rng,m,c,alpha):
    h=math.ceil(alpha); k=h-1; d=h-alpha
    assert 0<d<1 and m>=h
    v=c**(-d); w=(m-k)/math.gamma(d)*c**(1-d)
    counts=Counter(src.draw() for _ in range(m))
    labels=list(counts)
    hc=[falling(counts[x],h) for x in labels]
    kc=[falling(counts[x],k) for x in labels]
    wh,wk=v*sum(hc),w*sum(kc)
    raw=wh+wk
    if raw<=0:return None
    if rng.random()*raw<wh:
        x=rng.choices(labels,weights=hc)[0]
        counts[x]-=h
        kind=1
    else:
        x=rng.choices(labels,weights=kc)[0]
        counts[x]-=k
        z=rng.choices(labels,weights=[counts[j] for j in labels])[0]
        counts[z]-=1
        kind=2
    r=max(counts.values(),default=0)
    Dh=sum(falling(y,h) for y in counts.values())+falling(r+h,h)-falling(r,h)
    Dk=sum(falling(y,k) for y in counts.values())+falling(r+h,k)-falling(r,k)
    ceiling=v*Dh+w*Dk
    if not 0<raw<=ceiling*(1+1e-12):
        raise AssertionError("invalid residual ceiling")
    return (x,kind) if rng.random()*ceiling<raw else None


def wave(src,rng,jobs,c,alpha):
    d=math.ceil(alpha)-alpha
    expiry={x:rng.gammavariate(d,1/c) for x,(_,kind) in jobs.items() if kind==1}
    if len(jobs)!=len(set(jobs)):raise AssertionError("duplicate queue label")
    out={}
    t=0.
    while jobs:
        t+=rng.expovariate(1)
        for x,until in list(expiry.items()):
            if until<t:
                slot,_=jobs.pop(x)
                out[slot]=x
                del expiry[x]
        if not jobs:
            break
        x=src.draw()
        if x in jobs:
            slot,kind=jobs.pop(x)
            if kind==1:
                del expiry[x]
            elif rng.random() < -math.expm1(-c*t)*(c*t)**(d-1):
                out[slot]=x
    return out


def sample(src,rng,M,m,c,alpha,shared):
    result={}
    while len(result)<M:
        buckets=defaultdict(list)
        for slot in range(M):
            if slot not in result:
                offer=proposal(src,rng,m,c,alpha)
                if offer is not None:
                    label,kind=offer
                    buckets[label].append((slot,kind))
        if shared:
            for i in range(max(map(len,buckets.values()),default=0)):
                jobs={x:q[i] for x,q in buckets.items() if len(q)>i}
                result.update(wave(src,rng,jobs,c,alpha))
        else:
            for x,queue in buckets.items():
                for job in queue:
                    result.update(wave(src,rng,{x:job},c,alpha))
    return tuple(result[i] for i in range(M))


