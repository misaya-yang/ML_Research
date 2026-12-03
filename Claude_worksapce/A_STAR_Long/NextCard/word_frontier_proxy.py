#!/usr/bin/env python3
"""Preliminary comparison of two approximations on archived first-token proxy laws."""
import argparse,json,random,statistics as st,hashlib
from collections import Counter,defaultdict
from pathlib import Path

def run(folder):
    rows=[]
    for f in sorted(folder.glob("*.json")):
        obj=json.loads(f.read_text())
        counts=Counter()
        for x,n in obj["counts"].items():counts[x.split(",")[0]]+=n
        ids=list(counts);freq=list(counts.values())
        target={x:n**2.75 for x,n in counts.items()}
        z=sum(target.values());target={x:w/z for x,w in target.items()}
        rng=random.Random(721990+int(obj["context"]))
        budgets=(384,448,512,576,640)
        mix={n:[defaultdict(float),defaultdict(float)] for n in budgets}
        reps=512
        for _ in range(reps):
            tape=rng.choices(ids,weights=freq,k=budgets[-1]);prev=0;c=Counter()
            for n in budgets:
                c.update(tape[prev:n]);prev=n
                a={x:v**2.75 for x,v in c.items()}
                b={x:v*(v-1)*(v-.5)**.75 for x,v in c.items() if v>=2}
                for dd,src in zip(mix[n],(a,b or c)):
                    den=sum(src.values())*reps
                    for x,v in src.items():dd[x]+=v/den
        for n,(a,b) in mix.items():
            tv=lambda w:.5*sum(abs(w.get(x,0)-target.get(x,0)) for x in w.keys()|target.keys())
            rows.append(dict(i=obj["context"],n=n,emp=tv(a),factorial=tv(b),
                             population_sha=hashlib.sha256(f.read_bytes()).hexdigest()))
    result={}
    for n in (384,448,512,576,640):
        z=[x for x in rows if x["n"]==n]
        if not z:raise ValueError("no source histograms")
        result[n]=dict(contexts=len(z),emp_median=st.median(x["emp"] for x in z),
             factorial_median=st.median(x["factorial"] for x in z),
             factorial_lower=sum(x["factorial"]<x["emp"] for x in z))
    return {"scope":"24 archived first-token empirical proxy laws, 512 tape draws per budget with replacement from each table; expectation over selector RNG integrated; not live words, not timing, not inference about true p.","summary":result,"rows":rows}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);a=p.parse_args()
    print(json.dumps(run(a.folder),indent=2))
