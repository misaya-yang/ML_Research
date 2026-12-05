#!/usr/bin/env python3
"""Distinct frozen 6i: CALM-L C1 three-checkpoint versus two exact controls.

Not a dispatch instruction. The native A/B provider, paid micro64 FIFO,
32-mark target and 2048-row abstention policy are inherited unchanged.
Wall time is measured, never used to cancel a return. Independent source
calibration begins only after all timed trials have been sealed.
"""
import argparse
from collections import Counter
from itertools import combinations, permutations
import json
import math
import os
from pathlib import Path
from random import Random
import re
from statistics import mean
from time import perf_counter_ns

import native_binary_275_wall_trial as base
import rational_275_three_checkpoint as three
from native_binary_275_wall_trial import (
    CAP, MICRO, M, REF_N, SLO_MS, WALL_SHA, backend, cache_root, check_pair,
    check_trial, collect_ref, hexsha, mock_prep, need, pack, put, received,
    seed, sha, trial, wall_provenance,
)

SCHEMA = "calm-native-binary-alpha275-three-checkpoint-ordered32-v1"
SPLIT = {"preflight":"alpha275-three-dev","holdout":"alpha275-three-heldout"}
CONTEXTS = {"preflight":4,"holdout":32}
REPS = {"preflight":8,"holdout":12}
ARMS = ("three_checkpoint_exact_275", *base.ARM)
ORDERS = tuple(permutations(ARMS))
OUTER, OLD = (.33,.67),(.425,.575)
MIN_BAND = 12
THREE_SOURCE = "344718eafb2799cc7e37713c9dcff856f974a1ea33fef0b8aee66090be697846"
THREE_TABLE = "736d15dc479e73d12f43151ff66e75a55747a603988237951503ec87c631d7de"
BASE_SOURCE = "9d064aeb9f5a5ca2048693fd4f1d9093cdad5464838e464b95a5e9351213a5a8"
PINS = {"three_source":THREE_SOURCE,"three_table":THREE_TABLE,"six_h_runner":BASE_SOURCE,
        "prefix_table":base.TABLE_SHA,"prefix_source":base.PREFIX_SOURCE_SHA,
        "scalar_source":base.SCALAR_SOURCE_SHA}
ROUTES = dict(zip(ARMS,(
    {"certain-unanimous-prefix","checkpoint-192","checkpoint-256","exact-repair"},
    {"certain-unanimous-prefix","late-fast","exact-repair"},
    {"serial"},
)))
EXACT_FAST_LOGICAL = {"certain-unanimous-prefix":88,"checkpoint-192":192,
                      "checkpoint-256":256,"late-fast":256}


def engines():
    need(sha(Path(three.__file__).read_bytes())==THREE_SOURCE and three.PIN==THREE_TABLE and
         (three.A,three.D,three.M,three.MIN,three.N0,three.N1)==(11,4,32,88,192,256) and
         sha(Path(base.__file__).read_bytes())==BASE_SOURCE,"registered exact runtime changed")
    incumbent = base.engines()
    new = three.ThreeCheckpointExact275()
    def joint(draw,rng):
        notes = {}
        word = new.run_marked(draw,lambda row:row[1],rng,notes)
        need(notes["logical"]==draw.used,"three-stage runtime and paid FIFO disagree")
        return word,notes["route"]
    return {ARMS[0]:joint,**incumbent}


def order(i,j):
    return ORDERS[(seed(SCHEMA,i,"order")%len(ORDERS)+j)%len(ORDERS)]


def all_pairs(group):
    need(set(group)==set(ARMS),"missing exact competitor")
    # Comparing only to the faster arm could leave an unchecked suffix
    # common to the two longer-running opponents.
    for a,b in combinations(ARMS,2):
        check_pair(group[a],group[b])


def check_arm_record(arm,value):
    check_trial(value)
    route = value["route"]
    need(route in ROUTES[arm] | {"paid_cap"} and value["final_exact"]==(route!="paid_cap")
         and (route not in EXACT_FAST_LOGICAL or value["logical"]==EXACT_FAST_LOGICAL[route])
         and (route!="serial" or value["logical"]>=3*M)
         and (route!="exact-repair" or value["logical"]>=256+3*M),
         "claimed route is not an admissible billed path for this arm")


def choose(rows,stage):
    need(stage in SPLIT and len(rows)==36 and len({x["id"] for x in rows})==36 and
         len({x["prompt_sha256"] for x in rows})==36,"unexpected frozen prompt list")
    picked = [x for x in rows if x["split"]==SPLIT[stage]]
    need(len(picked)==CONTEXTS[stage] and all(
         re.fullmatch(r"boolq-validation-\d+",x["id"]) and hexsha(x["prompt_sha256"]) and
         sha(x["prompt"].encode())==x["prompt_sha256"] for x in picked),"changed frozen cohort")
    return picked


def stratify(k):
    need(type(k) is int and 0<=k<=REF_N,"invalid independent source reference")
    radius = math.sqrt(math.log(2*CONTEXTS["holdout"]/.05)/(2*REF_N))+1e-12
    lo,hi = max(0,k/REF_N-radius),min(1,k/REF_N+radius)
    if OUTER[0]<=lo<=hi<=OUTER[1]:
        category = "in-new"
    elif hi<OUTER[0] or lo>OUTER[1]:
        category = "out-of-new"
    else:
        category = "unresolved-new"
    return {"interval":[lo,hi],"category":category,
            "wider_only":category=="in-new" and (hi<OLD[0] or lo>OLD[1]),
            "within_old":OLD[0]<=lo<=hi<=OLD[1]}


def run(out,rows,stage,prep,gen,sync,check,runtime,inputs,mock):
    need(not (mock and stage=="holdout"),"mock may not consume the fresh heldout cohort")
    chosen = choose(rows,stage)
    need(not out.exists(),"timing study requires a fresh output path")
    cards = engines()
    out.mkdir()
    h = {"schema":SCHEMA,"stage":stage,"mock":mock,"runtime":json.loads(pack(runtime)),
         "inputs":inputs,"pins":PINS,"code_sha256":sha(Path(__file__).read_bytes()),
         "alpha":"11/4","outputs":M,"physical_cap":CAP,"descriptive_slo_ms":SLO_MS,
         "reference_n":REF_N if stage=="holdout" else 0,"reps":REPS[stage],
         "contexts":{r["id"]:r["prompt_sha256"] for r in chosen}}
    put(out/"manifest.json",pack(h))
    timed,refs,states,used = {},{},{},set()

    def source_key(i,*pieces):
        k = seed(SCHEMA,i,*pieces)
        need(k not in used,"shared seed outside the paired source regeneration")
        used.add(k)
        return k

    try:
        for row in chosen:
            check()
            i = row["id"]
            sync()
            begin = perf_counter_ns()
            source,toks = prep(row["prompt"])
            sync()
            prefill = perf_counter_ns()-begin
            received(source,gen(source_key(i,"warmup-excluded")))
            sync()
            states[i] = source,toks
            pairs = []
            for j in range(REPS[stage]):
                k = source_key(i,j,"paired-physical-regeneration")
                methods = order(i,j)
                records = {a:trial(source,gen(k),cards[a],Random(seed(SCHEMA,i,j,a,"private")),sync)
                           for a in methods}
                all_pairs(records)
                pairs.append({"rep":j,"order":methods,"arms":records})
            v = pack({"id":i,"prompt_sha256":row["prompt_sha256"],"token_sha256":toks,
                      "warmup_paid_outside_trial":MICRO,"prefix_prefill_ns":prefill,"pairs":pairs})
            put(out/(i+".json"),v)
            timed[i] = sha(v)
        if stage=="holdout":
            put(out/"timed-closed.json",pack(timed))
            for row in chosen:
                check()
                i = row["id"]
                source,toks = states[i]
                b,ties = collect_ref(source,gen(source_key(i,"post-timing-reference-only")))
                sync()
                v = pack({"id":i,"token_sha256":toks,"physical":REF_N,"count_B":b,"ties":ties})
                put(out/(i+".reference.json"),v)
                refs[i] = sha(v)
        check()
    except BaseException as exc:
        put(out/"failed.json",pack({"schema":SCHEMA,"reason_type":type(exc).__name__,
                                    "timed_contexts":len(timed),"references":len(refs)}))
        raise
    put(out/"complete.json",pack({"manifest_sha256":sha(pack(h)),"timed":timed,"references":refs}))


def summary(folder):
    raw = (folder/"manifest.json").read_bytes()
    h = json.loads(raw)
    d = json.loads((folder/"complete.json").read_bytes())
    stage = h["stage"]
    need(h["schema"]==SCHEMA and stage in SPLIT and h["pins"]==PINS and
         len(h["contexts"])==CONTEXTS[stage] and len(set(h["contexts"].values()))==CONTEXTS[stage] and
         h["reps"]==REPS[stage] and h["outputs"]==M and h["alpha"]=="11/4" and
         (h["physical_cap"],h["descriptive_slo_ms"])==(CAP,SLO_MS) and
         d["manifest_sha256"]==sha(raw) and set(d["timed"])==set(h["contexts"]) and
         not (folder/"failed.json").exists(),"unsealed or changed exact trial")
    if not h["mock"]:
        need(hexsha(h["runtime"]["runtime_id"]) and h["inputs"]["anchor_6e_sha256"]==WALL_SHA,
             "missing actual native owner provenance")
    if stage=="holdout":
        need(h["mock"] is False and h["reference_n"]==REF_N and
             set(d["references"])==set(h["contexts"]) and
             json.loads((folder/"timed-closed.json").read_bytes())==d["timed"],
             "incomplete independent heldout source evaluation")
    else:
        need(h["reference_n"]==0 and not d["references"] and
             not (folder/"timed-closed.json").exists(),"unscored stage used new references")
    rows = []
    for i,prompt_sha in sorted(h["contexts"].items()):
        need(re.fullmatch(r"boolq-validation-\d+",i) and hexsha(prompt_sha),"unregistered source")
        v = (folder/(i+".json")).read_bytes()
        need(sha(v)==d["timed"][i],"timed outcome seal mismatch")
        q = json.loads(v)
        need(q["id"]==i and q["prompt_sha256"]==prompt_sha and hexsha(q["token_sha256"]) and
             q["warmup_paid_outside_trial"]==MICRO and len(q["pairs"])==REPS[stage],
             "unexpected timed outcome")
        for j,r in enumerate(q["pairs"]):
            need(r["rep"]==j and tuple(r["order"])==order(i,j),"reordered paired run")
            all_pairs(r["arms"])
            for a,value in r["arms"].items():
                check_arm_record(a,value)
        q["scope"] = None
        if stage=="holdout":
            ev = (folder/(i+".reference.json")).read_bytes()
            need(sha(ev)==d["references"][i],"independent source seal mismatch")
            x = json.loads(ev)
            need(x["id"]==i and x["token_sha256"]==q["token_sha256"] and x["physical"]==REF_N
                 and type(x["ties"]) is int and 0<=x["ties"]<=REF_N,
                 "changed independent source budget/prefix")
            q["scope"] = stratify(x["count_B"])
        rows.append(q)
    return analyze(h,rows)


def analyze(h,rows):
    def early(x,n):
        return x["final_exact"] and x["physical"]<=n

    def restricted(x):
        return min(x["wall_ns"]/1e6,SLO_MS) if x["final_exact"] else SLO_MS

    def describe(t):
        completed = [x for x in t if x["final_exact"]]
        all_done = len(completed)==len(t)
        info = {"requests":len(t),"completed_exact":len(completed),
                "by_192_paid":sum(early(x,192) for x in t),
                "by_256_paid":sum(early(x,256) for x in t),
                "on_time_exact":sum(x["wall_ns"]<=SLO_MS*1_000_000 for x in completed),
                "raw_physical_total_with_censors":sum(x["physical"] for x in t),
                "full_mean_paid":mean(x["physical"] for x in t) if all_done else None,
                "full_mean_wall_ms":mean(x["wall_ns"]/1e6 for x in t) if all_done else None,
                "routes":dict(sorted(Counter(x["route"] for x in t).items()))}
        if h["stage"]=="preflight":
            info["engineering_slo_restricted_ms"] = mean(map(restricted,t))
        return info

    def cohort(ww,name):
        n = len(ww)
        if not n:
            return {"contexts":0}
        per_arm = {a:describe([p["arms"][a] for r in ww for p in r["pairs"]]) for a in ARMS}
        rng = Random(seed(SCHEMA,name,"paired-prompt-bootstrap"))
        bs = [[rng.randrange(n) for _ in range(n)] for _ in range(4096)] if n>=4 else []
        def compare(a,b,key,measure,delta=False):
            if key in ("paid_ratio","wall_ratio") and any(
                 per_arm[z]["requests"]!=per_arm[z]["completed_exact"] for z in (a,b)):
                return {"value":None,"paired_prompt_percentile_95":None,"unavailable":"paid-cap abstention"}
            u,v = ([mean(measure(p["arms"][z]) for p in r["pairs"]) for r in ww] for z in (a,b))
            def stat(ix):
                x,y = sum(u[i] for i in ix),sum(v[i] for i in ix)
                return (x-y)/len(ix) if delta else x/y
            boot = sorted(stat(ix) for ix in bs)
            return {"value":stat(range(n)),"paired_prompt_percentile_95":[boot[102],boot[3993]] if boot else None}
        result = {}
        for other in ARMS[1:]:
            a = ARMS[0]
            result[other] = {
                "paid_ratio":compare(a,other,"paid_ratio",lambda q:q["physical"]),
                "wall_ratio":compare(a,other,"wall_ratio",lambda q:q["wall_ns"]),
                "delivery_192_difference":compare(a,other,"delivery_192_difference",lambda q:early(q,192),True),
                "delivery_256_difference":compare(a,other,"delivery_256_difference",lambda q:early(q,256),True),
            }
        return {"contexts":n,"per_arm":per_arm,"candidate_vs_each_control":result}

    sco = {"all":cohort(rows,"all")}
    preflight,paid,wall,joint = None,None,None,None
    wins = None
    if h["stage"]=="preflight":
        a = sco["all"]["per_arm"]
        x,y,z = [a[b] for b in ARMS]
        fastest = min(y["engineering_slo_restricted_ms"],z["engineering_slo_restricted_ms"])
        preflight = (not h["mock"] and all(v["completed_exact"]==32 for v in a.values()) and
                     x["by_192_paid"]>=y["by_192_paid"]+4 and
                     x["engineering_slo_restricted_ms"]<=1.10*fastest)
    else:
        for g in ("in-new","out-of-new","unresolved-new"):
            sco[g] = cohort([r for r in rows if r["scope"]["category"]==g],g)
        for g in ("wider_only","within_old"):
            sco[g] = cohort([r for r in rows if r["scope"][g]],g)
        p = sco["in-new"]
        if p["contexts"]>=MIN_BAND:
            def win(x):
                ci = x["paired_prompt_percentile_95"]
                return ci is not None and ci[1]<1
            wins = {a:{k:win(c[k]) for k in ("paid_ratio","wall_ratio")}
                    for a,c in p["candidate_vs_each_control"].items()}
            paid = all(v["paid_ratio"] for v in wins.values())
            wall = all(v["wall_ratio"] for v in wins.values())
            joint = paid and wall
    return {"schema":SCHEMA,"stage":h["stage"],"mock":h["mock"],"runtime":h["runtime"],
            "inputs":h["inputs"],"pins":PINS,"preflight_pass":preflight,"each_exact_win_in_band":wins,
            "paid_beats_both_in_band":paid,"wall_beats_both_in_band":wall,
            "joint_paid_wall_win_vs_both_in_band":joint,"min_fully_in_band":MIN_BAND,
            "source_interval_scope":"Simultaneous Hoeffding over 32 independently measured sources; trial intervals separate.",
            "scope_reports":sco}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest","panel","out","owner-root","wall-receipt","preflight-dir"):
        ap.add_argument("--"+name,type=Path)
    ap.add_argument("--stage",choices=SPLIT)
    ap.add_argument("--hub-cache",type=Path,default=cache_root())
    ap.add_argument("--vendor-cache",type=Path,
                    default=Path(os.environ.get("A2_CALM_SOURCE_CACHE","/content/a2-pinned-calm")))
    g = ap.add_mutually_exclusive_group(required=True)
    for name in ("validate-only","cpu-mock","native"):
        g.add_argument("--"+name,action="store_true")
    g.add_argument("--summary",type=Path)
    a = ap.parse_args()
    if a.summary:
        print(json.dumps(summary(a.summary),indent=2,sort_keys=True))
        return
    if not (a.stage and a.manifest and a.panel):
        ap.error("require --stage --manifest --panel")
    from native_binary_alpha275_three_panel import load
    rows = load(a.manifest,a.panel)
    choose(rows,a.stage)
    inputs = {"three_manifest_sha256":sha(a.manifest.read_bytes()),
              "three_panel_sha256":sha(a.panel.read_bytes()),"anchor_6e_sha256":WALL_SHA}
    if a.validate_only:
        engines()
        print(json.dumps({"inputs":inputs,"pins":PINS,"stage":a.stage,"native":False},sort_keys=True))
        return
    if not a.out or a.out.exists():
        ap.error("require a fresh --out")
    if a.cpu_mock:
        run(a.out,rows,a.stage,mock_prep,Random,lambda:None,lambda:None,{},inputs,True)
        return
    if not (a.owner_root and a.wall_receipt):
        ap.error("native requires original --owner-root and --wall-receipt")
    runtime = wall_provenance(a.wall_receipt)
    prior = None
    if a.stage=="holdout":
        if not a.preflight_dir:
            ap.error("heldout requires sealed passing native --preflight-dir")
        prior = summary(a.preflight_dir)
        need(prior["preflight_pass"] is True and prior["inputs"]==inputs and prior["pins"]==PINS and
             prior["runtime"]["runtime_id"]==runtime,"unscored native preflight did not admit this study")
    with backend(a) as (prep,gen,sync,check,meta):
        meta = json.loads(pack(meta))
        need(meta["runtime_id"]==runtime and (prior is None or meta==prior["runtime"]),
             "original owner/model/runtime receipt changed")
        run(a.out,rows,a.stage,prep,gen,sync,check,meta,inputs,False)


if __name__=="__main__":
    main()
