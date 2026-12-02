"""Exact completion and correct delivery of finite-budget powering on an empirical oracle."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
import json
from math import comb, factorial, prod
from pathlib import Path
import sys

from deadline import analytic
from four_calls import read_selected
from proposal_filter import partitions

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"parallel-nonagent-a1-theory-20261202"))
from power_prefix import old, pattern


def prefix_cdf(counts,k,cap):
    total=sum(counts)
    powers=[sum(w**d for w in counts) for d in range(cap+1)]

    @lru_cache(None)
    def distinct(exponents):
        if not exponents:
            return 1
        head,*tail=exponents
        value=powers[head]*distinct(tuple(tail))
        for j in range(len(tail)):
            collided=tail.copy()
            collided[j]+=head
            value-=distinct(tuple(sorted(collided,reverse=True)))
        assert value>=0
        return value

    cdf=[F(0)]*(cap+1)
    for n in range(k,cap+1):
        r=n-k
        expected_weight=F(0)
        total_tapes=0
        for shape in partitions(r):
            if len(shape)>len(counts):
                continue
            label_permutations=prod(factorial(c) for c in Counter(shape).values())
            position_permutations=factorial(r)//prod(factorial(x) for x in shape)
            label_mass=distinct(shape)//label_permutations
            assert label_mass*label_permutations==distinct(shape)
            mass=position_permutations*label_mass
            total_tapes+=mass
            expected_weight+=mass*old(pattern((x,) for x in shape),k)
        assert total_tapes==total**r
        cdf[n]=comb(n,k)*powers[k]*expected_weight/(total**n)
        assert cdf[n-1]<=cdf[n]<=1
    return cdf


def plurality(counts,grades,cap):
    # State records tape length, maximum count and the number tied at that count.
    # The two weights are total tapes and total correct winners over these tapes.
    states={(0,0,0):(1,0)}
    for weight,grade in zip(counts,grades):
        updated=defaultdict(lambda:[0,0])
        for (n,peak,tied),(mass,correct) in states.items():
            for h in range(cap-n+1):
                m=comb(n+h,h)*(weight**h)
                if h>peak:
                    key=(n+h,h,1)
                    gold=mass*grade
                elif h==peak and h:
                    key=(n+h,peak,tied+1)
                    gold=correct+mass*grade
                else:
                    key=(n+h,peak,tied)
                    gold=correct
                updated[key][0]+=mass*m
                updated[key][1]+=gold*m
        states=updated
    total=sum(counts)
    result=[F(0)]*(cap+1)
    weights=[0]*(cap+1)
    for (n,_,tied),(mass,correct) in states.items():
        weights[n]+=mass
        if tied:
            result[n]+=F(correct,tied*total**n)
    assert weights==[total**n for n in range(cap+1)]
    return result


def exact_schedule_cdfs(counts,k,cap):
    valid=sum(counts)
    p=[F(x,valid) for x in counts]
    moments=[sum(x**j for x in p) for j in range(k+2)]
    sk=moments[k]
    cumulative=prefix_cdf(counts,k,cap)

    @lru_cache(None)
    def regenerate(b):
        if b<k:
            return F(0)
        return sk+sum((moments[j-1]-moments[j])*regenerate(b-j) for j in range(2,k+1))

    @lru_cache(None)
    def dyadic(limit,b):
        if b<k:
            return F(0)
        if limit==k:
            return sk+sum((moments[j-1]-moments[j])*dyadic(2*k,b-j) for j in range(2,k+1))
        if limit>b:
            return cumulative[b]
        return cumulative[limit]+(1-cumulative[limit])*dyadic(2*limit,b-limit)

    return {"single_prefix":cumulative,"early":[regenerate(n) for n in range(cap+1)],
            "dyadic":[dyadic(k,n) for n in range(cap+1)]}


def score(counts,grades,raw_n,k=8,budgets=(12,18)):
    cap=max(budgets)
    if cap>2*k+2:
        raise ValueError("The aggregate CFTP formula is available through 2k+2.")
    names=("single_prefix","dyadic","early","ordinary_cftp","filtered_cftp","raw_seed_fill","two_pass_fill","plurality")
    valid=sum(counts)
    if not valid:
        return {B:{name:(F(0),F(0)) for name in names} for B in budgets}
    p=[F(x,valid) for x in counts]
    moments=[sum(x**j for x in p) for j in range(k+2)]
    sk=moments[k]
    accuracy=sum(x**k*g for x,g in zip(p,grades))/sk
    schedules=exact_schedule_cdfs(counts,k,cap)
    cumulative=schedules["single_prefix"]
    vote=plurality(counts,grades,cap)
    # A nonconstant length k+1 block has one exception.
    one=k*(sk-moments[k+1])
    two=comb(k+1,2)*sum(x**k*((1-x)**2-(moments[2]-x*x if k==2 else 0)) for x in p)
    gamma=sum(x*((1-x)*(sk-x**k)-(moments[k+1]-x**(k+1))) for x in p)

    def ordinary(n):
        if n<k:
            return [F(0)]*len(p)
        if n<=2*k:
            return [x**k for x in p]
        if n==2*k+1:
            return [x**k*(1+one) for x in p]
        return analytic(p,k)

    conditional=[]
    for n in range(cap+1):
        orig=ordinary(n)
        filt=sum(orig) if n<2*k+2 else sk*(1+one+two+k*k*gamma/2)
        rates={"single_prefix":cumulative[n],"dyadic":schedules["dyadic"][n],"early":schedules["early"][n],
               "filtered_cftp":filt,"raw_seed_fill":sum(ordinary(n-1)),
               "two_pass_fill":sk**2 if n>=2*k else F(0)}
        assert all(0<=x<=1 for x in rates.values())
        if n<3*k:
            assert all(x<=cumulative[n] for x in rates.values())
        row={method:(prob,prob*accuracy) for method,prob in rates.items()}
        row["ordinary_cftp"]=(sum(orig),sum(x*g for x,g in zip(orig,grades)))
        row["plurality"]=(F(n>0),vote[n])
        conditional.append(row)
    result={}
    v=F(valid,raw_n)
    for B in budgets:
        mixture=[comb(B,n)*v**n*(1-v)**(B-n) for n in range(B+1)]
        result[B]={method:tuple(sum(w*conditional[n][method][j] for n,w in enumerate(mixture))
                                for j in range(2)) for method in names}
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ("panel","source","output"):
        ap.add_argument(key,type=Path)
    a=ap.parse_args()
    ids=json.loads(a.panel.read_text())["pilot"]
    selected=read_selected(a.source,ids)
    matrix={}
    for pid in ids:
        hist=Counter()
        marks={}
        for label,g in selected[pid].values():
            if label in (None,""):
                continue
            if marks.setdefault(label,g)!=g:
                raise ValueError("Same-string grading conflict")
            hist[label]+=1
        result=score(list(hist.values()),[marks[x] for x in hist],len(selected[pid]))
        matrix[pid]={b:{m:list(map(float,z)) for m,z in r.items()} for b,r in result.items()}
    sample=next(iter(matrix.values()))
    means={b:{m:[sum(r[b][m][j] for r in matrix.values())/len(ids) for j in range(2)]
              for m in options} for b,options in sample.items()}
    report={"count":len(ids),"k":8,"source":str(a.source.resolve()),
            "columns":["probability_of_return","probability_of_correct_delivery"],
            "means":means,"by_task":matrix}
    with a.output.open("x") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
    print(json.dumps(means))


if __name__=="__main__":
    main()
