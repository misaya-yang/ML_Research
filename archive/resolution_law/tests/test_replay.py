import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from replay import pass_at_budget,policy_gamma,paired_draws
from profiles import area


def test_replay():
    np.testing.assert_allclose(pass_at_budget([0,.5,1],[2,2,2],4),[0,.75,1])
    np.testing.assert_allclose(pass_at_budget([1],[2],0),[0])
    p=np.array([.25,.75]);g=np.array([1.,0.])
    unit=1-(1-p)*(1-p*(1-g))
    cell=dict(ids=["a","b"],units=["iid","branch2@2"],diff=False,
              arrays={"S":np.c_[p,unit],"C":np.c_[[3,3],[4,4]]})
    np.testing.assert_allclose(policy_gamma(cell,"branch2@2",12),6463/6880)
    cell["arrays"]["S"][:,1]=1-(1-p)*(1-p*(1-g[::-1]))
    np.testing.assert_allclose(policy_gamma(cell,"branch2@2",12),7399/6880)
    assert abs(area([0,.2,.7,1],[0,.2,.7,1]))<1e-12
    np.testing.assert_allclose(area([.2,.6],[.3,.3]),-.16)
    dc={"ids":list(range(64)),"diff":True}
    idx=paired_draws(dc,7,96,12).reshape(7,3,32)
    assert np.all(np.diff(idx,axis=-1)==1)


if __name__=="__main__":
    test_replay()
