"""Distribution-specific deterministic certificates for the complete empirical k=8 cost ratio."""

import argparse
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
import json
from math import ceil, comb, sqrt
from pathlib import Path
from statistics import median

from budget_delivery import prefix_cdf
from pair_floor import pair_floor


SCALE=10**12


def down(x):
    return F(x.numerator*SCALE//x.denominator,SCALE)


def binomial_tail(n,c,total,t):
    """Rational upper bound on P[Bin(n,c/total) >= t] by a falling-factorial moment."""
    if t<=0:
        return F(1)
    if t>n:
        return F(0)
    if c==total:
        return F(1)
    a=(total*t-c*n+total-c-1)//(total-c)
    h=min(t,32,max(0,a))
    if h==0:
        return F(1)
    return min(F(1),F(comb(n,h)*c**h,comb(t,h)*total**h))


def upper_prefix_cost(weights,k,subdivisions=8):
    d,total=len(weights),sum(weights)
    p=[F(c,total) for c in weights]
    moments=[sum(x**j for x in p) for j in range(k+1)]
    sk=moments[k]
    if d==1:
        return F(k)
    exact=prefix_cdf(weights,k,2*k+2)
    classes=Counter(weights)
    peak=max(weights)/total
    @lru_cache(None)
    def lower_success(n):
        if n<len(exact):
            return exact[n]
        r=n-k
        peak_sd=sqrt(r*peak*(1-peak))
        options={r}
        for z in (1,2,3,4):
            options.add(min(r,ceil(r*peak+z*peak_sd+z*z/6)))
        choose=[comb(r,j)*comb(k,j) for j in range(min(k-1,r)+1)]
        best=F(comb(r+k,k)-comb(r,k))
        for m in options:
            inflation=F(comb(m+k,k)-comb(m,k))
            if m<r:
                for c,multiplicity in classes.items():
                    probability=F(c,total)
                    inflation+=multiplicity*sum(coef*probability**j*binomial_tail(r-j,c,total,m+1-j)
                                                for j,coef in enumerate(choose))
            best=min(best,inflation)
        # Jensen on the leave-k-out residual.
        lower=comb(n,k)*sk/(comb(r,k)*sk+best)
        max_count=(n+d-1)//d
        lower=max(lower,1-F(k*k,max_count+1))
        return down(lower)

    limit=k
    while limit<4*d*k*k:
        limit*=2
    boundaries={k,limit}
    lengths=[]
    n=2*k
    while n<=limit:
        lengths.append(n)
        start=n//2
        for j in range(subdivisions+1):
            boundaries.add(start+(n-start)*j//subdivisions)
        n*=2
    bounds=sorted(boundaries)
    cumulative={k:F(k)}
    survival_sum=F(k)
    prior=F(0)
    for left,right in zip(bounds,bounds[1:]):
        prior=max(prior,lower_success(left))
        survival_sum+=(right-left)*(1-prior)
        cumulative[right]=survival_sum
    first=1+sum(moments[1:k])
    upper=first
    reach=1-sk
    for n in lengths:
        upper+=reach*cumulative[n]
        reach*=1-lower_success(n)
    next_n=2*limit
    tail_failure=F(k*k,(next_n+d-1)//d+1)
    assert 2*tail_failure<1
    upper+=reach*next_n/(1-2*tail_failure)
    return upper


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("laws",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    k=8
    items=json.loads(args.laws.read_text())
    results=[]
    for item in items:
        w=tuple(item["counts"])
        p=[F(c,sum(w)) for c in w]
        cftp,mu,pair=pair_floor(w,k)
        early=(1+sum(sum(x**j for x in p) for j in range(1,k)))/sum(x**k for x in p)
        upper=upper_prefix_cost(w,k)
        ratio=down(min(cftp,early)/upper)
        results.append({"pid":item["pid"],"labels":len(w),"pair":pair,
                        "mean_first_kfold":float(mu),"exact_early":float(early),
                        "cftp_lower":float(down(cftp)),"prefix_upper":float(-down(-upper)),
                        "ratio_lower":float(ratio),"ratio_lower_rational":str(ratio)})
    ratios=[F(x["ratio_lower_rational"]) for x in results]
    report={"k":k,"documents":len(results),"model_draws":0,"simulated_oracle_draws":0,
            "guaranteed_above_1p5":sum(x>F(3,2) for x in ratios),
            "median_ratio_lower":float(median(ratios)),"mean_ratio_lower":float(sum(ratios)/len(ratios)),
            "by_problem":results}
    with args.output.open("x") as out:
        json.dump(report,out,indent=2)
        out.write("\n")
    print(json.dumps({key:v for key,v in report.items() if key!="by_problem"}))


if __name__=="__main__":
    main()
