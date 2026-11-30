"""Fit and lock directed forecasts before opening the independent remainder."""
import argparse
import csv
from fractions import Fraction
from math import ceil
import os

import numpy as np

from forecast import METHODS, best_weights, confusion, forecasts, truths
from resample import sensitivity
from roles import checked_prediction, get_cohort, load_discovery, pull, validate_lock
from study import DESIGN, DISC, EVAL, WS, now, protocol, read, relative, sha, stage, write


def controls():
    def panel(ds):
        return [np.tile([max(d,0.),max(-d,0.)],(10,1)) for d in ds]
    def check(ds):
        y=panel(ds)
        p=forecasts(y,y,[24]*len(y),["aa","bb"],[str(i) for i in range(len(y))],0.02,1)
        return p,truths(y,p)
    p,signal=check([.5,.5,-.75,-.5])
    _,negative=check([.125]*4)
    _,tied_uniform=check([.5,-.5,.5,-.5])
    _,tied_weight=check([.25,-.75])
    return dict(known_left_flip=[r["truth"] for r in signal]==[True,False],
        positive_alert=p["selected"]["heldout_increment"]==[0],
        exact_expected_weight=p["rows"][0]["weights"]==["3/8","3/8","1/8","1/8"],
        exact_expected_gaps=signal[0]["uniform_gap"]==-.0625 and signal[0]["weighted_gap"]==.21875,
        no_flip=not any(r["truth"] for r in negative),uniform_tie=all(r["uniform_tied"] and not r["truth"] for r in tied_uniform),
        weighted_tie=tied_weight[0]["weighted_tied"] and not tied_weight[0]["truth"],
        wrong_direction_counts_both=confusion([True,False],[1])["fp"]==confusion([True,False],[1])["fn"]==1)


def g0(c,p):
    validate_lock("code")
    tests=controls(); checks=dict(c["checks"],synthetic=all(tests.values()))
    files={};reads={}
    if all(checks.values()):
        for r in ("A","B"):
            mats,receipt=pull(c,r);reads[r]=receipt
            checks[r+"_quality"]=all(receipt["checks"].values())
            path=DISC/(r+".npz")
            with path.open("xb") as stream:
                np.savez_compressed(stream,**{f"t{i:03d}":a for i,a in enumerate(mats)})
            files[relative(path)]=sha(path)
    verdict="PASS" if all(checks.values()) else "KILL_G0"
    write(DESIGN/"G0.json",dict(verdict=verdict,checks=checks,tests=tests,structure=c["structure"],roles=reads,
                                role_archives=files,cohort_sha256=sha(DESIGN/"cohort.json")),immutable=True)


def write_calls(frozen):
    names=frozen["models"];rs=frozen["rows"];tasknames=frozen["tasks"]
    primary=frozen["selected"]["heldout_increment"];positions={row:rank for rank,row in enumerate(primary,1)}
    methods={k:{row:rank for rank,row in enumerate(order,1)} for k,order in frozen["selected"].items()}
    for filename,indices in (("shortlist.csv",primary),("all_forecasts.csv",range(len(rs)))):
        with (DISC/filename).open("x",newline="") as out:
            writer=csv.writer(out)
            writer.writerow(["row_index","primary_rank","predicted_overtaker","predicted_loser","direction","left_id","right_id",
                             "estimated_uniform_left_minus_right","estimated_weighted_left_minus_right",*METHODS,
                             *["rank_"+m for m in METHODS],*["weight_"+t for t in tasknames]])
            for i in indices:
                r=rs[i];ll,rr=names[r["left"]],names[r["right"]];winner,loser=(ll,rr) if r["direction"]==1 else (rr,ll)
                writer.writerow([i,positions.get(i,""),winner,loser,r["direction"],ll,rr,r["uniform_estimate"],r["weighted_estimate"],
                                 *[r["scores"][k] for k in METHODS],*[methods[k].get(i,"") for k in METHODS],*r["weights"]])


def predict(c,p):
    validate_lock("code");cfg=p["forecast"]
    A,B=load_discovery("A"),load_discovery("B")
    sizes=[len(c["roles"]["H"][t]) for t in c["tasks"]]
    out=forecasts(A,B,sizes,c["models"],c["tasks"],cfg["alerts_fraction_of_unordered_pairs"],cfg["minimum_calls"])
    out.update(utc=now().isoformat(),protocol_sha256=sha(WS/"PREREG_GATES.json"),cohort_sha256=sha(DESIGN/"cohort.json"),
               code_lock_sha256=sha(DESIGN/"code_lock.json"),stage="A fit and B forecast only",
               direction_key={"+1":"left overtakes right","-1":"right overtakes left"})
    write(DISC/"predictions_frozen.json",out,immutable=True)
    write_calls(out)


def evaluated_csv(f,tr):
    primary=set(f["selected"]["heldout_increment"])
    with (EVAL/"pair_outcomes.csv").open("x",newline="") as out:
        writer=csv.writer(out)
        writer.writerow(["row_index","candidate_overtaker","candidate_loser","called","true_on_holdout","primary_result",
                         "equal_weight_left_minus_right","frozen_weight_left_minus_right"])
        for i,(r,t) in enumerate(zip(f["rows"],tr,strict=True)):
            ll,rr=f["models"][r["left"]],f["models"][r["right"]]
            winner,loser=(ll,rr) if r["direction"]==1 else (rr,ll)
            cell=("TP" if t["truth"] else "FP") if i in primary else ("FN" if t["truth"] else "TN")
            writer.writerow([i,winner,loser,i in primary,t["truth"],cell,t["uniform_gap"],t["weighted_gap"]])


def evaluate(c,p):
    validate_lock("code");f=checked_prediction()
    H,access=pull(c,"H");cfg=p["G1"]
    if not all(access["checks"].values()):
        write(EVAL/"results.json",dict(verdict="KILL_G1",reason="holdout score integrity",holdout_access=access),immutable=True);return
    tr=truths(H,f);y=[v["truth"] for v in tr]
    metrics={name:confusion(y,ix) for name,ix in f["selected"].items()}
    main=metrics["heldout_increment"];k=f["alert_budget"]
    support={model for i in f["selected"]["heldout_increment"] if y[i] for model in (f["rows"][i]["left"],f["rows"][i]["right"])}
    sims=sensitivity(H,f,cfg);boot={key:val for key,val in sims.items() if key!="counts"}
    write(EVAL/"bootstrap_counts.json",sims["counts"],immutable=True)
    max_control=max(z["tp"] for name,z in metrics.items() if name!="heldout_increment")
    best=[name for name,z in metrics.items() if name!="heldout_increment" and z["tp"]==max_control]
    extra=main["tp"]-max_control;needed=max(cfg["minimum_extra_hits"],ceil(cfg["minimum_extra_precision"]*k))
    useful=dict(positive_support=sum(y)>=cfg["minimum_true_pairs"],hits=main["tp"]>=cfg["minimum_true_calls"],
                distinct_models=len(support)>=cfg["minimum_models_in_true_calls"],
                precision=main["precision"]>=cfg["minimum_precision"],recall=main["recall"] is not None and main["recall"]>=cfg["minimum_recall"],
                resampled_precision=boot["precision"][0]>=cfg["minimum_precision_bootstrap_lower"])
    advantage=dict(additional_hits=extra>=needed,resampled_advantage=boot["advantage"][0]>=cfg["minimum_advantage_bootstrap_lower"])
    verdict="PASS" if all(useful.values()) and all(advantage.values()) else "KILL_G1"
    truth_file=EVAL/"truth.json"
    write(truth_file,dict(rows=tr,by_direction={str(d):sum(y[i] for i,r in enumerate(f["rows"]) if r["direction"]==d) for d in (1,-1)},
                          uniform_ties=sum(r["uniform_tied"] for r in tr),weighted_ties=sum(r["weighted_tied"] for r in tr)),immutable=True)
    evaluated_csv(f,tr)
    write(EVAL/"results.json",dict(verdict=verdict,checked_utc=now().isoformat(),usefulness_pass=all(useful.values()),
          incremental_pass=all(advantage.values()),checks=dict(usefulness=useful,incremental=advantage),metrics=metrics,
          bootstrap=boot,cohort=c["structure"],holdout_access=access,alert_budget=k,actual_positive_pairs=sum(y),
          true_call_distinct_models=len(support),fraction_of_pairs_called=k/f["pairs"],pair_base_rate=sum(y)/f["pairs"],
          directional_base_rate=sum(y)/len(y),strongest_controls=best,best_control_hits=max_control,extra_hits=extra,extra_hits_required=needed,
          predictions_sha256=sha(DISC/"predictions_frozen.json"),truth_sha256=sha(truth_file),
          bootstrap_sha256=sha(EVAL/"bootstrap_counts.json"),outcomes_sha256=sha(EVAL/"pair_outcomes.csv")),immutable=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("stage",choices=("g0","predict","evaluate"));action=ap.parse_args().stage
    stage(action);{"g0":g0,"predict":predict,"evaluate":evaluate}[action](get_cohort(),protocol())
