#!/usr/bin/env python3
"""Verify the three-checkpoint winner on every p in [0.33,0.67]."""
from fractions import Fraction as F
import json
from rational_275_three_checkpoint import ThreeCheckpointExact275,H,M,MIN,ELL,PIN
from rational_275_escort_32 import fourth_bounds
from rational_275_prefix_paid_band import direct_bounds,sqrt_upper
from binary_alt_independent_audit import bound_interval


def audit():
    x=ThreeCheckpointExact275()
    final=[int(H*(1-r)+x.sums[1][c]) for c,r in enumerate(x.late_budget)]
    paired={}
    out=[]
    for i in range(66,134):
        j=i+1
        p,q=F(i,200),F(j,200)
        outer,inner=(p,q) if q<=F(1,2) else (1-q,1-p)
        if outer not in paired:
            mid=(outer+inner)/2
            r=(inner-outer)/2
            cdfs=[v+F(1,2)*sqrt_upper((1+r*r/(mid*(1-mid)))**n-1)
                  for v,n in zip(direct_bounds(mid),(64,128,192,256))]
            paired[outer]=64*(1+sum(max(1-v,0) for v in cdfs))
        prev=paired[outer]
        _,ph=fourth_bounds(outer)
        _,qh=fourth_bounds(1-outer)
        f,_=fourth_bounds(inner)
        g,_=fourth_bounds(1-inner)
        a,_=fourth_bounds(outer)
        b,_=fourth_bounds(1-outer)
        scalar=M*(2+outer*ph**3+(1-outer)*qh**3)/(inner**2*f**3+(1-inner)**2*g**3)
        root=(a**(-3)+b**(-3))/(a+b)
        start=inner**MIN+(1-inner)**MIN
        e,_=bound_interval(list(x.sums[0]),H,i,j,200)
        l,_=bound_interval(final,H,i,j,200)
        mu=256-128*start-64*e+(1-l)*(scalar+ELL*root+63)
        old_delay_lower=256-128*(outer**MIN+(1-outer)**MIN)
        assert mu<prev and mu<old_delay_lower
        assert 1-mu/prev>F(289,10000)
        out.append({"cell_over_200":[i,j],"three_bursts_at_least":float(start+e),
                    "four_bursts_at_least":float(l),"paid_at_most":float(mu),
                    "direct_paid_at_least":float(prev),
                    "old_prefix_paid_at_least":float(old_delay_lower),
                    "saving_vs_direct_at_least":float(1-mu/prev)})
    return {"interval":[.33,.67],"table_sha256":PIN,"cells":out,
            "min_four_bursts":min(z["four_bursts_at_least"] for z in out),
            "min_paid_saving_vs_direct":min(z["saving_vs_direct_at_least"] for z in out),
            "max_paid":max(z["paid_at_most"] for z in out)}

if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True))
