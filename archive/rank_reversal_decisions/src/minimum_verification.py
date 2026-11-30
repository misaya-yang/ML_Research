"""Find the fewest score rows sufficient to prove one realized strict reversal.

For a fixed number of omissions, a state using no more of either strict budget
dominates the other state. Updating counts in descending order uses each row once.
The integer Pareto frontier is exact; if a caller's memory cap would be exceeded
the previous witness and dual bound remain valid.
"""
from fractions import Fraction
from math import lcm
from evidence_floor import evidence_floor


def minimum_verification(differences,weights,limit=150000):
    base=evidence_floor(differences,weights)
    if base["exact"]:return base|{"closure":"analytical or exact subset search","peak_frontier":0}
    n=sum(map(len,differences));T=len(weights);u=Fraction(1,T)
    max_omit=n-base["min_verified_lower"]
    a_budget=-base["uniform_gap"];b_budget=base["weighted_gap"]
    items=[]
    for t,y in enumerate(differences):
        for j,score in enumerate(y):
            ac=u*(1-score)/len(y);bc=weights[t]*(1+score)/len(y)
            if ac<a_budget and bc<b_budget:items.append((t,j,ac,bc))
    a_scale=lcm(a_budget.denominator,*(a.denominator for _,__,a,b in items))
    b_scale=lcm(b_budget.denominator,*(b.denominator for _,__,a,b in items))
    ca=int(a_budget*a_scale);cb=int(b_budget*b_scale)
    fronts=[[(0,0,0)]]+[[] for _ in range(max_omit)]
    peak=1;witness=None;processed=0
    for item_idx,(_,__,aa,bb) in enumerate(items):
        processed+=1;cost_a=int(aa*a_scale);cost_b=int(bb*b_scale)
        for k in range(min(max_omit,item_idx+1),0,-1):
            add=[(a+cost_a,b+cost_b,mask|(1<<item_idx)) for a,b,mask in fronts[k-1] if a+cost_a<ca and b+cost_b<cb]
            if not add:continue
            if len(add)+len(fronts[k])>limit:return base|{"closure":"frontier cap; certified interval retained","peak_frontier":peak}
            keep=[];best_b=cb
            for rec in sorted(fronts[k]+add):
                if rec[1]<best_b:keep.append(rec);best_b=rec[1]
            fronts[k]=keep;peak=max(peak,len(keep))
        if fronts[max_omit]:
            witness=fronts[max_omit][0][2];break
    if witness is None:
        best_count=max(k for k,group in enumerate(fronts) if group)
        witness=fronts[best_count][0][2]
    omitted={(a,b) for ix,(a,b,_,__) in enumerate(items) if witness & (1<<ix)}
    checked=[(t,j) for t,z in enumerate(differences) for j,_ in enumerate(z) if (t,j) not in omitted]
    used_a=sum((aa for t,j,aa,bb in items if (t,j) in omitted),Fraction())
    used_b=sum((bb for t,j,aa,bb in items if (t,j) in omitted),Fraction())
    if used_a>=a_budget or used_b>=b_budget:raise AssertionError("Invalid DP witness")
    return base|dict(min_verified_lower=len(checked),min_verified_upper=len(checked),exact=True,
                     verified_witness=tuple(checked),omitted_witness=tuple(sorted(omitted)),
                     worst_uniform=base["uniform_gap"]+used_a,worst_weighted=base["weighted_gap"]-used_b,
                     closure="exact two-budget Pareto frontier",peak_frontier=peak,processed=processed)
