#!/usr/bin/env python3
"""Evaluate equal-paid exact and approximate prefixes of the already sealed dev48.

Development only. No prompt probabilities are sent to methods; the retained
references are for source stratification/analytical controls, not selection.
No new oracle draws, no wall timer, no holdout prompts.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from random import Random

from binary_alt_independent_runtime import ColumnThinnedExact
from binary_alt_independent_edge_runtime import EdgeCompletedExact,EDGE_SHA
from binary_residual_runtime import powered_bit
from native_binary_320_approx_control import sampler_marked,ROW_SHA
from summarize_native_binary_dev import summarize

MANIFEST_SHA="664865994ad68d311c9c4e34993d2bdbbedf1070e5f898b18bad0d4d36022cb7"
SEALED_SHA="00852d7ee38cbab6e6ecf5c692b81d09198d3deaf1ae084fb63cd1abea344841"
ROOT_SEED="a1-calm-group-prefix-dev48-v1"
MICRO=64
M=128


def statesha(*items):
    return hashlib.sha256(json.dumps(items,separators=(",",":")).encode()).hexdigest()


class Budget(Exception):
    pass


class Ledger:
    """Provider must supply FIFO original marked 64-row bursts."""
    def __init__(self, supply64, physical_cap):
        if type(physical_cap) is not int or physical_cap<=0 or physical_cap%MICRO:
            raise ValueError("paid cap must align to full physical bursts")
        self.supply=supply64
        self.cap=physical_cap
        self.used=0
        self.paid=0
        self.buf=()
        self.valid=0
    def __call__(self):
        if self.used==self.paid:
            if self.paid+MICRO>self.cap:
                raise Budget
            raw=tuple(self.supply())
            self.paid+=MICRO
            if len(raw)!=MICRO or any(type(b) is not int or b not in (0,1) for b in raw):
                raise ValueError("every paid source row must be an opaque bit; no replacements")
            self.valid+=len(raw)
            self.buf=tuple((i+self.paid-MICRO,b) for i,b in enumerate(raw))
        mark=self.buf[self.used%MICRO]
        self.used+=1
        return mark


def engines():
    def exact_alternative(kernel):
        def run(draw,coins):
            counters={}
            z=kernel.run_marked(draw,lambda item:item[1],coins,counters)
            return z,counters["route"]
        return run

    def direct(draw,coins):
        # Each scalar has a fresh logical segment, but shares the same billable
        # FIFO microbatch buffer. Implement provenance without reading extra rows.
        out=[]
        for _ in range(M):
            keep={0:[],1:[]}
            def bit():
                mark=draw()
                keep[mark[1]].append(mark)
                return mark[1]
            b=powered_bit(bit,coins,1)
            out.append(keep[b][0])
        return tuple(out),"scalar"

    approx=sampler_marked(lambda row:row[1])
    return {"edge_exact":exact_alternative(EdgeCompletedExact()),
            "column_exact":exact_alternative(ColumnThinnedExact()),"mendo_exact":direct,
            "broad_approx320":lambda draw,rng:(approx(draw,rng),"approximate")}


def run_padded(supply64, physical_cap, engine, rng, count=False):
    tape=Ledger(supply64,physical_cap)
    try:
        y,route=engine(tape,rng)
    except Budget:
        return {"delivered":False,"charged":tape.paid,"logical":tape.used,"route":"raw_censored"}
    ids=[i for i,b in y]
    if (len(ids)!=M or len(set(ids))!=M or not all(0<=j<tape.used for j in ids)
            or any(type(b) is not int or b not in (0,1) for i,b in y)):
        raise AssertionError("nonconforming or fabricated output group")
    res={"delivered":True,"charged":tape.paid,"logical":tape.used,"route":route}
    if count:
        res["B_count"]=sum(b for i,b in y)
    return res


def score(trace,ids,methods):
    if len(trace)!=320 or set(trace)-{0,1}:
        raise ValueError("not a retained 320-paid-row tape")
    res={}
    for n in (256,320):
        res[str(n)]={}
        for k,method in methods.items():
            if k.endswith("320") and n<320:
                continue
            rng=Random(int(statesha(ROOT_SEED,*ids,k)[:32],16))
            it=iter(range(0,len(trace),MICRO))
            res[str(n)][k]=run_padded(lambda:trace[(i:=next(it)):i+MICRO],n,method,rng,True)
    return res


def summarize_small(rows):
    out={}
    for cap in (256,320):
        out[str(cap)]={}
        for ar in rows[0]["trials"][0][str(cap)]:
            r=[e[str(cap)][ar] for x in rows for e in x["trials"]]
            out[str(cap)][ar]={"trials":len(r),"complete":sum(x["delivered"] for x in r),
                "censored_billed_mean":sum(x["charged"] for x in r)/len(r),
                "routes":dict(sorted(Counter(x["route"] for x in r).items()))}
    return out


def pairs(rows):
    rng=Random(int(statesha(ROOT_SEED,"paired-dev-bootstrap")[:32],16))
    replicates=4096; n=len(rows)
    picks=[[rng.randrange(n) for _ in rows] for _ in range(replicates)]
    out={}
    for arm in ("column_exact","mendo_exact"):
        a=[]
        for x in rows:
            q=[z["320"] for z in x["trials"]]
            a.append(sum(t["edge_exact"]["delivered"]-t[arm]["delivered"] for t in q)/len(q))
        b=sorted(sum(a[j] for j in ind)/n for ind in picks)
        out[arm]={"edge_minus_comparator_delivery":sum(a)/n,
                  "dev_prompt_cluster_percentile_interval":[b[int(.025*replicates)],b[int(.975*replicates)]],
                  "prompt_directions":{"win":sum(v>0 for v in a),"tie":sum(v==0 for v in a),
                                       "loss":sum(v<0 for v in a)}}
    return out


def native_dev(folder,panel,compact=False):
    reference=summarize(folder,panel)
    if (reference["manifest_sha256"],reference["seal_sha256"])!=(MANIFEST_SHA,SEALED_SHA):
        raise ValueError("requires exact retained dev48 original seals")
    methods=engines()
    contexts=[]
    for x in reference["contexts"]:
        id=x["id"]
        y=json.loads((folder/(id+".json")).read_bytes())
        # Pass only the 320-bit paid tape; labels or references never enter.
        trials=[score(bytes.fromhex(b),(id,j),methods) for j,b in enumerate(y["raw_tape_hex"])]
        contexts.append({"id":id,"status":x["status"],"trials":trials})
    return {"phase":"locked_original_CUDA_source_CPU_replay_only",
        "source_manifest_sha256":MANIFEST_SHA,"source_seal_sha256":SEALED_SHA,
        "pinned": {"all_bias_edge_exact":EDGE_SHA,"approximate_count_rows":ROW_SHA},
        "direct_exact_scope":"CALM-Mendo serial exact with same persistent raw FIFO; not all shared",
        "analysis_scope":"fixed already opened dev48; not independent validation or native time",
        "aggregate":summarize_small(contexts),"per_context":contexts}


def smoke():
    out=[]
    for j,p in enumerate((0.,.25,.33,.5,.67,1.)):
        r=Random(j)
        t=bytes(int(r.random()<p) for _ in range(320))
        out.append({"id":str(j),"trials":[score(t,(j,0),engines())]})
    a=summarize_small(out)
    assert a["320"]["broad_approx320"]["complete"]==6
    assert a["256"]["edge_exact"]["complete"]==0
    assert a["320"]["edge_exact"]["complete"]>=2
    assert a["320"]["edge_exact"]["censored_billed_mean"]==320
    for rec in (out[0],out[-1]):
        for row in rec["trials"][0]["320"].values():
            if row["delivered"]:
                assert row["B_count"]==(128 if rec is out[-1] else 0)
    print(json.dumps(a,sort_keys=True,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    op=p.add_subparsers(dest="command",required=True)
    op.add_parser("smoke")
    d=op.add_parser("sealed-dev")
    d.add_argument("folder",type=Path)
    d.add_argument("panel",type=Path)
    d.add_argument("--compact",action="store_true")
    args=p.parse_args()
    if args.command=="smoke":
        smoke()
    else:
        print(json.dumps(native_dev(args.folder,args.panel,args.compact),sort_keys=True,indent=2))
