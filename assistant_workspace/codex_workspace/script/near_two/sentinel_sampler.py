"""Numerics only. Mathematical sampler takes ideal private random bits."""
from bisect import bisect
from collections import Counter
from math import exp, gamma, sqrt
from random import Random
from itertools import accumulate
import json
from pathlib import Path
import sys
from fractional_power import cftp

class Raw:
    def __init__(self,p,r):self.r=r;self.cdf=list(accumulate(p));self.cdf[-1]=1.;self.calls=0
    def draw_one(self):self.calls+=1;return bisect(self.cdf,self.r.random())
class Aug:
    def __init__(self,o,B,r):self.o=o;self.r=r;self.s=1/(1+sqrt(B))
    def draw_one(self):return -1 if self.r.random()<self.s else self.o.draw_one()
def toss(p,d,B,r):
    while True:
        x=cftp(Aug(p,B,r),2)
        if x!=-1:
            t=B*r.random()**(1/d)
            u=r.expovariate(1.)
            while u<=t:
                if p.draw_one()==x:break
                u+=r.expovariate(1.)
            else:return x
        elif r.random()<d:
            x=p.draw_one()
            s=r.expovariate(1.)
            while p.draw_one()!=x:s+=r.expovariate(1.)
            if s>=B and r.random()<(s/B)**(d-1):return x
def choose_B(raw):
    times=[]
    for _ in range(2):
        seen=set();start=raw.calls
        while True:
            x=raw.draw_one()
            if x in seen:break
            seen.add(x)
        times.append(raw.calls-start)
    return max(times)**2

def test():
    r=Random(73891);s={}
    for p in ([.8,.15,.05],[.48,.30,.17,.04,.01]):
        for d in (.01,.20,.7):
            for B in (2.,16.):
                raw=Raw(p,r); n=20000
                c=Counter(toss(raw,d,B,r) for _ in range(n))
                e=[x**(2-d) for x in p];tv=sum(abs(c[j]/n-w/sum(e)) for j,w in enumerate(e))/2
                assert tv<.018,(p,d,B,tv)
                s[f'{p}/{d}/{B}']=dict(TV=tv,mean_calls=raw.calls/n)
    mean=[]
    for K in (64,256,1024):
        for d in (.01,.125,.5):
            raw=Raw([1/K]*K,r);n=400
            for _ in range(n):toss(raw,d,K,r)
            v=raw.calls/n
            mean.append((K,d,v,v/(sqrt(K)+d*K)))
    adaptive=[]
    for K in (64,256,1024):
        for d in (.01,.125,.5):
            raw=Raw([1/K]*K,r);n=400
            for _ in range(n):toss(raw,d,choose_B(raw),r)
            v=raw.calls/n
            adaptive.append((K,d,v,v/(sqrt(K)+d*K)))
    return dict(scope='finite precision diagnostic only',nonuniform=s,uniform=mean,adaptive=adaptive)
if __name__=='__main__':
 print(json.dumps(test(),indent=2))
