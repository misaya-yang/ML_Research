"""Lock named forecasts, grade them on the next release, and verify the cost of exact decisions."""
import argparse
import csv
from fractions import Fraction
import hashlib
import math
import numpy as np
from certificate import certify
from decision import make_forecast, original
from study import DESIGN, OLD_SRC, WAVE, WS, finished, locked, module, protocol, read, relative, require_stage, sha, write


def panels(which):
    path=WAVE/(which+".npz")
    if which in ("A","B"):
        receipt=read(WAVE/"discovery_quality.json")[which]
    elif which=="target":
        receipt=read(WAVE/"quality.json")
    else:raise ValueError(which)
    if sha(path)!=receipt["npz_sha256"]:raise ValueError("Bank bytes differ: "+which)
    with np.load(path,allow_pickle=False) as f:return [f[k] for k in sorted(f.files)]


def csv_forecasts(f):
    primary=f["selected"][f["primary"]]; names=f["models"]
    with (WAVE/"shortlist.csv").open("x",newline="") as out:
        wr=csv.writer(out);wr.writerow(["rank","index","overtaker","opponent","model_probability",*f["tasks"]])
        for k,i in enumerate(primary,1):
            r=f["rows"][i];a,b=names[r["left"]],names[r["right"]]
            if r["direction"]<0:a,b=b,a
            wr.writerow([k,i,a,b,r["scores"][f["primary"]],*r["weights"]])


def fit(cfg):
    require_stage("wavefit");finished("wavedesign");locked(DESIGN/"code_lock.json")
    d=read(WAVE/"design.json");a,b=panels("A"),panels("B")
    sizes=[len(d["ids"]["target"][t]) for t in d["tasks"]]
    f=make_forecast(a,b,sizes,d["models"],d["tasks"],cfg["K"],cfg["seed"],cfg["primary_draws"],cfg["batch"])
    f.update(protocol_sha256=sha(WS/"PREREG_GATES.json"),design_sha256=sha(WAVE/"design.json"),stage="Historical A/B only")
    write(WAVE/"forecast.json",f,immutable=True);csv_forecasts(f)
    order={}
    for t in d["tasks"]:
        key=lambda q:(hashlib.sha256(("rank-cert-v1|"+t+"|"+q).encode()).hexdigest(),q)
        order[t]=sorted(d["ids"]["target"][t],key=key)
    write(WAVE/"order.json",dict(tasks=d["tasks"],within_task=order,
         policy="Round robin in sorted task order; ignore only common invalid question rows under the registration."),immutable=True)


def exact_verified(f,H,quality,truth):
    tasks=f["tasks"];n=[len(y) for y in H];N=sum(n)
    ids=quality["kept_ids"];order=read(WAVE/"order.json")["within_task"]
    indexed=[[ids[t].index(q) for q in order[t] if q in set(ids[t])] for t in tasks]
    visits=[(t,g[j]) for j in range(max(n)) for t,g in enumerate(indexed) if j<len(g)]
    arr=f["rows"];chosen=f["selected"][f["primary"]]
    counts=[0]*len(tasks)
    sums={i:[Fraction() for _ in tasks] for i in chosen}
    weights={i:[Fraction(w) for w in arr[i]["weights"]] for i in chosen}
    first={};snap={};history=[]
    for prefix in range(N+1):
        if prefix:
            t,j=visits[prefix-1];counts[t]+=1
            for i in chosen:
                if i in first:continue
                r=arr[i];row=H[t][j]
                sums[i][t]+=r["direction"]*(Fraction.from_float(float(row[r["left"]]))-Fraction.from_float(float(row[r["right"]])))
        for i in chosen:
            if i in first:continue
            proof=certify(n,counts,sums[i],weights[i])
            st=proof["status"]
            if st!="undetermined":
                if (st=="certified")!=truth[i]["truth"]:raise ValueError("Certificate contradicts full target")
                first[i]=dict(row=i,status=st,first_questions=prefix,task_rows=list(counts),sum_at_decision=list(map(str,sums[i])),
                              uniform_bounds=list(map(str,proof["uniform_bounds"])),weighted_bounds=list(map(str,proof["weighted_bounds"])))
        num=sum(x["status"]=="certified" for x in first.values())
        history.append(dict(prefix=prefix,certified=num,excluded=len(first)-num,unresolved=len(chosen)-len(first)))
        for level in (0,25,50,75,90,100):
            if prefix==math.ceil(N*level/100):snap[str(level)]=history[-1]
    if set(first)!=set(chosen):raise ValueError("Finite census must decide every pair")
    vals=[first[i]["first_questions"] for i in chosen]
    correct=sum((first[i]["status"]=="certified")==truth[i]["truth"] for i in chosen)
    return dict(calls=[first[i] for i in chosen],snapshots=snap,curve=history,full_questions=N,first_resolution=min(vals),
                median_pair_questions=float(np.median(vals)),mean_pair_questions=float(np.mean(vals)),shared_questions_for_all=max(vals),
                single_shared_saving=N-max(vals),correct_certificates=correct,incorrect_certificates=len(first)-correct,
                actual_flips_certified=sum(x["status"]=="certified" for x in first.values()),cost_unit="complete joint model-score rows",
                note="Post-forecast adjudication using newly verified target rows. No adjudication is credited as a prediction.")


def boot(f,H,cfg):
    from decision import Directions
    g=Directions(f);rng=np.random.default_rng(cfg["bootstrap_seed"])
    ix=np.array(f["selected"][f["primary"]])
    cs={name:np.array(v) for name,v in f["selected"].items() if name!=f["primary"]}
    pp=[];rr=[];diff=[]
    for _ in range(cfg["bootstrap_n"]):
        means=[y[rng.integers(len(y),size=len(y))].mean(0)[None,:] for y in H]
        y=g.flags(means)[0];tp=int(y[ix].sum());h=int(y.sum());m=max(int(y[z].sum()) for z in cs.values())
        pp.append(tp/len(ix));diff.append((tp-m)/len(ix))
        if h:rr.append(tp/h)
    q=lambda a:np.quantile(a,[.025,.975]).tolist() if a else [None,None]
    return dict(precision=q(pp),recall=q(rr),advantage=q(diff),reps=len(pp),recall_defined=len(rr))


def evaluate(cfg):
    require_stage("waveeval");finished("wavejudge");locked(WAVE/"FORECAST_LOCK.json")
    f=read(WAVE/"forecast.json");quality=read(WAVE/"quality.json");H=panels("target")
    rows=original.truths(H,f);y=[r["truth"] for r in rows]
    truth=WAVE/"truth.json";write(truth,dict(rows=rows),immutable=True)
    observed={m:original.confusion(y,ix) for m,ix in f["selected"].items()}
    main=observed[f["primary"]];best=max(v["tp"] for k,v in observed.items() if k!=f["primary"])
    support={j for i in f["selected"][f["primary"]] if y[i] for j in (f["rows"][i]["left"],f["rows"][i]["right"])}
    bounds=boot(f,H,cfg)
    useful=dict(positive_support=sum(y)>=cfg["min_true_pairs"],hits=main["tp"]>=cfg["min_true_hits"],
                model_support=len(support)>=cfg["min_models_in_hits"],precision=main["precision"]>=cfg["precision_min"],
                recall=main["recall"] is not None and main["recall"]>=cfg["recall_min"],
                bootstrap_precision=bounds["precision"][0]>=cfg["lower_precision_min"])
    added=dict(extra_hits=main["tp"]-best>=cfg["extra_hits_min"],
               bootstrap_advantage=bounds["advantage"][0]>=cfg["lower_advantage_min"])
    cert=exact_verified(f,H,quality,rows);write(WAVE/"adjudication.json",cert,immutable=True)
    lookup={i:k for k,i in enumerate(f["selected"][f["primary"]],1)}
    with (WAVE/"outcomes.csv").open("x",newline="") as out:
        w=csv.writer(out);w.writerow(["row","primary_rank","overtaker","opponent","model_probability","actual_flip","equal_gap_for_overtaker","weighted_gap_for_overtaker"])
        for i,(r,t) in enumerate(zip(f["rows"],rows,strict=True)):
            a,b=f["models"][r["left"]],f["models"][r["right"]];s=r["direction"]
            if s<0:a,b=b,a
            w.writerow([i,lookup.get(i,""),a,b,r["scores"][f["primary"]],t["truth"],s*t["uniform_gap"],s*t["weighted_gap"]])
    out=dict(verdict="PASS" if all(useful.values()) and all(added.values()) else "NOT_ESTABLISHED",
             task_count=len(f["tasks"]),models=len(f["models"]),pairs=f["pairs"],directed=len(rows),K=f["alert_budget"],
             historical_items=sum(f["discovery_sizes"])+sum(f["validation_sizes"]),target_items=sum(len(h) for h in H),
             target_task_sizes=[len(h) for h in H],true_pairs=sum(y),metrics=observed,checks=dict(usefulness=useful,incremental=added),
             usefulness_pass=all(useful.values()),incremental_pass=all(added.values()),strongest_controls=[k for k,v in observed.items() if k!=f["primary"] and v["tp"]==best],
             best_control_hits=best,extra_hits=main["tp"]-best,true_call_distinct_models=len(support),bootstrap=bounds,
             forecast_sha256=sha(WAVE/"forecast.json"),truth_sha256=sha(truth),adjudication_sha256=sha(WAVE/"adjudication.json"),
             reliability=f["estimation"]["reliability"],nominal_expected_hits=float(sum(f["rows"][i]["scores"][f["primary"]] for i in f["selected"][f["primary"]])))
    write(WAVE/"results.json",out,immutable=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("phase",choices=("fit","evaluate"));a=parser.parse_args()
    (fit if a.phase=="fit" else evaluate)(protocol()["wave"])
