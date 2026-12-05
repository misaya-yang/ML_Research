import unittest
from mixture_floor import solve
def r(name,d):
    return {'arm':name, 'events_count_at_least':{str(i+1):{'signed_gap':m,'simul_ci':ci} for i,(m,ci) in enumerate(d)}}
class TestProjection(unittest.TestCase):
    def test_middle_bin_is_needed(self):
        x=r('a',[(-.10,[-.12,-.08]),(.15,[.14,.16])])
        self.assertAlmostEqual(solve([x],True)['projected_tv'],.25)
        self.assertAlmostEqual(solve([x],False)['projected_tv'],.22)
    def test_oracle_can_cancel(self):
        a=r('a',[(.12,[.11,.13]),(.04,[.03,.05])])
        b=r('b',[(-.12,[-.13,-.11]),(-.04,[-.05,-.03])])
        self.assertAlmostEqual(solve([a,b],True)['projected_tv'],0)
        self.assertAlmostEqual(solve([a,b],False)['projected_tv'],0)
if __name__=='__main__':unittest.main()
