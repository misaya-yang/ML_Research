#!/usr/bin/env python3
"""Reuse the certified early rows; fill misses by a fixed fair residual transport."""
from bisect import bisect_right
from fractions import Fraction
from math import comb
from random import SystemRandom
import json
import hashlib
from binary_alt_independent_runtime import ColumnThinnedExact
from binary_residual_runtime import powered_bit


def residual_transport(fast):
    n,m,h=fast.n,fast.m,fast.den
    mass=[comb(n,c) for c in range(n+1)]
    a=[mass[c]*(h-sum(w for _,w in fast.rows.get(c,[]))) for c in range(n+1)]
    z=[h*(comb(m,b)<<(n-m)) for b in range(m+1)]
    for c,row in fast.rows.items():
        for b,w in row:
            z[b]-=mass[c]*w
    assert all(v>=0 for v in a+z) and sum(a)==sum(z)
    miss=[[] for v in a]
    ends=[]; end=0
    for v in z:
        end+=v; ends.append(end)
    start=0
    for c,v in enumerate(a):
        if not v:
            continue
        stop=start+v
        index=bisect_right(ends,start)
        while start<stop:
            length=min(stop,ends[index])-start
            if length:
                miss[c].append((index,length))
                start+=length
            index+=1
        assert sum(w for _,w in miss[c])==v
    assert start==ends[-1]
    dense=[]
    for c,x in enumerate(mass):
        d={}
        for b,w in fast.rows.get(c,[]):
            if w:
                d[b]=d.get(b,0)+x*w
        for b,w in miss[c]:
            d[b]=d.get(b,0)+w
        assert sum(d.values())==h*x
        assert all(0<=b<=c and m-b<=n-c for b in d)
        dense.append(sorted(d.items()))
    return mass,miss,dense


class Provisional:
    def __init__(self):
        self.exact=ColumnThinnedExact()
        self.mass,self.miss,self.dense=residual_transport(self.exact.fast)
    def run(self, draw_bit, rng=None, exact_on_miss=False):
        """Return (word, used_fallback). Set exact_on_miss before reading any inputs.

        Approximate mode consumes 294 raw reads. Exact mode instead executes
        the original residual on a miss. Fast paths and words coincide under
        the same input/coins; switching mode based on observed events would
        change the contract.
        """
        rng=SystemRandom() if rng is None else rng
        if exact_on_miss:
            counters={}
            result=self.exact.run(draw_bit,rng,counters)
            return result,counters["route"]=="residual"
        c=0
        for _ in range(self.exact.fast.n):
            b=draw_bit()
            if type(b) is not int or b not in (0,1):
                raise ValueError("nonbinary input")
            c+=b
        den=self.exact.fast.den
        u=rng.randrange(den)
        for b,w in self.exact.fast.rows.get(c,[]):
            if u<w:
                return self.permute(b,rng),False
            u-=w
        row=self.miss[c]; j=rng.randrange(sum(w for _,w in row))
        for b,w in row:
            if j<w:
                return self.permute(b,rng),True
            j-=w
        raise AssertionError("invalid residual probability row")
    def offer(self, draw_bit, rng=None):
        """Return provisional word plus idempotent finalizer for the SAME request.

        If every finalizer runs, definitive outputs have the exact law.
        Selective finalization based on the words is not an exact-output API.
        The raw callback and any paid microbatch buffer must stay attached
        to this request when finalizing; no provider or p switching.
        """
        rng=SystemRandom() if rng is None else rng

        def draw():
            b=draw_bit()
            if type(b) is not int or b not in (0,1):
                raise ValueError("nonbinary input")
            return b

        c=sum(draw() for _ in range(self.exact.fast.n))
        jump=rng.randrange(self.exact.fast.den)
        for b,w in self.exact.fast.rows.get(c,[]):
            if jump<w:
                exact=self.permute(b,rng)
                return exact,lambda:exact
            jump-=w

        row=self.miss[c]
        u=rng.randrange(sum(w for _,w in row))
        for b,w in row:
            if u<w:
                initial=self.permute(b,rng)
                break
            u-=w
        else:
            raise AssertionError("invalid residual probability row")

        completed=None
        def finalize():
            nonlocal completed
            if completed is not None:
                return completed
            a=sum(powered_bit(draw,rng,1) for _ in range(self.exact.fast.m))
            v=sum(draw() for _ in range(self.exact.s))
            u=sum(powered_bit(draw,rng,0) for _ in range(self.exact.ell))
            w=self.exact.weights(2*c+3*a+2*v+u)
            if min(w)<0 or sum(w)<=0:
                raise AssertionError("uncertified/zero failure column")
            z=rng.randrange(sum(w))
            for b,value in enumerate(w):
                if z<value:
                    completed=self.permute(b,rng)
                    return completed
                z-=value
            raise AssertionError("invalid exact-residual row")
        return initial,finalize

    def offer_marked(self,draw_row,label,rng=None):
        """Both responses choose distinct original observations by label alone."""
        seen={0:[],1:[]}
        def proxy():
            row=draw_row()
            b=label(row)
            if type(b) is not int or b not in (0,1):
                raise ValueError("nonbinary label")
            seen[b].append(row)
            return b
        first,finish=self.offer(proxy,rng)
        def select(y):
            pos={0:0,1:0}; out=[]
            for b in y:
                out.append(seen[b][pos[b]])
                pos[b]+=1
            return tuple(out)
        return select(first),lambda:select(finish())

    def permute(self,b,rng):
        y=[1]*b+[0]*(self.exact.fast.m-b); rng.shuffle(y); return tuple(y)


def numeric_tv(ker,p):
    n,m,h=ker.exact.fast.n,ker.exact.fast.m,ker.exact.fast.den
    q=p**1.5/(p**1.5+(1-p)**1.5)
    out=[0.]*(m+1)
    for c,row in enumerate(ker.dense):
        for b,w in row:
            out[b]+=(p**c*(1-p)**(n-c))*(w/h)
    return .5*sum(abs(x-comb(m,b)*q**b*(1-q)**(m-b)) for b,x in enumerate(out))


def serialize_summary(ker):
    w=hashlib.sha256()
    for row in ker.dense:
        w.update(json.dumps(row,separators=(',',':')).encode()+b'\n')
    return {"row_table_sha256":w.hexdigest(),"numeric_TV":{str(p):numeric_tv(ker,p)
            for p in (.4,.425,.45,.46,.47,.48,.49,.5,.51,.52,.53,.54,.55,.575,.6)}}


def certified(ker):
    from binary_quantile_approx_control import bin_interval,q_interval,ceil,S,edges
    n,m,h=ker.exact.fast.n,ker.exact.fast.m,ker.exact.fast.den
    assert m==128 and n==294
    target_mass=[comb(m,j) for j in range(m+1)]

    def fixed_interval(r,grid,size,mass,table,den_factor):
        qlo,qhi=q_interval(r,grid)
        outL,outU=bin_interval(m,qlo,qhi,target_mass)
        inL,inU=bin_interval(size,S*r//grid,ceil(S*r,grid),mass)
        L=[0]*(m+1); U=L.copy()
        for c,row in enumerate(table):
            den=den_factor*mass[c]
            for b,w in row:
                L[b]+=inL[c]*w//den
                U[b]+=ceil(inU[c]*w,den)
        return (Fraction(sum(max(0,x-v,u-y) for x,y,u,v in zip(L,U,outL,outU)),2*S),
                Fraction(sum(max(y-u,v-x) for x,y,u,v in zip(L,U,outL,outU)),2*S))

    grid=5000
    witness=max((fixed_interval(a,grid,n,ker.mass,ker.dense,h)[1],a)
                for a in range(2250,2751))
    v=Fraction(99,400)
    assert Fraction(9,11)**3>Fraction(21,29)**2
    qv=Fraction(24,100)
    gp=Fraction(3,8)/v
    assert (Fraction(3,8)*(Fraction(3,2)*Fraction(16,100)+Fraction(1,10))
            /v**2)<3
    assert m/qv<24**2 and Fraction(142,100)**2>2
    assert Fraction(142,100)*(n/v+gp**2*m/qv)+72<4000
    # Convexity/linear interpolation of l1 norms on each interval.
    bound=witness[0]+Fraction(4000,16*grid**2)

    tuned=[]
    for read in range(m,321):
        masses,baseline=edges(read)
        low,_=fixed_interval(9,20,read,masses,baseline,1)
        tuned.append((low,read))
    baseline_low,best_read=min(tuned)
    assert best_read==288 and bound<baseline_low and bound<Fraction(15,10000)
    def decimals(x,n=10**12):
        return [x.numerator*n//x.denominator/n,
                ceil(x.numerator*n,x.denominator)/n]
    return {"raw":n,"micro64_physical":320,"outputs":m,
            "certified_uniform_TV_at_most":decimals(bound)[1],
            "best_quantile_tuning_logical_reads":best_read,
            "quantile_tunings_tested":len(tuned),
            "best_tuned_quantile_point_TV_at_least":decimals(baseline_low)[0],
            "quantile_witness_p":.45,"grid_points":501,
            "max_grid_upper_p":witness[1]/grid,
            "max_grid_upper_TV":decimals(witness[0])[1],
            "scoped_to_p":[.45,.55],
            "exact_at_p50_by_integer_transport":True}

if __name__=="__main__":
    import argparse
    arg=argparse.ArgumentParser()
    arg.add_argument("--certify",action="store_true")
    a=arg.parse_args(); k=Provisional(); result=serialize_summary(k)
    if a.certify:
        result["interval_certificate"]=certified(k)
    print(json.dumps(result,indent=2,sort_keys=True))
