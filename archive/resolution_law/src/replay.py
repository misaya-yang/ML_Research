"""Matched expected-cost replay and prediction intervals across independent cohorts."""
from statistics import NormalDist
import numpy as np


def pass_at_budget(s,c,budget):
    s=np.asarray(s,dtype=float);c=np.asarray(c,dtype=float)
    if not all(np.isfinite(x).all() for x in (s,c,budget)) or np.any((s<-1e-12)|(s>1+1e-12)) or np.any(c<=0) or np.any(np.asarray(budget)<0):
        raise ValueError("Invalid success, cost, or budget")
    s=np.clip(s,0,1)
    with np.errstate(divide="ignore",invalid="ignore"):
        hit=-np.expm1(np.log1p(-s)*np.asarray(budget)/c)
    return np.where(np.asarray(budget)==0,0.,hit)


def policy_gamma(cell,name,budget,idx=None,pilot_cost=0):
    a=cell["arrays"]; j=cell["units"].index(name)
    s,c=a["S"][:,j],a["C"][:,j]
    si,ci=a["S"][:,0],a["C"][:,0]
    n=len(s)
    if idx is None: idx=np.arange(n)
    def population(s,c,b):
        if cell["diff"]:
            return pass_at_budget(s[idx].mean(-1),c[idx].mean(-1),b)
        return pass_at_budget(s,c,b)[idx].mean(-1)
    base=population(si,ci,budget)
    if np.any(base<=0):
        raise ValueError("Baseline success is unidentified in a bootstrap sample")
    return population(s,c,max(0,budget-pilot_cost))/base


def paired_draws(cell,count,size,seed):
    # Diffusion shares a single event law; retain each 32-root cluster when resampling.
    group=32 if cell["diff"] else 1
    n=len(cell["ids"])
    assert n%group==size%group==0
    clusters=np.arange(n).reshape(-1,group)
    rng=np.random.default_rng(seed)
    return clusters[rng.integers(len(clusters),size=(count,size//group))].reshape(count,size)


def joint_test_draws(designs,replicates):
    """Bootstrap shared problem IDs together and retain each frozen cell's size."""
    import json
    from collections import defaultdict
    from bank_common import guard
    guard.require_prediction_freeze()
    members=defaultdict(dict)
    for base,design in sorted(designs.items()):
        mp=guard.WS/"manifests"/design["logical_manifest"]
        assert guard.sha256_file(mp)==design["manifest_sha256"]
        ids=json.loads(mp.read_text())["problem_ids"]
        size=design["cluster_size"]
        for i in range(0,len(ids),size):
            key=(base,*ids[i:i+size]) if size>1 else ("problem",ids[i])
            members[key][base]=tuple(range(i,i+size))
    strata=defaultdict(list)
    for key,group in members.items():strata[tuple(sorted(group))].append(key)
    per_cell=defaultdict(list);rng=np.random.default_rng(377381)
    for membership,keys in sorted(strata.items()):
        keys=sorted(keys)
        picks=rng.integers(len(keys),size=(replicates,len(keys)))
        for base in membership:
            raw=np.asarray([members[k][base] for k in keys])
            per_cell[base].append(raw[picks].reshape(replicates,-1))
    out={base:np.concatenate(parts,axis=1) for base,parts in per_cell.items()}
    assert all(v.shape==(replicates,designs[k]["n"]) for k,v in out.items())
    return out


def predictionInterval(point,dev_draws,future_draws):
    # Distribution of an independent future estimate minus the dev estimate.
    return np.quantile(point + future_draws-dev_draws,[.025,.975]).tolist()


def predict_points(cell,n_test,replicates=2000):
    dev=paired_draws(cell,replicates,len(cell["ids"]),85391)
    future=paired_draws(cell,replicates,n_test,18139)
    nfe=cell["arrays"]["ell"].mean()
    # Fixed default is the positive grid depth whose expected cost is nearest one half.
    pos=cell["arrays"]["prefix"].mean(0)/nfe
    mid=cell["depths"][min(range(1,len(pos)),key=lambda j:(abs(pos[j]-.5),j))]
    entries=[]
    approx_mde=NormalDist().inv_cdf(.975)+NormalDist().inv_cdf(.8)
    for mul in [2,4,8]:
        budget=float(nfe*mul)
        branch_options=[u for u in cell["units"] if u.startswith("branch") and not u.endswith("@0")]
        optimal=max(branch_options,key=lambda u:policy_gamma(cell,u,budget))
        # A simultaneous predictive envelope remains applicable after inspecting
        # every candidate depth and multiplicity to choose the dev winner.
        for family,unit in [("resume_after_checked_failure",f"resume@{mid}"),
                            ("branch2_fixed_t",f"branch2@{mid}"),("branchM_dev_optimal",optimal)]:
            pred=float(policy_gamma(cell,unit,budget))
            dist=policy_gamma(cell,unit,budget,dev)
            fut=policy_gamma(cell,unit,budget,future)
            if family=="branchM_dev_optimal": options=branch_options
            else: options=[u for u in cell["units"] if u.split("@")[0]==unit.split("@")[0] and not u.endswith("@0")]
            errors=np.array([policy_gamma(cell,u,budget,future)-policy_gamma(cell,u,budget,dev) for u in options])
            scales=errors.std(axis=1,ddof=1)
            scaled=np.divide(np.abs(errors),scales[:,None],out=np.zeros_like(errors),where=scales[:,None]>0)
            critical=float(np.quantile(scaled.max(axis=0),.95))
            half=critical*scales[options.index(unit)]
            pi=[float(pred-half),float(pred+half)]
            entries.append(dict(cell=cell["cell"],family=family,point_family=True,unit=unit,budget=budget,
               budget_multiplier=mul,gamma_pred=pred,dev_ci95=np.quantile(dist,[.025,.975]).tolist(),
               prediction_interval=pi,selection_adjusted=True,
               min_detectable_gamma_difference=float(approx_mde*np.std(fut,ddof=1)),
               n_test=n_test,replicates=replicates,oracle_checked=family.startswith("resume") and cell["cell"] in ("L1","L2","L5")))
    return entries
