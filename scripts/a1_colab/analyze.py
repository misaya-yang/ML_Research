"""Compare two scored MATH-500 pools on exactly the ID range selected before generation."""
import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path

import numpy as np


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=ROOT/"results/local_runs/parallel-nonagent-a1-7b-prefix-20261202/analyze.py"


def load_counts(path,ids,n):
    rows={pid:{} for pid in ids}
    with path.open() as f:
        for line in f:
            r=json.loads(line); pid=r["pid"]
            if pid not in rows:continue
            idx=r["sample_idx"]
            if idx < 0 or idx >= n or idx in rows[pid] or r["correct"] not in (0,1):
                raise ValueError(f"Duplicate, excess or invalid scored key: {pid}, {idx}")
            rows[pid][idx]=r
    missing={pid:n-len(v) for pid,v in rows.items() if len(v)!=n}
    if missing:raise ValueError(f"Requested fixed panel is incomplete: {missing}")
    return rows


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reference",type=Path,required=True)
    ap.add_argument("--new",type=Path,required=True)
    ap.add_argument("--stage",choices=("pilot","development","reserve"),required=True)
    ap.add_argument("--shard",type=int,default=0);ap.add_argument("--count",type=int,required=True)
    ap.add_argument("--output",type=Path,required=True)
    args=ap.parse_args()
    panel=json.loads((HERE/"panel.json").read_text()); ids=panel[args.stage]; n=panel["samples"]
    if not 0 <= args.shard < args.shard+args.count <= (len(ids)+3)//4:ap.error("Invalid shard range")
    ids=ids[4*args.shard:4*(args.shard+args.count)]
    pools=[load_counts(f,ids,n) for f in (args.reference,args.new)]
    spec=importlib.util.spec_from_file_location("a1_existing_votes",BASE)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    laws=[]; rows=[]
    for pid in ids:
        source=[list(pool[pid].values()) for pool in pools]; marks={}; counts=[]
        for records in source:
            count=Counter()
            for r in records:
                key=r["extracted_answer"]
                if key is None or key=="":continue
                if key in marks and r["correct"]!=marks[key]:raise ValueError(f"Inconsistent grader: {pid}, {key}")
                count[key]+=1; marks[key]=r["correct"]
            counts.append(count)
        labels=sorted(marks); gold=np.array([bool(marks[k]) for k in labels],dtype=bool)
        p,q=[np.array([c[k]/n for k in labels],dtype=float) for c in counts]
        def value(w):return float(w[gold].sum()/w.sum()) if w.sum()>0 else 0.
        def vote(w):
            if not w.any():return 0.
            winners=w==w.max();return float(np.mean(gold[winners]))
        def normal(w):return w/w.sum() if w.sum()>0 else w
        z=float(p@q); pp,qq=normal(p),normal(q)
        row={"pid":pid,"p_valid":p.sum(),"q_valid":q.sum(),"p_single":float(p[gold].sum()),"q_single":float(q[gold].sum()),
             "pq":value(p*q),"arithmetic_squared":value((pp+qq)**2),"geometric":value(np.sqrt(p*q)),
             "Z_raw":z,"covered":int(z>0),"shared_correct":int(np.any((p*q)[gold]>0)),
             "p_vote64":vote(p),"q_vote64":vote(q),"pair4_return":1.-(1.-z)**2,
             "p_len_cap":sum(r["finish_reason"]=="length" for r in source[0]),
             "q_len_cap":sum(r["finish_reason"]=="length" for r in source[1])}
        row["pair4_correct"]=row["pq"]*row["pair4_return"]
        for name,seq in (("p4",[p]*4),("q4",[q]*4),("mixed4",[p,p,q,q])):
            row[name+"_vote"]=module.sc4([normal(v) for v in seq],[v.sum() for v in seq],gold)
        for k in (2,4,6,8):
            row["p_power"+str(k)]=value(p**k);row["q_power"+str(k)]=value(q**k)
        for name,records in zip("pq",source):
            row[name+"_mean_output_tokens"]=float(np.mean([r["n_tokens"] for r in records]))
        rows.append(row)
        laws.append({"pid":pid,"valid":sum(counts[1].values()),"counts":sorted(counts[1].values(),reverse=True)})
    fields=[k for k in rows[0] if k!="pid"]
    avg={k:float(np.mean([r[k] for r in rows])) for k in fields}
    families=[x for x in fields if "_power" in x]
    idx=np.random.default_rng(20261202).integers(len(rows),size=(5000,len(rows)))
    primary=np.array([r["pq"] for r in rows]); alternatives=np.array([[r[k] for k in families] for r in rows])
    # Compare to the strongest fixed source/exponent in the panel, including selection in every resample.
    delta=primary[idx].mean(axis=1)-alternatives[idx].mean(axis=1).max(axis=1)
    same=np.array([[r["p_power2"],r["q_power2"]] for r in rows])
    same_delta=primary[idx].mean(axis=1)-same[idx].mean(axis=1).max(axis=1)
    complete=len(ids)==len(panel[args.stage])
    summary={"stage":args.stage,"complete_stage":complete,"shard":args.shard,"count":args.count,
             "documents":len(rows),"samples_per_source_per_id":n,"all_task_means":avg,
             "strongest_fixed_single":max(families,key=avg.get),"pq_minus_best_fixed_single":avg["pq"]-max(avg[k] for k in families),
             "paired_article_reweight95":np.quantile(delta,[.025,.975]).tolist(),
             "pq_minus_best_degree_two":avg["pq"]-max(avg["p_power2"],avg["q_power2"]),
             "paired_same_degree95":np.quantile(same_delta,[.025,.975]).tolist(),
             "coverage":sum(r["covered"] for r in rows),"power_scope":"empirical pools; exact string identity, mathematical grading",
             "inputs":[str(args.reference.resolve()),str(args.new.resolve())]}
    args.output.mkdir(parents=True,exist_ok=False)
    for filename,obj in (("summary.json",summary),("by_problem.json",rows),("law_counts.json",laws)):
        (args.output/filename).write_text(json.dumps(obj,indent=2,default=float)+"\n")
    print(json.dumps({k:summary[k] for k in ("documents","complete_stage","coverage","pq_minus_best_fixed_single")}))


if __name__=="__main__":main()
