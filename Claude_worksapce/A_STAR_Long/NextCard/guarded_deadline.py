#!/usr/bin/env python3
"""CALM word powering with a reserved fallback, vs same-cap alternatives."""
import argparse
import collections
import json
import math
from pathlib import Path
import random
import statistics

from word_frontier import dataset, Real, Mock, Oracle, Stop, seed, sha, canonical, lock, store, read, choose, make_panel
from protocol import atomic_bytes
from collision_power import sample_collision

RULE = "guarded-deadline-20261204-v1"
DEADLINE = .75
BASELINES = ("raw", "mode", "empirical", "factorial_small", "factorial_mid", "factorial")
ARMS = BASELINES + ("wald", "guarded")
CAPS = (512, 2048)

def panel(cache):
    # Exclude every context from the original quality run and the later word frontier.
    excluded = {x["id"] for xs in dataset.load_public(cache).values() for x in xs}
    excluded |= {x["id"] for xs in make_panel(cache).values() for x in xs}
    old = dataset.RULE, dataset.SIZES
    try:
        dataset.RULE, dataset.SIZES = RULE, {"pool": 400}
        pool = [x for x in dataset.load_public(cache)["pool"] if x["id"] not in excluded]
    finally:
        dataset.RULE, dataset.SIZES = old
    if len(pool) < 112:
        raise ValueError("not enough disjoint contexts")
    return {"dev": pool[:16], "holdout": pool[16:112]}

def one(back, item, rep, cap, arm):
    back.reset(seed(RULE, "source", item["id"], rep))
    t = back.clock()
    back.context(item["prompt"])
    o = Oracle(back, "word", 64, t, cap=cap, stop=DEADLINE)
    r = random.Random(seed(RULE, "coin", item["id"], rep, cap, arm))
    y, source, reason = None, "abstain", None
    try:
        if arm == "guarded":
            reserve = o.draw_one()
            # A valid anchor is one IID raw label, set aside before the exact continuation.
            # A margin reduces fallback delivery loss after an uninterruptible kernel.
            o.stop = .90 * DEADLINE
            try:
                y = sample_collision(o, r, "2.75")
                source = "exact"
            except Stop as e:
                y, source, reason = reserve, "fallback", str(e)
        elif arm == "wald":
            y, source = sample_collision(o, r, "2.75"), "exact"
        elif arm == "raw":
            y, source = o.draw_one(), "raw"
        else:
            n = {"mode":256, "factorial_small":min(256,cap//4), "factorial_mid":min(640,cap//2)}.get(arm,cap)
            y, source = choose(o, r, "factorial" if arm.startswith("factorial") else arm, n), arm
    except Stop as e:
        reason = str(e)
    back.sync()
    elapsed = back.clock() - t
    if y is None or elapsed > DEADLINE:
        y, source = None, "abstain"
        reason = "deadline" if elapsed > DEADLINE else reason
    return {"rep":rep,"cap":cap,"arm":arm,"word":y,"source":source,"reason":reason,
            "gold_hit":int(y is not None and y == item["gold"]),"elapsed":elapsed,
            "rmst": min(elapsed,DEADLINE) if y is not None else DEADLINE,
            "physical":o.physical,"raw":o.raw,"valid":o.valid}

def mean_ci(a, tag, n=2400):
    rng = random.Random(seed(RULE,"ci",tag))
    b = sorted(statistics.mean(rng.choices(a,k=len(a))) for _ in range(n))
    return {"mean":statistics.mean(a),"ci95":[b[n//40],b[n-1-n//40]]}

def summarize(blocks, frozen=None):
    out = {}
    for cap in CAPS:
        v={}
        for arm in ARMS:
            all_stats = {}
            for block in blocks:
                rows=[x for x in block["rows"] if x["cap"]==cap and x["arm"]==arm]
                p={"gold":statistics.mean(x["gold_hit"] for x in rows),
                   "delivered":statistics.mean(x["word"] is not None for x in rows),
                   "fallback":statistics.mean(x["source"]=="fallback" for x in rows),
                   "rmst":statistics.mean(x["rmst"] for x in rows),
                   "p95":sorted(x["rmst"] for x in rows)[math.ceil(.95*len(rows))-1],
                   "physical":statistics.mean(x["physical"] for x in rows)}
                if arm in ("guarded","wald"):
                    p["upper_bound_tv_with_abstain"]=statistics.mean(x["source"]!="exact" for x in rows)
                all_stats[block["id"]]=p
            v[arm]=all_stats
        out[str(cap)] = {
            "arms": {a:{m:mean_ci([z[m] for z in x.values()],(cap,a,m))
                        for m in next(iter(x.values()))} for a,x in v.items()},
            "guarded_minus": {a:{m:mean_ci([v["guarded"][i][m]-v[a][i][m] for i in v[a]],(cap,a,"delta",m))
                         for m in ("gold","delivered","rmst","p95","physical")} for a in ARMS if a!="guarded"}}
    frozen = frozen or {c: max(BASELINES,key=lambda a:(v["arms"][a]["gold"]["mean"], -v["arms"][a]["rmst"]["mean"],a))
                        for c,v in out.items()}
    return {"protocol":RULE,"n_contexts":len(blocks),"deadline":DEADLINE,"by_physical_cap":out,
            "chosen_baseline_by_cap":frozen,
            "bootstrap_unit":"context; paired; nominal intervals",
            "primary":["2048","guarded_minus",frozen["2048"],"gold"],
            "tv_note":"mean non-exact indicator bounds TV in the ideal IID coupling; never inferred from pooled word histograms"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--stage",required=True,choices=("dev","holdout"))
    p.add_argument("--mock",action="store_true")
    p.add_argument("--max-new",type=int,help="checkpoint after this many new contexts; omit to finish stage")
    a=p.parse_args()
    if a.max_new is not None and a.max_new<1:
        p.error("--max-new must be positive")
    frozen = None
    if not a.mock and a.stage=="holdout":
        s=json.loads((a.out/"dev"/"summary.json").read_text())
        if s["mock"] or s["n_contexts"]!=16:
            raise ValueError("requires completed 16-context real dev first")
        frozen = s["chosen_baseline_by_cap"]
        if set(frozen)!=set(map(str,CAPS)) or any(m not in BASELINES for m in frozen.values()):
            raise ValueError("bad frozen baseline")
    if a.mock:
        items=dataset.mock_public()[a.stage][:2]
    else:
        items=panel(a.out/"input/lambada.jsonl")[a.stage]
    root=a.out/a.stage
    root.mkdir(parents=True,exist_ok=True)
    reps=2 if a.mock else (24 if a.stage=="dev" else 64)
    import word_frontier, backend, samplers, collision_power, fractional_power, protocol
    modules=(word_frontier,backend,samplers,collision_power,fractional_power,protocol,dataset)
    lock(root/"contract.json",{"protocol":RULE,"mock":a.mock,"stage":a.stage,"reps":reps,
         "items":[(x["id"],sha(x["prompt"].encode())) for x in items],"caps":CAPS,"arms":ARMS,
         "frozen":frozen,"code":{Path(z).name:sha(Path(z).read_bytes()) for z in [__file__]+[m.__file__ for m in modules]}})
    back=Mock("L") if a.mock else Real(a.out/"calm_meta","L")
    # Keep different hardware/software runs from silently sharing a timing table.
    lock(root/"hardware.json",back.hardware)
    back.context(items[0]["prompt"]);back.batch(64);back.sync()
    results=[]
    new=0
    for item in items:
        f=root/(item["id"]+".json.gz")
        if f.exists() and f.with_suffix(".sha256").exists():
            b=read(f)
            if b["id"]!=item["id"] or len(b["rows"])!=reps*len(ARMS)*len(CAPS):
                raise ValueError("verified receipt has wrong identity or size")
        elif a.max_new is None or new<a.max_new:
            rows=[]
            for rep in range(reps):
                order=[(c,x) for c in CAPS for x in ARMS]
                random.Random(seed(RULE,"order",item["id"],rep)).shuffle(order)
                rows.extend(one(back,item,rep,c,x) for c,x in order)
            b={"id":item["id"],"runtime_id":back.runtime_id,"rows":rows}
            store(f,b)
            new+=1
            print("VERIFIED",item["id"],flush=True)
        else:
            break
        results.append(b)
    if len(results)==len(items):
        s=summarize(results, frozen)
        atomic_bytes(root/"summary.json",canonical(dict(s,mock=a.mock))+b"\n")
        print("STAGE_DONE",root/"summary.json",flush=True)

if __name__=="__main__":
    main()
