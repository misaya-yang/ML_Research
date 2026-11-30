"""Produce complete-answer gold diagnostics and export raw label/query traces."""

import csv
import gzip
import hashlib
import json
from pathlib import Path
import tarfile

import numpy as np


ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"results/pro_screen/a1_answers"
LOCAL=ROOT/"results/local_runs/pro-a1-answers"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def main():
    summary=json.loads((OUT/"summary.json").read_text())
    with (OUT/"documents.csv").open() as f:
        docs=list(csv.DictReader(f))
    with np.load(LOCAL/"distributions.npz") as laws:
        p,q,y=[laws[x] for x in ("p","q","observed")]
    target=p*q
    z=target.sum(axis=1)
    target=target/z[:,None]
    assert p.shape==q.shape==target.shape==(len(docs),100)
    model_results={}
    x=np.arange(len(docs))
    for name,law in (("p",p),("q",q),("target",target)):
        gold=law[x,y]
        model_results[name]={"correct_argmax":int((law.argmax(axis=1)==y).sum()),
            "denominator":len(y),"accuracy":float((law.argmax(axis=1)==y).mean()),
            "mean_gold_probability":float(gold.mean()),"mean_nll":float(-np.log(gold).mean())}
    methods=summary["run"]["methods"]
    records=[]
    totals={name:0 for name in methods}
    counts={name:np.zeros(100,dtype=np.int64) for name in methods}
    sampler_cost={}
    for i,d in enumerate(docs):
        trace_path=LOCAL/"draws"/f"doc-{i:03d}.npz"
        with np.load(trace_path) as f:
            trace=f["draws"]
        assert trace.shape==(len(methods),summary["run"]["reps"],len(summary["run"]["fields"]))
        for m,name in enumerate(methods):
            vals=trace[m,:,0]
            totals[name]+=int(np.sum(vals==y[i]))
            counts[name]+=np.bincount(vals,minlength=100)
            sampler_cost.setdefault(name,[]).append(float(trace[m,:,1:3].sum(axis=1).mean()))
        records.append({"doc":i,"unique_id":d["title"],"gold":f"{y[i]:02d}",
            "normalized_product":target[i].tolist(),"overlap":float(z[i])})
    with (OUT/"normalized_product_laws.jsonl.gz").open("wb") as raw:
        with gzip.GzipFile(fileobj=raw,mode="wb",mtime=0) as f:
            for r in records:
                f.write((json.dumps(r,separators=(",",":"))+"\n").encode())
    total_outputs=len(docs)*summary["run"]["reps"]
    gold_diagnostics = {}
    for name,hits in totals.items():
        probs=target[x,y]
        sample_mass=hits/total_outputs
        std=float(np.sqrt(np.sum(probs*(1-probs)*summary["run"]["reps"]))/total_outputs)
        gold_diagnostics[name]={"empirical_gold_frequency":sample_mass,
            "exhaustive_gold_frequency":float(probs.mean()),"conditional_exact_mc_se":std,
            "z":(sample_mass-probs.mean())/std,"sampled_gold_count":hits}
    influences={}
    best=np.array(sampler_cost["adaptive_block"])
    for name in methods:
        if name=="adaptive_block":
            continue
        baseline=np.array(sampler_cost[name])
        # Paired leave-one-question-out sensitivity for the mean query ratio.
        ratio=(best.sum()-best)/(baseline.sum()-baseline)
        influences[name]={"leave_one_question_out_ratio_range":[float(ratio.min()),float(ratio.max())]}
    trace_archive=OUT/"sampler_traces.tar.gz"
    with trace_archive.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw,mode="wb",mtime=0) as gz:
            with tarfile.open(fileobj=gz,mode="w") as tar:
                for path in sorted((LOCAL/"draws").iterdir()):
                    if path.suffix not in {".npz",".json"}: continue
                    inf=tar.gettarinfo(str(path),arcname=path.name)
                    inf.uid=inf.gid=0
                    inf.uname=inf.gname=""
                    inf.mtime=0
                    with path.open("rb") as f: tar.addfile(inf,f)
    result={"answer_count":100,"questions":len(docs),"source_gold_and_product_gold":model_results,
            "sampler_gold_diagnostics":gold_diagnostics,"overlap_range":[float(z.min()),float(z.max())],
            "sampler_performance_leave_one_out":influences,
            "trace_archive":{"path":trace_archive.name,"sha256":sha(trace_archive),
                             "outputs_per_method":total_outputs,"fields":summary["run"]["fields"]},
            "summarizer_sha256":sha(ROOT/"experiments/pro_screen/a1_real/summarize.py"),
            "law_targets_sha256":sha(OUT/"normalized_product_laws.jsonl.gz")}
    (OUT/"complete_answer_summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(result),flush=True)


if __name__=="__main__":
    main()
