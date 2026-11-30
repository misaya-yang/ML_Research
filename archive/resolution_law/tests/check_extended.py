"""Exact small-state checks for selection, evidence timing, aggregation and estimation."""
from fractions import Fraction as F
from itertools import combinations, product
from math import comb, log, sqrt
import json
import os
from pathlib import Path
import random


def psi(v,n):
    return 1-(1-v)**n


def one(index):
    seed=932811+index
    rng=random.Random(seed)
    q=F(rng.randint(1,7),8)
    values=[F(rng.randint(0,8),8) for j in range(3)]
    parent=[F(rng.randint(0,8),8) for j in range(2)]
    pick=rng.randint(1,3)
    feasible=list(combinations(range(3),pick))
    best=sorted(values,reverse=True)[:pick]
    oracle=sum(best)/pick
    exact_best=max(sum(values[j] for j in chosen)/pick for chosen in feasible)
    def pass_set(indices):
        last=F(1)
        for j in indices: last*=1-values[j]
        return 1-last
    pass_best=max(pass_set(jj) for jj in feasible)
    pass_order=pass_set(sorted(range(3),key=values.__getitem__,reverse=True)[:pick])
    # Jensen upper bias of noisy top-one: exhaust Bernoulli pilot estimates K=1.
    noisy=F(0)
    for ys in product([0,1],repeat=3):
        w=F(1)
        for y,v in zip(ys,values): w*=v if y else 1-v
        noisy+=w*max(ys)
    # Two rounds of two offspring each. Parents produce a productive child with
    # probability parent[i]. Productive children then have success probability q.
    # Enumerate both ancestor choices (with replacement) and optimal final replication.
    oracle_two=F(0)
    for a,b in product(range(2),repeat=2):
        possible=F(0)
        for x,y in product([0,1],repeat=2):
            w=(parent[a] if x else 1-parent[a])*(parent[b] if y else 1-parent[b])
            possible+=w*psi(max(x,y)*q,2)
        oracle_two=max(oracle_two,possible)
    bound=psi(max(parent)*q,4)
    e6=max(abs(oracle-exact_best),abs(pass_best-pass_order),F(0),max(values)-noisy,oracle_two-bound)
    # Independent disclosure time with a fixed horizon: conditional V is p or Y.
    n=rng.randrange(2,9); t=rng.randrange(n+1); p=q; c=F(t,n)
    var=(1-p)*c*p*p+p*c*(1-p)**2
    e7=abs(var/(p*(1-p))-c)
    # Fixed common unit cost, integer budget: compare repeated sampling by
    # direct binomial enumeration. Test Jensen for the cost-normalized hazard
    # numerically by an independently evaluated, nonnegative remainder.
    probs=[F(rng.randint(1,7),8) for _ in range(3)]
    units=rng.randint(2,5)
    actual=sum(sum(comb(units,j)*v**j*(1-v)**(units-j) for j in range(1,units+1)) for v in probs)/3
    average=sum(psi(v,units) for v in probs)/3
    z=[-log(1-float(x)) for x in probs]; zbar=sum(z)/3
    from math import exp
    gap=1-exp(-units*zbar)-float(actual)
    upper=units*units*sum((x-zbar)**2 for x in z)/6
    e8=max(float(abs(actual-average)),-gap,gap-upper,0.)
    # U-statistic for m failures among K iid Bernoulli suffixes within a state.
    k=rng.randrange(3,10); m=rng.randrange(1,k+1)
    pmf=[comb(k,s)*q**s*(1-q)**(k-s) for s in range(k+1)]
    obs=[F(comb(k-s,m),comb(k,m)) for s in range(k+1)]
    f=1-q
    variance=sum(pr*(u-f**m)**2 for pr,u in zip(pmf,obs))
    overlap=sum(F(comb(m,j)*comb(k-m,m-j),comb(k,m))*(f**(2*m-j)-f**(2*m))
                for j in range(m+1))
    e9=max(abs(sum(pr*u for pr,u in zip(pmf,obs))-f**m),abs(variance-overlap))
    # Separate simulation with a simultaneous, finite-sample Hoeffding pilot
    # on independent bank-free paired outcomes; validate the charging inequality
    # exactly whenever the pre-charge ranking is safe.
    n0=64; alpha=.05; baseline=probs[0]
    estimates=[]
    for arm in probs[1:]:
        dr=sum((rng.random()<arm)-(rng.random()<baseline) for i in range(n0))/n0
        estimates.append(dr-sqrt(2*log(2/alpha)/n0))
    winner=max(range(len(estimates)),key=estimates.__getitem__)
    selected=estimates[winner]>0
    chosen=probs[1+winner] if selected else baseline
    # Two policies per pair, two comparisons, N independent pilot pairs each.
    pilot_units=2*len(estimates)*n0
    deployment_size=rng.choice([64,128,256])
    pilot=pilot_units//deployment_size
    assert pilot*deployment_size==pilot_units
    budget=rng.randint(5,10)
    charged=psi(chosen,budget-pilot)
    safe=chosen>=baseline
    lower=F(budget-pilot,budget)*psi(baseline,budget)
    e10=max(F(0),lower-charged) if safe else F(0)
    return dict(index=index,seed=seed,errors={"T6":str(e6),"T7":str(e7),"T8":e8,"T9":str(e9),"T10":str(e10)},
                pilot_selected=selected,unsafe_choice=not safe,charge_shortfall=charged<lower,
                pilot_units=pilot_units,deployment_size=deployment_size,charged_per_problem=pilot,
                simultaneous_covered=all(l<=float(a-baseline) for l,a in zip(estimates,probs[1:])),
                safe_event=safe)


if __name__=="__main__":
    with (Path(os.environ["RL_RUN_DIR"])/"rows.jsonl").open("w") as f:
        for idx in range(2000):
            f.write(json.dumps(one(idx))+"\n")
