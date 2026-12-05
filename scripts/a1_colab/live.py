"""Bounded, serial live-oracle timing on the same model, native prompt and k=8 target."""
import argparse
from collections import Counter
import hashlib
import json
import random
import time
import uuid
from pathlib import Path

from pool import HERE, hardware, make_generator
from power_prefix import sample_power_attempt


class Cap(Exception):
    pass


def early(draw,k,rng):
    while True:
        label=draw()
        if all(draw()==label for _ in range(k-1)):return label


def collision(draw,k,rng):
    # H maps an untouched label to default and keeps the finite exceptional images.
    # Append the older block by composing H after that block, then test constancy.
    exceptions=None; default=None
    while True:
        seen=Counter()
        while True:
            w=draw();seen[w]+=1
            if seen[w]==k:break
        if exceptions is None:
            default=w;exceptions={x:x for x in seen if x!=w}
        else:
            previous=default;default=exceptions.get(w,previous)
            exceptions={x:exceptions.get(x,previous) for x in seen if x!=w and exceptions.get(x,previous)!=default}
        if not exceptions:return default


def progressive(draw,k,rng):
    size=k
    while True:
        ok,label,_=sample_power_attempt(draw,k,size,rng)
        if ok:return label
        size*=2


METHODS={"early":early,"collision":collision,"progressive":progressive}


def run_one(name,raw,extract,k,cap,seed):
    started=time.monotonic(); observations=[]
    def draw():
        while len(observations)<cap:
            row=raw(len(observations))
            answer=extract(row["raw_output"])
            observations.append(dict(index=len(observations),seed=row["seed"],n_tokens=row["n_tokens"],
                                     prompt_len=row["prompt_len"],finish=row["finish_reason"],answer=answer,
                                     output_sha256=hashlib.sha256(row["raw_output"].encode()).hexdigest()))
            if answer is not None and answer!="":return answer
        raise Cap
    try:
        label=METHODS[name](draw,k,random.Random(seed));censored=False
    except Cap:
        label=None;censored=True
    return dict(method=name,k=k,cap=cap,sampler_seed=seed,label=label,censored=censored,calls=len(observations),
                generated_tokens=sum(x["n_tokens"] for x in observations),seconds=time.monotonic()-started,
                requests=observations)


def main():
    from boxed import last_boxed
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage",choices=["live-smoke","live-pilot"]);ap.add_argument("store",type=Path)
    ap.add_argument("output",type=Path)
    a=ap.parse_args()
    config=json.loads((HERE/"panel.json").read_text()); q=json.loads((HERE/"questions.json").read_text())
    short=a.stage=="live-smoke"; pids=config["pilot"][:1 if short else 3]
    repeats,cap=(1,12) if short else (3,32)
    # Separate attempts are intentionally immutable. A partial timing trial is not blended across VMs.
    trial=a.store/a.stage/uuid.uuid4().hex
    trial.mkdir(parents=True,exist_ok=False)
    begin=time.monotonic(); generate=make_generator(config); initialization=time.monotonic()-begin
    records=[]; manifest={"stage":a.stage,"model":config["model"],"revision":config["model_revision"],
        "native_suffix":config["answer_suffix"],"ids":pids,"replicates":repeats,
        "method_raw_call_cap":cap,"maximum_method_calls":3*len(pids)*repeats*cap,"separate_warmups":len(pids),
        "initialization_seconds":initialization,"hardware":hardware(),"warmups":[]}
    (trial/"run.json").write_text(json.dumps(manifest,indent=2)+"\n")
    for pi,pid in enumerate(pids):
        warm=time.monotonic(); row=generate(f"timing-warm/{pid}",q[pid],[0],1,"timing")[0]
        manifest["warmups"].append(dict(pid=pid,seconds=time.monotonic()-warm,tokens=row["n_tokens"],seed=row["seed"]))
        for rep in range(repeats):
            names=list(METHODS); shift=(pi+rep)%3; names=names[shift:]+names[:shift]
            for position,name in enumerate(names):
                def raw(i):
                    return generate(f"timing/{pid}/{rep}",q[pid],[i],config["max_tokens"],"timing")[0]
                rec=run_one(name,raw,last_boxed,8,cap,20261202+100*pi+rep)
                rec.update(pid=pid,replicate=rep,position=position,order=names)
                records.append(rec)
                (trial/f"{pi}-{rep}-{position}.json").write_text(json.dumps(rec)+"\n")
    manifest["records"]=records
    manifest["completed"]=sum(not r["censored"] for r in records)
    (trial/"complete.json").write_text(json.dumps(manifest,indent=2)+"\n")
    with a.output.open("x") as f:f.write(json.dumps(manifest,indent=2)+"\n")


if __name__=="__main__":main()
