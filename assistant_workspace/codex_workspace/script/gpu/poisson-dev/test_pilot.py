#!/usr/bin/env python3
"""Law + identical-singleton ablation + paid-clock / decision unit tests; no machine, model or GPU."""
import itertools, random, unittest
from collections import Counter
from packets import sample
from pilot import ratios_and_decision

class Source:
    __slots__=('rng','law','draws')
    def __init__(self,seed,law):self.rng=random.Random(seed);self.law=law;self.draws=0
    def draw(self):
        self.draws+=1
        return 'a' if self.rng.random()<self.law else 'b'

class TestPilot(unittest.TestCase):
    def test_same_m1(self):
        for i in range(40):
            a,b=Source(i,.36),Source(i,.36)
            y=sample(a,random.Random(10+i),1,5,.25,2.75,True)
            z=sample(b,random.Random(10+i),1,5,.25,2.75,False)
            self.assertEqual((y,a.draws),(z,b.draws))
    def test_ordered_joint(self):
        p=.36; q=p**2.75/(p**2.75+(1-p)**2.75); n=4000
        for shared in (False,True):
            src=Source(37,p);rng=random.Random(438)
            ct=Counter(sample(src,rng,2,5,.25,2.75,shared) for _ in range(n))
            for a,b in itertools.product('ab',repeat=2):
                w=(q if a=='a' else 1-q)*(q if b=='a' else 1-q)
                z=abs(ct[a,b]-n*w)/(n*w*(1-w))**.5
                self.assertLess(z,5.5,(shared,a,b,z))
    def test_zero_success_does_not_promote(self):
        rows=[dict(m=m,arm=a,paid=1024,delivered=False,wall=.02) for m in (32,128) for a in ('shared','serial','image')]
        for v in ratios_and_decision([rows],True).values():
            self.assertFalse(v['qualifies'])
            for x in v['arms'].values():self.assertEqual((x['penalized_rows'],x['rmst_s']),(65536,8))
if __name__=='__main__':unittest.main()
