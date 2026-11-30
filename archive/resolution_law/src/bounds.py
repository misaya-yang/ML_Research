"""Action-specific population bounds and their prespecified bank plug-in estimates."""
from collections import Counter
import numpy as np
from replay import pass_at_budget,policy_gamma


def depth_for_coupling(cell):
    depths=cell["depths"];a=cell["arrays"]
    # Earliest measured cut with positive mean resolved variance. Otherwise retain
    # the first measured positive cut and report its estimated ceiling.
    resolved=(a["e2"]-a["p2"][:,None]).mean(0)
    return next((t for t,v in zip(depths,resolved,strict=True) if t>0 and v>0),depths[1])


def covariance_ceiling(cell,d,budget,idx=None):
    a=cell["arrays"];n=len(cell["ids"])
    if idx is None:idx=np.arange(n)
    observed=next((j for j,t in enumerate(cell["depths"]) if t>=d),None)
    if observed is None:
        second=a["p"]
    else:
        second=a["e2"][:,observed]
    raw_pair=2*a["p"]-a["p2"]+second-a["p2"]
    p=a["p"];ell=a["ell"]
    if cell["diff"]:
        raw=raw_pair[idx].mean(-1);pp=p[idx].mean(-1);cost=ell[idx].mean(-1)
        hit=np.clip(np.minimum(raw,2*pp),0,1)
        return pass_at_budget(hit,2*cost,budget)/pass_at_budget(pp,cost,budget)
    hit=np.clip(np.minimum(raw_pair,2*p),0,1)
    base=pass_at_budget(p,ell,budget)[idx].mean(-1)
    return pass_at_budget(hit,2*ell,budget)[idx].mean(-1)/base


def smc_ceiling(cell,width,lam,budget,idx=None):
    # D1 has a single event law. Take disjoint root groups for the sample maximum.
    assert cell["diff"] and width in (2,4,8)
    a=cell["arrays"];v=a["Vhat"][:,cell["depths"].index(6),0]
    if idx is None:idx=np.arange(len(v))
    indices=np.asarray(idx)
    assert indices.shape[-1]%width==0
    x=v[indices].reshape(*indices.shape[:-1],-1,width).max(-1).mean(-1)
    p=a["p"][indices].mean(-1);ell=a["ell"][indices].mean(-1)
    envelope=1-(1-x)**(width**3)
    # Multinomial population: each expected ancestor multiplier is bounded by
    # N R/(R+N-1) for weights in [1,R]. The final conditional pass is concave.
    r=np.exp(lam);kappa=width*r/(r+width-1)
    mean_bound=np.minimum(1,p*kappa**3)
    weight_envelope=1-(1-mean_bound)**width
    bound=np.minimum(envelope,weight_envelope)
    return pass_at_budget(bound,width*ell,budget)/pass_at_budget(p,ell,budget)


def entropy_approximation(cell,groups,m,fit_ids,threshold=None):
    # Per-token logit entropy is measured before decoding token t+1.
    if threshold is None:
        eligible=[h for pid in fit_ids for r in groups[pid] if r["kind"]=="base"
                  for h in r["next_token_entropy_nats"][8:]]
        threshold=float(np.quantile(eligible,.9,method="linear"))
    a=cell["arrays"];base_cost=a["C"][:,0];base_success=a["S"][:,0]
    positions=np.asarray([*cell["depths"],m["cap"]])
    indices=[cell["units"].index(f"branch2@{t}") for t in cell["depths"]]
    ss=[];cc=[];all_triggers=[]
    for i,pid in enumerate(cell["ids"]):
        outcomes=[];costs=[]
        sv=[*a["S"][i,indices],base_success[i]]
        cv=[*a["C"][i,indices],base_cost[i]]
        for r in groups[pid]:
            if r["kind"]!="base":continue
            trigger=next((j for j,h in enumerate(r["next_token_entropy_nats"]) if j>=8 and h>threshold),None)
            all_triggers.append(trigger)
            outcomes.append(base_success[i] if trigger is None else np.interp(trigger,positions,sv))
            costs.append(base_cost[i] if trigger is None else np.interp(trigger,positions,cv))
        ss.append(np.mean(outcomes));cc.append(np.mean(costs))
    augmented=dict(cell,units=[*cell["units"],"entropy2"],
                   arrays=dict(a,S=np.column_stack([a["S"],ss]),C=np.column_stack([a["C"],cc])))
    counts=Counter(t for t in all_triggers if t is not None)
    return augmented,dict(entropy_threshold=threshold,m=2,earliest_t=8,threshold_fit_ids=fit_ids,
                          forecast_ids=list(cell["ids"]),dev_trigger_count=sum(counts.values()),
                          dev_bases=len(all_triggers),untriggered_bases=len(all_triggers)-sum(counts.values()),
                          trigger_positions=[dict(prefix_length=t,base_traces=n) for t,n in sorted(counts.items())])
