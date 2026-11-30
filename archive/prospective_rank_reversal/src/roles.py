"""Expose only the permitted logical rows of the independently published score archive."""
import os

import numpy as np
import pyarrow.dataset as ds

from historical import judgment_path
from study import DESIGN, DISC, LEDGER, REPO, STATE, WS, bind, job_receipt, read, relative, sha


def validate_lock(name):
    lk=bind(DESIGN/(name+"_lock.json"))
    for file,expected in lk["files"].items():
        if sha(REPO/file)!=expected:raise ValueError("Changed frozen input: "+file)
    return lk


def get_cohort():
    validate_lock("cohort")
    return read(DESIGN/"cohort.json")


def checked_prediction():
    validate_lock("predictions")
    job_receipt("predict")
    return read(DISC/"predictions_frozen.json")


def pull(c,role):
    phase=os.environ.get("WITNESS_STAGE")
    if (phase,role) not in (("g0","A"),("g0","B"),("evaluate","H")):
        raise PermissionError("This stage has no access to this role")
    validate_lock("code")
    if role=="H":checked_prediction()
    permitted={i for ids in c["roles"][role].values() for i in ids}
    source=read(DESIGN/"external_sources.json")
    data=ds.dataset(judgment_path(source),format="parquet")
    query=ds.field("question_id").isin(sorted(permitted)) & ds.field("model").isin(c["models"]) & (ds.field("turn")==1)
    cols=["question_id","task","category","model","tstamp","score"]
    local=data.to_table(columns=cols,filter=query,use_threads=False).to_pylist()
    model_axis={n:j for j,n in enumerate(c["models"])}
    available={i:{} for i in permitted}
    for r in local:
        i=str(r["question_id"]);j=model_axis[r["model"]]
        if i not in permitted:raise ValueError("The reader returned a forbidden question")
        ident=c["identities"][i]
        if r["task"]!=ident["task"] or r["category"]!=ident["category"]:raise ValueError("Question context changed")
        if c["cells"][i]["ticks"][j]!=r["tstamp"]:continue
        if j in available[i]:raise ValueError("Ambiguous time after metadata freeze")
        available[i][j]=r["score"]
    matrices=[];counts={};dropped={}
    for t in c["tasks"]:
        ids=c["roles"][role][t];valid=[];bad=[]
        for i in ids:
            row=available[i]
            if set(row)!=set(range(len(c["models"]))):raise ValueError("Missing expected source row")
            values=[row[j] for j in range(len(row))]
            if any(v is None or not np.isfinite(v) or not 0<=v<=1 for v in values):bad.append(i)
            else:valid.append(values)
        dropped[t]=bad;counts[t]=len(valid)
        matrices.append(np.asarray(valid,dtype=float).reshape((-1,len(c["models"]))))
    checks=dict(minimum_per_task=all(n>=(18 if role=="H" else 8) for n in counts.values()),
                missing_fraction=all(len(dropped[t])/len(c["roles"][role][t])<=.05 for t in c["tasks"]))
    if role=="H":checks["minimum_total"]=sum(counts.values())>=330
    receipt=dict(role=role,per_task=counts,dropped=dropped,read_questions=len(permitted),valid_questions=sum(counts.values()),
                 valid_score_cells=sum(counts.values())*len(c["models"]),archive_sha256=source["judgment_parquet"]["sha256"],
                 logical_filter="only explicitly authorized question IDs, roster, turn=1",checks=checks)
    return matrices,receipt


def load_discovery(role):
    if role not in ("A","B") or os.environ.get("WITNESS_STAGE")!="predict":raise PermissionError("Discovery stage only")
    gate=read(STATE)["gates"]["G0"]
    if not gate or gate["verdict"]!="PASS" or gate["sha256"] not in LEDGER.read_text():raise ValueError("G0 gate")
    g0=read(DESIGN/"G0.json")
    path=DISC/(role+".npz")
    if sha(path)!=g0["role_archives"][relative(path)]:raise ValueError("Changed discovery rows")
    with np.load(path,allow_pickle=False) as z:return [z[f"t{k:03d}"] for k in range(len(z.files))]
