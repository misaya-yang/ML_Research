"""Compute simultaneous Monte Carlo bounds on the best fixed-K list under named input laws."""
import math

import numpy as np
from scipy.stats import beta
from decision import Directions, simulate
from study import CAP, OLD, WS, protocol, read, relative, require_stage, sha, write


def cp_intervals(counts,n,tail):
    counts=np.asarray(counts)
    low=np.zeros(counts.shape);high=np.ones(counts.shape)
    pos=counts>0;ne=counts<n
    low[pos]=beta.ppf(tail,counts[pos],n-counts[pos]+1)
    high[ne]=beta.ppf(1-tail,counts[ne]+1,n-counts[ne])
    return low,high


def run():
    require_stage("capacity");cfg=protocol()["capacity"]
    src=OLD/"discovery"
    gg=read(OLD/"design/G0.json")
    mats={};files={}
    for mode in ("A","B"):
        fp=src/(mode+".npz")
        if sha(fp)!=gg["role_archives"][relative(fp)]:raise ValueError("Changed developer bank")
        with np.load(fp,allow_pickle=False) as pack:mats[mode]=[pack[k] for k in sorted(pack.files)]
        files[relative(fp)]=sha(fp)
    fpath=src/"predictions_frozen.json"
    if sha(fpath)!="4038c90c5bcee1b7efbd3ea8ca7e056c88becb3eeeba48ffb7de5bc0a728698b":raise ValueError("Changed frozen witnesses")
    f=read(fpath);files[relative(fpath)]=sha(fpath)
    geom=Directions(f);d=len(f["rows"]);K=f["alert_budget"]
    banks={"validation_only":mats["B"],"pooled_discovery":[np.vstack([a,b]) for a,b in zip(mats["A"],mats["B"],strict=True)]}
    conditions=len(banks)*len(cfg["target_scales"])
    tail=cfg["alpha_family"]/(2*d*conditions)
    result={}
    for j,(world,bank) in enumerate(banks.items()):
        result[world]={}
        for k,scale in enumerate(cfg["target_scales"]):
            sizes=[math.ceil(scale*x) for x in f["planned_holdout_sizes"]]
            seeds=lambda phase:np.random.SeedSequence([cfg["seed"],j,k,phase])
            ntrain=cfg["ranking_draws"];n=cfg["confirmation_draws"]
            early,_,_=simulate(geom,bank,sizes,ntrain,cfg["batch"],seeds(0))
            chosen=geom.choose(early)
            all_lists=dict(f["selected"],empirical_probability=chosen)
            counts,p,true,possible=simulate(geom,bank,sizes,n,cfg["batch"],seeds(1),alerts=all_lists,protect_bounds=True)
            lower,_=cp_intervals(counts,n,tail)
            _,upper=cp_intervals(possible,n,tail)
            lim=[float(lower[geom.choose(lower)].mean()),float(upper[geom.choose(upper)].mean())]
            table={}
            for name,v in true.items():
                ar=np.asarray(v)
                den=np.asarray(p)
                table[name]=dict(expected_hits=float(ar.mean()),expected_precision=float(ar.mean()/K),
                    expected_recall_when_defined=float(np.mean(ar[den>0]/den[den>0])) if np.any(den>0) else None,
                    realized_precision_interval=np.quantile(ar/K,[.025,.975]).tolist())
            result[world][str(scale)]=dict(future_questions=sum(sizes),sizes=sizes,K=K,
                    oracle_expected_precision_mc_band=lim,oracle_expected_hits_mc_band=[v*K for v in lim],
                    lifted_over_old_list_expected_hits=table["empirical_probability"]["expected_hits"]-table["heldout_increment"]["expected_hits"],
                    expected_positive_pairs=float(np.mean(p)),estimates=table,
                    maximizing_discovery_rows=chosen,checked_events=counts.tolist(),ranking_events=early.tolist(),possible_events=possible.tolist())
    write(CAP/"capacity.json",dict(worlds=result,source_files=files,individual_tail_alpha=tail,
            family_coverage=1-cfg["alpha_family"],protocol_sha256=sha(WS/"PREREG_GATES.json"),
            training_only=True,scope="Monte Carlo uncertainty conditional on the stipulated empirical laws; not a limit on the unseen actual world."),immutable=True)


if __name__=="__main__":run()
