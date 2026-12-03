"""Algebraic enumeration, a fixed-seed end-to-end regression, and API checks."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import prod, sqrt
import random
import unittest

from calibrated_power import envelope_coin_ratio, sample_calibrated


def slow(y, x):
    total=F(0)
    for i,v in enumerate(y):
        rest=Counter(y[:i]+y[i+1:])
        total+=(F(1,len(y))+(x==v))/(2+max(rest.values(),default=0))
    return total


class Sim:
    def __init__(self, weights, seed):
        self.weights=weights
        self.labels=list(range(len(weights)))
        self.r=random.Random(seed)
        self.calls=0
    def draw_one(self):
        self.calls+=1
        return self.r.choices(self.labels, weights=self.weights)[0]
    def draw_batch(self,n):
        return [self.draw_one() for _ in range(n)]


class TestGate(unittest.TestCase):
    def test_enumeration(self):
        p=[F(1,7),F(2,7),F(4,7)]
        for n in range(1,6):
            b=sum(prod((p[i] for i in rest),start=F(1)) / (2+max(Counter(rest).values(),default=0)) for rest in product(range(3),repeat=n-1))
            s=[F(0)]*4
            for y in product(range(3),repeat=n):
                c=Counter(y); weight=prod(p[i] for i in y)
                for x in range(4):
                    H=F(*envelope_coin_ratio(c,n,x))
                    self.assertEqual(H,slow(y,x))
                    self.assertTrue(0 < H <= 1)
                    s[x]+=weight*H
            for x,px in enumerate(p+[0]):
                self.assertEqual(s[x],b*(1+n*px))

    def test_full_gate_algebra(self):
        # Raise to fourth power to avoid floating arithmetic in the product
        # H(x) q^(3/4) (1-q)^(1/4). This verifies exact weighting.
        p=[F(1,7),F(2,7),F(4,7)]
        n=4
        resids=list(product(range(3),repeat=n-1))
        b=sum(prod(p[i] for i in rest)/(2+max(Counter(rest).values(),default=0)) for rest in resids)
        for x,px in enumerate(p):
            h=sum(prod(p[i] for i in y)*F(*envelope_coin_ratio(Counter(y),n,x)) for y in product(range(3),repeat=n))
            q=n*px/(1+n*px)
            self.assertEqual(h**4*q**3*(1-q),b**4*(n*px)**3)

    def test_sampler(self):
        N=1500
        for alpha,seed in [('1.5',11),('2.75',22),('3.25',33),('3',44)]:
            weights=[1,2,4]
            sim=Sim(weights,seed)
            rr=random.Random(seed*391)
            counts=Counter(sample_calibrated(sim,rr,alpha) for _ in range(N))
            z=sum(w**float(alpha) for w in weights)
            for x,w in enumerate(weights):
                target=w**float(alpha)/z
                self.assertLess(abs(counts[x]-N*target),7*sqrt(N*target*(1-target))+1)
            self.assertGreaterEqual(sim.calls,N)

    def test_bad_scale(self):
        with self.assertRaises(ValueError):
            sample_calibrated(Sim([1],1),random.Random(2),'2.75',0)

if __name__=='__main__':
    unittest.main()
