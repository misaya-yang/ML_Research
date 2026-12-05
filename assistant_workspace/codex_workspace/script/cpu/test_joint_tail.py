import ast
from collections import Counter
import importlib.util
from pathlib import Path
import unittest
import numpy as np
from scipy.stats import binom
import joint_tail as jt

class TestJointTail(unittest.TestCase):
    def test_native_formula_and_singletons(self):
        # Pull only the weights AST from the repository native runner if present.
        # No model, torch or notebook dependencies needed.
        here=Path(__file__).resolve().parent
        native=here/'native_kernel_reference.py'
        if not native.is_file():native=here.parent/'gpu/xl80-v2/kernel.py'
        if native.is_file():
            b=next(x for x in ast.parse(native.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='weights')
            gl={'np':np};exec(compile(ast.Module(body=[b],type_ignores=[]),str(native),'exec'),gl); ref=gl['weights']
        else:
            def ref(c,arm):
                x=np.asarray(list(c.values()),float);n=sum(x);a=x/n
                if arm=='paid_switch': arm='factorial' if sum(x==1)/len(x)>.50 else 'jackknife'
                if arm=='factorial': z=x*(x-1)*np.maximum(x-.5,0)**.75
                elif arm=='jackknife': z=np.maximum(n*a**2.75-(n-1)*(a*((x-1)/(n-1))**2.75+(1-a)*(x/(n-1))**2.75),0)
                else:z=x**2.75
                return z if np.any(z) else x**2.75
        for seq in ([0,4,1,3,32,32,32,35,35], list(range(79)), [3]*20+[70]*5, [5]*100):
            c=Counter(seq); counts=np.bincount(seq,minlength=80)
            actual=jt.masses(*jt.occupancy(counts),len(seq))
            for j,name in enumerate(jt.ARMS[:4]):
                w=np.array(ref(c,name)); wanted=w[np.array(list(c))>=jt.H].sum()/w.sum()
                self.assertAlmostEqual(actual[j],wanted,places=11)
    def test_split_analytic(self):
        for t in (0.,.02,.1,.5,1.):
            ks=(1,5,10)
            np.testing.assert_allclose(jt.splitprob(8,ks,[t]*4),binom.sf(np.array(ks)-1,32,t),atol=2e-15)
    def test_rao_blackwell_before_absolute(self):
        # Marginally Bernoulli(1/2) despite conditional point masses. Averaging
        # |bias| here gives 0.5 when true mixture discrepancy is zero.
        s=jt.summarize(4000,2000.,2000.,.5,1,.95)
        self.assertEqual(s['signed_gap'],0);self.assertEqual(s['joint_tv_lower95'],0)
    def test_target_and_bank(self):
        for name,(k,t) in jt.SPECS.items():
            p,tail=jt.source(name); self.assertAlmostEqual(p.sum(),1.,places=12)
            self.assertAlmostEqual(tail,t,places=12)
            self.assertLessEqual(tail,1.)
            self.assertGreater(len(jt.cuts(128,t)),0)
        x=jt.unit(('mid4096',128,128,37,0,3))
        y=jt.unit(('mid4096',128,128,37,0,3))
        np.testing.assert_array_equal(x[3],y[3])
    def test_certificates_bounded(self):
        for mean in (0.,.2,1.):
            s=jt.summarize(300,300.*mean,300.*mean**2,.4,8,.95)
            self.assertLessEqual(s['simul_ci'][0],s['signed_gap'])
            self.assertGreaterEqual(s['simul_ci'][1],s['signed_gap'])
            self.assertLessEqual(s['joint_tv_lower95'],abs(s['signed_gap']))
if __name__=='__main__': unittest.main()
