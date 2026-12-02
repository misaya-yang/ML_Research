"""Choose a single evidence source before observing its vote, using calibrated ranges."""

import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog


def policy(masses,lower,upper,global_lo,global_hi):
    pi=np.asarray(masses,dtype=float)
    L,U=np.asarray(lower,dtype=float),np.asarray(upper,dtype=float)
    low,high=np.asarray(global_lo,dtype=float),np.asarray(global_hi,dtype=float)
    if L.shape!=U.shape or L.ndim!=2 or pi.shape!=(L.shape[0],) or low.shape!=(L.shape[1],) or high.shape!=low.shape:
        raise ValueError("Inconsistent stratum/source dimensions")
    if not (np.all(pi>0) and abs(pi.sum()-1)<1e-10 and np.all((L>=.5)&(L<=U)&(U<=1))):
        raise ValueError("Bins must have positive masses and chance-or-better accuracy ranges")
    means=np.maximum(low,pi@L)
    if np.any(means>np.minimum(high,pi@U)+1e-12):
        raise ValueError("Infeasible global accuracies")
    b,j=L.shape
    c=np.r_[np.zeros(b*j),pi]
    inequalities=np.zeros((b*j,b*j+b))
    equalities=np.zeros((j,b*j+b))
    for i in range(b):
        for s in range(j):
            ix=i*j+s
            inequalities[ix,ix]=1
            inequalities[ix,b*j+i]=-1
            equalities[s,ix]=pi[i]
    solution=linprog(c,A_ub=inequalities,b_ub=np.zeros(b*j),A_eq=equalities,b_eq=means,
                     bounds=[*zip(L.ravel(),U.ravel()),*[(None,None)]*b],method="highs")
    if not solution.success:
        raise ValueError(solution.message)
    routing=(-solution.ineqlin.marginals.reshape(b,j))/pi[:,None]
    if np.min(routing)<-1e-9 or np.max(np.abs(routing.sum(axis=1)-1))>1e-8:
        raise ArithmeticError("Dual does not define a probability vector")
    return {"guarantee":float(solution.fun),"choose_probabilities":np.maximum(routing,0).tolist(),
            "least_favourable_conditional_accuracy":solution.x[:b*j].reshape(b,j).tolist()}


def two_source(masses,lower,upper,means):
    a,q=means
    value=[sum(p*max(l) for p,l in zip(masses,lower)),
           a+sum(p*max(0,l[1]-u[0]) for p,l,u in zip(masses,lower,upper)),
           q+sum(p*max(0,l[0]-u[1]) for p,l,u in zip(masses,lower,upper)),
           a+q-sum(p*min(u) for p,u in zip(masses,upper))]
    return max(value),value.index(max(value))


def choose(routing,stratum,uniform_draw):
    if not 0<=uniform_draw<1:
        raise ValueError("Provide an independent uniform draw on [0,1)")
    total=0.
    row=routing[stratum]
    for j,probability in enumerate(row):
        total+=probability
        if uniform_draw<total:
            return j
    return max(i for i,v in enumerate(row) if v>0)


def examples():
    half=F(1,2);masses=[half,half];means=[F(4,5)]*2
    lower=[[half,half],[half,half]]
    upper=[[1,F(7,10)],[F(7,10),1]]
    val,index=two_source(masses,lower,upper,means)
    assert val==F(9,10) and index==3
    crossed=policy(masses,lower,upper,means,means)
    assert abs(crossed["guarantee"]-.9)<1e-9
    eta=F(1,10)
    l=[[F(3,5),F(4,5)-eta],[F(19,20),F(4,5)-eta]]
    u=[[F(3,5),F(4,5)+eta],[F(19,20),F(4,5)+eta]]
    m=[F(31,40),F(4,5)]
    assert two_source(masses,l,u,m)[0]==F(33,40)
    soft=policy(masses,l,u,m,m)
    assert abs(soft["guarantee"]-33/40)<1e-9
    eligible=[(0,1),(1,2),(0,2)]
    low=[[half]*3 for _ in range(3)]
    high=[[1 if j in eligible[i] else half for j in range(3)] for i in range(3)]
    q=[F(2,3)]*3
    triangle=policy([F(1,3)]*3,low,high,q,q)
    assert abs(triangle["guarantee"]-.75)<1e-9
    # Each source has two eligible bins. The worst endpoint puts its unit of
    # excess accuracy in the one of these two bins used less often by the policy.
    all_deterministic=[]
    for assignment in product(range(3),repeat=3):
        protected=sum(all(assignment[i]==j for i,pair in enumerate(eligible) if j in pair) for j in range(3))
        all_deterministic.append(half+F(protected,6))
    assert max(all_deterministic)==F(2,3)
    return {"crossed_upper_bounds":crossed,"known_self_with_tolerance":soft,"three_source":triangle,
            "three_source_best_deterministic":str(max(all_deterministic)),
            "deterministic_policies_checked":len(all_deterministic)}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    a=ap.parse_args()
    result=examples()
    with a.output.open("x") as stream:
        json.dump(result,stream,indent=2)
        stream.write("\n")
    print({k:(v["guarantee"] if isinstance(v,dict) else v) for k,v in result.items()})
