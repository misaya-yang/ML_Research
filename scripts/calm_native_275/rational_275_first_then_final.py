#!/usr/bin/env python3
"""A four-burst bounded-TV provisional group with optional exact final repair."""
from fractions import Fraction as F
from functools import lru_cache
import json
from math import comb
from random import Random,SystemRandom

from binary_quantile_approx_control import S,bin_interval,ceil
from rational_275_approx_256 import load, powered_interval,DEN,M,PIN as APPROX_PIN
from rational_275_escort_32 import pick,root,scalar
from rational_275_three_checkpoint import ThreeCheckpointExact275,early_prefix,H,MIN,N0,N1,E,ELL,A,D,PIN


@lru_cache(maxsize=1)
def components():
    """Exact unconditional first-stage mass at each final (raw-count) row."""
    exact=ThreeCheckpointExact275()
    ap=load()
    fallback=[]
    combined=[]
    hden=comb(N1,MIN)
    for c in range(N1+1):
        cd=comb(N1,c)
        base=H*hden*cd
        w=[0]*(M+1)
        w[0]=comb(N1-c,MIN)*H*cd
        w[M]=comb(c,MIN)*H*cd
        for b,v in exact.weights[1][c]:
            w[b]+=v*hden*cd
        for a in range(max(0,c-E),min(c,N0)+1):
            v=comb(N0,a)*comb(E,c-a)*hden
            for b,z in exact.weights[0][a]:
                w[b]+=v*z
        left=base-sum(w)
        assert F(left,base)==exact.late_budget[c]-F(exact.sums[1][c],H)
        if not left:
            row=ap[c]
        else:
            x=[max(0,z*base-k*DEN) for z,k in zip(ap[c],w)]
            t=sum(x)
            if not t:
                raise ArithmeticError("zero provisional support on miss")
            row=[z*DEN//t for z in x]
            row[max(range(M+1),key=x.__getitem__)]+=DEN-sum(row)
        assert all(z>=0 and (not z or b<=c and M-b<=N1-c) for b,z in enumerate(row))
        assert sum(row)==DEN
        result=tuple((b,k*DEN+left*z) for b,(k,z) in enumerate(zip(w,row)) if k or (left and z))
        assert sum(v for _,v in result)==base*DEN
        fallback.append(tuple(row))
        combined.append((base*DEN,result))
    return exact,tuple(fallback),tuple(combined)


class Request:
    def __init__(self,source,label,coins=None,provisional_coins=None):
        self.x,self.fallback,_=components()
        self.source=source
        self.label=label
        self.coins=SystemRandom() if coins is None else coins
        self.provisional_coins=SystemRandom() if provisional_coins is None else provisional_coins
        self.marks=([],[])
        self.used=0
        self.final=None
        self.count=None
        self.first,self.route=self._start()
        if self.route!="provisional":
            self.final=self.first

    def draw(self):
        row=self.source()
        b=self.label(row)
        if type(b) is not int or b not in (0,1):
            raise ValueError("expected opaque binary labels")
        self.marks[b].append(row)
        self.used+=1
        return b

    def _word(self,b,coins):
        z=[0]*(M-b)+[1]*b
        coins.shuffle(z)
        j=[0,0]
        out=[]
        for a in z:
            j[a]+=1
            out.append(self.marks[a][-j[a]])
        return tuple(out)

    def _choose_exact(self,c,stage,remaining):
        if remaining<=0:
            raise ArithmeticError("zero-survival checkpoint encountered")
        row=((b,w*remaining.denominator) for b,w in self.x.weights[stage][c])
        return pick(row,H*remaining.numerator,self.coins)

    def _start(self):
        c=sum(self.draw() for _ in range(MIN))
        if c in (0,MIN):
            return self._word(M if c else 0,self.coins),"certain-unanimous-prefix"
        c+=sum(self.draw() for _ in range(N0-MIN))
        r88=early_prefix(c,N0)
        b=self._choose_exact(c,0,1-r88)
        if b is not None:
            return self._word(b,self.coins),"checkpoint-192"
        c+=sum(self.draw() for _ in range(N1-N0))
        b=self._choose_exact(c,1,self.x.late_budget[c])
        if b is not None:
            return self._word(b,self.coins),"checkpoint-256"
        self.count=c
        b=pick(enumerate(self.fallback[c]),DEN,self.provisional_coins)
        return self._word(b,self.provisional_coins),"provisional"

    def finalize(self):
        """Finish the same request. Exact law is unconditional over all calls."""
        if self.final is None:
            c=self.count
            v=sum(scalar(self.draw,self.coins) for _ in range(M))
            u=sum(root(self.draw,self.coins) for _ in range(ELL))
            k=D*c+A*v+u
            vals=[r[k-A*b] if 0<=k-A*b<len(r) else 0 for b,r in enumerate(self.x.coeff)]
            if not sum(vals):
                raise ArithmeticError("zero residual on genuine paid tape")
            b=pick(enumerate(vals),sum(vals),self.coins)
            self.final=self._word(b,self.coins)
        return self.final


def audit(mesh=10000):
    if mesh%100:
        raise ValueError("mesh must include the exact interval endpoints")
    exact,_,w=components()
    # Avoid relying on floating or implied reflection of the LP solver.
    assert all(w[c][0]==w[-1-c][0] and
               dict(w[c][1])=={M-b:z for b,z in w[-1-c][1]}
               for c in range(N1+1))
    nc=[comb(N1,c) for c in range(N1+1)]
    mc=[comb(M,b) for b in range(M+1)]
    worst=(-1,None)
    for i in range(33*mesh//100,mesh//2+1):
        lq,uq=powered_interval(i,mesh)
        tl,tu=bin_interval(M,lq,uq,mc)
        pl,pu=bin_interval(N1,S*i//mesh,ceil(S*i,mesh),nc)
        hi=[0]*(M+1);lo=hi.copy()
        for c,(den,row) in enumerate(w):
            for b,z in row:
                lo[b]+=pl[c]*z//den
                hi[b]+=ceil(pu[c]*z,den)
        e=sum(max(x-v,y-u) for x,u,v,y in zip(hi,lo,tl,tu))
        if e>worst[0]:
            worst=e,i
    v=F(2211,10000)
    assert F(N1,4)/v<18**2 and F(121*M,16**2)/v**2<18**2
    bound=F(worst[0],2*S)+F(18,mesh)
    assert bound<F(14,1000)
    provisional=0
    for j in range(384):
        p=(j%97)/96
        def maker(seed):
            r=Random(seed); ids=iter(range(1<<20))
            return lambda:(next(ids),int(r.random()<p))
        s={}
        base=exact.run_marked(maker(10491+17*j),lambda r:r[1],Random(331+7*j),s)
        r=Request(maker(10491+17*j),lambda t:t[1],Random(331+7*j),Random(17+5*j))
        assert r.used<=N1 and len(r.first)==len({i for i,_ in r.first})==M
        if r.final is None:
            provisional+=1
        assert r.finalize()==base and r.used==s["logical"]
        saved=r.used
        assert r.finalize()==base and r.used==saved
    assert provisional>0
    return {"three_table":PIN,"approx_table":APPROX_PIN,
            "fixed_point_grid_tv_upper":float(F(worst[0],2*S)),
            "certified_provisional_uniform_ordered_tv_upper":float(bound),
            "interval":[.33,.67],"deadline_paid_upper":N1,"max_grid_p":str(F(worst[1],mesh)),
            "exact_final_path_equivalence_checks":384,"tested_provisional_routes":provisional}


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2))
