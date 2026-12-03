#!/usr/bin/env python3
"""Exact independent finite-transcript enumerations + adversarial tests."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import prod
from random import Random
from unittest import TestCase,main
from frontier import (hf, exact_cdf, exact_posterior_quality, target_gt, exact_mix_bit,
                      stop_level, posterior_select, optimal_convex_mix, tv,
                      Oracle, cap_optimal, exact_promised)

def likelihood(seq, sigma, theta):
    m=len(sigma)
    return prod(((theta if x%2==sigma[x//2] else 1-theta)/m for x in seq), start=F(1))

def posterior_enumeration(m,n,rho):
    """Brute-force every orientation and every ordered tape, no EGF/count formula."""
    theta=F(rho)/(1+rho)
    states=list(product((0,1),repeat=m))
    text=range(2*m)
    expected=F(0)
    oriented={s:Counter() for s in states}
    grades=[]
    hist=Counter()
    for seq in product(text,repeat=n):
        weight={s: likelihood(seq,s,theta)/len(states) for s in states}
        total=sum(weight.values())
        scores={x:sum(w for s,w in weight.items() if x%2==s[x//2]) for x in text}
        best=max(scores.values())
        ids=[x for x,v in scores.items() if v==best]
        expected+=best
        d=max((abs(seq.count(x)-seq.count(x^1)) for x in text),default=0)
        hist[d]+=total
        grades.append((best/total,d))
        for s,w in weight.items():
            for x in ids: oriented[s][x]+=w*len(states)/len(ids)
    return expected,oriented,grades,hist

class TestFrontier(TestCase):
    def test_exhaustive(self):
        checks=0
        for m,nmax in ((1,5),(2,5),(3,4)):
          for rho in (F(5,4),F(2),F(4)):
           for n in range(nmax+1):
            q,ori,grades,hist=posterior_enumeration(m,n,rho)
            self.assertEqual(exact_posterior_quality(m,n,rho),q)
            for d in {0,1,n}:
                self.assertEqual(exact_cdf(m,n,rho/(1+rho),d),sum(w for j,w in hist.items() if j<=d))
            for g,j in grades: self.assertEqual(g,hf(rho,j))
            for s,law in ori.items():
                self.assertEqual(sum(law.values()),1)
                for x in range(2*m):
                    self.assertEqual(law[x],(q if x%2==s[x//2] else 1-q)/m)
            checks+=1
        self.assertEqual(checks,51)
    def test_stopping_does_not_make_posterior_wrong(self):
        # Non-symmetric stopping can select orientations, but transcript
        # posterior remains correct when incorporating the complete paid path.
        theta=F(2,3); m=2; cap=4; leaves=set()
        for seq in product(range(4),repeat=cap):
            end=seq.index(0)+1 if 0 in seq else cap
            leaves.add(seq[:end])
        s2=list(product((0,1),repeat=m))
        self.assertEqual(sum(likelihood(t,s2[0],theta) for t in leaves),1)
        for t in leaves:
            tot=sum(likelihood(t,s,theta) for s in s2)
            for x in range(4):
                num=sum(likelihood(t,s,theta) for s in s2 if x%2==s[x//2])
                d=t.count(x)-t.count(x^1)
                v=2**d if d>=0 else F(1,2**(-d))
                self.assertEqual(num/tot,F(v)/(1+v))
    def test_exact_blend_on_every_orientation(self):
        # 4^(3/2)=8, so no floating required; target is an exact 8/9.
        m,n,rho,a=2,9,F(4),F(3,2)
        q=exact_posterior_quality(m,n,rho)
        t=F(8,9)
        self.assertGreater(q,t)
        self.assertEqual(target_gt(rho,a,t),0)
        for floor in (F(1,2),F(4,5)):
            lam = (t-floor)/(q-floor)
            self.assertTrue(0<lam<1)
            self.assertEqual(lam*q+(1-lam)*floor,t)
        # Edge n=0 and exact prior shape: no accidental candidate witness.
        self.assertEqual(exact_posterior_quality(5,0,rho),F(1,2))
    def test_algebraic_coin(self):
        rho,a=F(2),F(11,4)
        self.assertEqual(target_gt(rho,a,F(6,7)),1)
        self.assertEqual(target_gt(rho,a,F(7,8)),-1)
        val=sum(exact_mix_bit(Random(i),rho,a,hf(rho,2),hf(rho,3)) for i in range(3000))/3000
        ideal=((2**2.75)/(1+2**2.75)-.8)/(8/9-.8)
        self.assertLess(abs(val-ideal),.03)
    def test_strong_controls(self):
        self.assertEqual(stop_level(iter([0,1,2,0,3,0,0]).__next__,3),0)
        rng=Random(32)
        a=F(11,4)
        for m in (1,2,12):
            for h in (2,3):
                for n in range(8):
                    self.assertGreaterEqual(exact_posterior_quality(m,n+1,F(2)),exact_posterior_quality(m,n,F(2)))
                    src=Oracle(m,F(2),rng)
                    cap_optimal(m,n,F(2),a,src.draw,rng)
                    self.assertLessEqual(src.n,n)
                src=Oracle(m,F(2),rng)
                exact_promised(src.draw,F(2),a,rng)
                self.assertGreaterEqual(src.n,2)
    def test_tv_convex_control(self):
        p,q,y=[.35,.25,.40],[.20,.50,.30],[.29,.35,.36]
        w,res=optimal_convex_mix(p,q,y)
        self.assertAlmostEqual(w,.4)
        self.assertAlmostEqual(res,0)
        p,q,y=[.4,.6],[.3,.7],[.9,.1]
        self.assertEqual(optimal_convex_mix(p,q,y),(0,tv(p,y)))

if __name__=='__main__': main(verbosity=2)
