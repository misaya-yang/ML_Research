"""Independent literal CFTP comparison and event sampler sanity, no GPU."""
from statistics import mean, variance
import time
from common import Tiered, measure
from exp2_tier_event import sample_costs


def test():
    for a,n,k in [(.3,4,2),(.15,40,2),(.1,200,3),(.5,2,4),(.02,250,4)]:
        x=sample_costs(a,n,k,3500,839)['costs']
        y=measure('cftp',lambda s:Tiered([a,(1-a)/n],[1,n],s),str(k),3500,19)['costs']
        z=abs(mean(x)-mean(y))/(variance(x)/len(x)+variance(y)/len(y))**.5
        print('matched means',a,n,k,f'{mean(x):.6f}',f'{mean(y):.6f}',f'{z:.4f} pooled_SE',flush=True)
        assert z<4
    t=time.monotonic()
    costs=sample_costs(1.48e-6,10**14,2,1000,843)['costs']
    m=mean(costs)
    half=1.96*(variance(costs)/len(costs))**.5
    print('large head-tail, 1000 events',m,[m-half,m+half],time.monotonic()-t,flush=True)
    assert 2.4e6 < m < 3.1e6


if __name__=='__main__':
    test()
