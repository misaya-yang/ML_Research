"""Certify finite-cohort values without sampling, fitting models, or reading benchmark rows."""

from fractions import Fraction as F
from math import ceil, comb, floor, lcm, log, log1p
import json

from model import I, II, outcome, test_two_view_worlds


def log_bin(ratio, base):
    """Floating point supplies a guess only; both grid boundaries are compared exactly."""
    j=floor(log(float(ratio))/log1p(float(base-1)))
    while base**j > ratio:
        j-=1
    while base**(j+1) <= ratio:
        j+=1
    return j


def events(base):
    steps=[]
    for n_positive in range(4):
        obs=(1,)*n_positive+(-1,)*(3-n_positive)
        x,y=[F(comb(3,n_positive),2)*outcome(law,obs)[0] for law in (I,II)]
        steps.extend([(log_bin(x/y,base),x,y),(log_bin(y/x,base),y,x)])
    assert sum(x for _,x,_ in steps)==sum(y for _,_,y in steps)==1
    den=lcm(*(p.denominator for _,x,y in steps for p in (x,y)))
    return den, [(j,int(x*den),int(y*den)) for j,x,y in steps]


def advance(distribution, steps):
    result={}
    for k,n in distribution.items():
        for j,w in steps:
            key=k+j
            result[key]=result.get(key,0)+n*w
    return result


def exact_small_n(n,d1,d2):
    """Independent check using exact likelihood products at very small cohort sizes."""
    row=[(F(1),F(1))]
    _,ints=events(F(1001,1000))
    denom=sum(x for _,x,_ in ints)
    for _ in range(n):
        row=[(a*F(x,denom),b*F(y,denom)) for a,b in row for _,x,y in ints]
    return sum(max(F(0),d1*a-d2*b) for a,b in row)/2


def evaluate(grid=4096, checkpoints=(0,1,3,10,40)):
    data=test_two_view_worlds()
    d1,d2=data["signed_mass_both_disagree"]["I"],-data["signed_mass_both_disagree"]["II"]
    baseline=data["two_views_unknown_world_minimax"]
    base=1+F(1,grid)
    cutoff=log_bin(d2/d1,base)
    den,steps=events(base)
    largest=max(F(x,y) for _,x,y in steps)
    first=0
    while largest**first<=d2/d1:
        first+=1
    assert first==7 and largest==F(213,178)
    da,db={0:1},{0:1}
    total=1
    rows={}
    for n in range(max(checkpoints)+1):
        if n in checkpoints:
            assert sum(da.values())==sum(db.values())==total
            pa=F(sum(v for k,v in da.items() if k>cutoff),total)
            pb=F(sum(v for k,v in db.items() if k>cutoff),total)
            fringe=F(sum(v for k,v in da.items() if cutoff-n<k<=cutoff),total)
            lower=(d1*pa-d2*pb)/2
            upper=lower+d1*(1-base**(-n))*fringe/2
            assert 0<=lower<=upper<=d1/2
            if n<=3:
                assert lower<=exact_small_n(n,d1,d2)<=upper
            scale=10**10
            rows[str(n)]={"gain_in_probability_bounds_times_1e10":[floor(lower*scale),ceil(upper*scale)],
                          "total_accuracy_bounds_times_1e10":[floor((baseline+lower)*scale),
                                                             ceil((baseline+upper)*scale)]}
        if n<max(checkpoints):
            da=advance(da,[(k,x) for k,x,_ in steps])
            db=advance(db,[(k,y) for k,_,y in steps])
            total*=den
    return {"two_external_baseline":baseline,"two_external_known_world":data["two_views_known_world"],
            "posterior_odds_threshold":d2/d1,"grid_base":base,"calibration_tasks":rows,
            "largest_single_task_likelihood_ratio":largest,"first_possible_override_after_tasks":first,
            "training_views_per_task":3,"deployment_views_per_task":2,
            "calibration_and_deployment_radius_and_majority_observed":True}


if __name__=="__main__":
    print(json.dumps(evaluate(),default=str,indent=2,sort_keys=True))
