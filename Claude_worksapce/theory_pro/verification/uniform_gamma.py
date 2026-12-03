"""Direct ticket enumeration and 120,000 full raw-label simulations of the two-coin sampler."""
from fractions import Fraction as F
from itertools import product
from math import gamma
import json
import numpy as np


def fall(n, j):
    out = 1
    for z in range(j):
        out *= max(0, n-z)
    return out


def weight(count, h, n, b):
    return sum(fall(x, h) + b*(n-h+1)*fall(x, h-1) for x in count)


def envelope(residual, h, n, b):
    c = list(residual)
    c[c.index(max(c))] += h
    return weight(c, h, n, b)


def histograms(n, p):
    if len(p) == 1:
        yield (n,), p[0]**n
        return
    from math import comb
    for i in range(n+1):
        for c, prob in histograms(n-i, p[1:]):
            yield (i,)+c, comb(n, i)*p[0]**i*prob


def exact_positions():
    count = 0
    for h in range(2, 7):
        n = h+1
        p = (F(1,3), F(2,3))
        b = F(2,7)
        # Enumerate one designated ordered tuple and all possible raw transcripts.
        # Exchangeability supplies the falling-factorial number of its copies.
        base = [F(0),F(0)]
        aux = [F(0),F(0)]
        for labels in product(range(2), repeat=n):
            mass = np.prod([p[i] for i in labels])
            if len(set(labels[:h-1])) > 1:
                continue
            x = labels[0]
            counts = [labels.count(i) for i in range(2)]
            rem = [labels[h:].count(i) for i in range(2)]
            den = envelope(rem,h,n,b)
            assert weight(counts,h,n,b) <= den
            if labels[h-1] == x: base[x] += mass/den
            aux[x] += b*mass/den
        recip = sum(prob/envelope(c,h,n,b) for c,prob in histograms(n-h,p))
        assert base == [recip*u**h for u in p]
        assert aux == [recip*b*u**(h-1) for u in p]
        count += 4
    return count


def simulation():
    rng=np.random.default_rng(12032026)
    p=np.array([.5,1/3,1/6])
    n,h,d,c=8,3,.25,.25
    k=h-1
    b=c/gamma(d)
    z=lambda j: sum(p**j)
    recip=sum(prob/envelope(rem,h,n,b) for rem,prob in histograms(n-h,p))
    J=fall(n,h)*recip
    success=J*c**d*z(h-d)
    prediction=(n+J*(d*z(h)/c+b*z(k-1)))/success
    target=p**(h-d)/z(h-d)
    # Generate actual raw labels for the batch and gates. Unit-rate gaps are free coins.
    completed=[]
    costs=[]
    tally=0
    size=15000
    while tally<120000:
        batch=rng.choice(len(p),(size,n),p=p)
        cnt=(batch[:,:,None]==np.arange(len(p))[None,None,:]).sum(axis=1)
        def falls(a,j):
            y=np.ones_like(a)
            for i in range(j): y*=np.maximum(0,a-i)
            return y
        w1=falls(cnt,h); w2=b*(n-k)*falls(cnt,k)
        weights=np.concatenate([w1,w2],axis=1)
        W=weights.sum(axis=1); valid=W>0
        ticket=np.minimum(((rng.random(size)*W)[:,None]>=weights.cumsum(axis=1)).sum(axis=1),2*len(p)-1)
        second=ticket>=len(p)
        x=ticket%len(p); ind=np.arange(size)
        rem=cnt.copy(); rem[ind,x]-=np.where(second,k,h)
        aux_idx=np.where(second&valid)[0]
        aux_count=rem[aux_idx]
        dummy=(rng.integers(n-k,size=len(aux_idx))[:,None]>=aux_count.cumsum(axis=1)).sum(axis=1)
        rem[aux_idx,dummy]-=1
        rem[ind,rem.argmax(axis=1)]+=h
        den=(falls(rem,h)+b*(n-k)*falls(rem,k)).sum(axis=1)
        select=valid & (rng.random(size)*den<W)
        cost=np.full(size,n)
        win=np.zeros(size,bool)
        first=np.where(select&~second)[0]
        marks=rng.poisson(rng.gamma(d,1/c,len(first))); cost[first]+=marks
        win[first]=True
        for j in range(max(marks,default=0)):
            rows=first[marks>j]
            win[rows]&=rng.choice(len(p),len(rows),p=p)!=x[rows]
        pending=np.where(select&second)[0]; times=np.zeros(size)
        while len(pending):
            cost[pending]+=1; times[pending]+=rng.exponential(size=len(pending))
            hit=rng.choice(len(p),len(pending),p=p)==x[pending]
            done=pending[hit]; v=c*times[done]
            win[done]=rng.random(len(done))<(-np.expm1(-v))*v**(d-1)
            pending=pending[~hit]
        costs.append(cost); completed.append(np.where(win,x,-1))
        tally+=win.sum()
    labels=np.concatenate(completed); raw=np.concatenate(costs)
    ends=np.flatnonzero(labels>=0)[:120000]
    total=np.diff(np.r_[0,raw.cumsum()[ends]])
    freq=np.bincount(labels[ends],minlength=len(p))/len(ends)
    se=total.std(ddof=1)/np.sqrt(len(ends))
    assert abs(total.mean()-prediction)<5*se
    assert np.max(np.abs(freq-target)/np.sqrt(target*(1-target)/len(ends)))<5
    return dict(seed=12032026,outputs=len(ends),p=p.tolist(),n=n,h=h,delta=d,c=c,
                expected_success=success,expected_cost=prediction,observed_cost=total.mean(),
                cost_standard_error=se,observed_source_calls=int(total.sum()),
                target=target.tolist(),observed_frequencies=freq.tolist())


if __name__=="__main__":
    print(json.dumps({"rational_coordinate_equalities":exact_positions(),
                      "gamma_sampler":simulation()},indent=2))
