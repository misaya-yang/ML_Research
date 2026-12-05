#!/usr/bin/env python3
"""Outward-rounded four-burst and eventual paid-cost comparison for alpha=11/4."""
import json
from fractions import Fraction as F
from math import isqrt
from rational_275_prefix_escort_32 import PrefixExact275,H,M,ELL,EARLY,fourth_bounds
from binary_alt_independent_audit import bound_interval
CAP=256

def direct_bounds(p):
 D=1<<192
 def upper(x):return (x.numerator*D+x.denominator-1)//x.denominator
 def up(x):return (x+D-1)//D
 hit=[0]*(CAP+1);fail=[0]*(CAP+1);keep=F(1);a,b=p,1-p
 fail[2]=upper(2*a*b)
 xa,xb=a*a,b*b
 for j in range(1,CAP-1):
    h=F(3,4*j)
    hit[j+2]=upper(keep*(xa*a+xb*b))
    xa*=b;xb*=a
    fail[j+2]=upper(keep*h*(xa+xb))
    keep*=1-h
 full=hit.copy()
 for j in range(1,CAP+1):
    full[j]+=up(sum(full[j-k]*fail[k] for k in range(2,j-2)))
 r=[D]+[0]*CAP
 for _ in range(M):
    r=[up(sum(r[j-k]*full[k] for k in range(3,j+1))) for j in range(CAP+1)]
 return [F(sum(r[:w+1]),D) for w in (64,128,192,256)]

def sqrt_upper(x):
 d=1<<48
 return F(isqrt(x.numerator*d*d//x.denominator)+1,d)


def certify():
    x=PrefixExact275()
    cells=[]
    for i in range(85,115):
        p,r=F(i,200),F(i+1,200)
        m=(p+r)/2
        diff=(r-p)/2
        outer,inner=(p,r) if r<=F(1,2) else (1-r,1-p)
        _,p_hi=fourth_bounds(outer); _,pp_hi=fourth_bounds(1-outer)
        r_lo,_=fourth_bounds(inner); rr_lo,_=fourth_bounds(1-inner)
        num_hi=2+outer*p_hi**3+(1-outer)*pp_hi**3
        den_lo=inner*inner*r_lo**3+(1-inner)**2*rr_lo**3
        fast,_=bound_interval(x.weights,H,i,i+1,200)
        upper=256-128*(inner**EARLY+(1-inner)**EARLY)+(1-fast)*(M*num_hi/den_lo+ELL/outer+63)
        cdfs=direct_bounds(m)
        cdfs=[q+F(1,2)*sqrt_upper((1+diff**2/(m*(1-m)))**n-1)
              for q,n in zip(cdfs,(64,128,192,256))]
        low=64*(1+sum(max(1-q,0) for q in cdfs))
        assert upper<low
        cells.append({"cell_over_200":[i,i+1],"compiler_paid_upper":float(upper),
                      "direct_paid_lower":float(low),"four_bursts_delivery_lower":float(fast),
                      "paid_improvement_at_least":float(1-upper/low)})
    return {"scope":"each of 30 intervals covers unknown p; no presumed symmetry of the compiled weights",
            "compiler_boundary_uses_same_table":True,"cells":cells,
            "witness_min_paid_improvement":min(z["paid_improvement_at_least"] for z in cells),
            "inner_band_0p43_min_paid_improvement":min(z["paid_improvement_at_least"] for z in cells[1:-1])}

if __name__=="__main__":
    print(json.dumps(certify(),sort_keys=True,indent=2))
