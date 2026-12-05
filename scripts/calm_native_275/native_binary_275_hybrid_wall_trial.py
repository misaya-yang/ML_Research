#!/usr/bin/env python3
"""Closed native C1 trial for first answer versus eventual exact answer.

Not a launch instruction. Every hybrid request calls finalize; paid-cap
abstention is never treated as an exact result. The distribution bound is a
theorem on the source band, not measured on these service contexts.
"""
import argparse
from collections import Counter
from hashlib import sha256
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
import rational_275_approx_256 as approx
import rational_275_first_then_final as hybrid
import rational_275_three_checkpoint as three
from native_binary_275_wall_trial import (
    CAP, M, MICRO, SLO_MS, WALL_SHA, backend, cache_root, check_pair,
    hexsha, mock_prep, need, pack, put, received, seed, sha, wall_provenance,
)
from sealed_calm_dev_replay import Budget, Ledger

SCHEMA = "calm-native-binary-alpha275-first-then-final-ordered32-v1"
SPLITS = {"preflight":"alpha275-hybrid-dev","holdout":"alpha275-hybrid-heldout"}
CONTEXTS = {"preflight":4,"holdout":24}
REPS = {"preflight":8,"holdout":12}
OPTIONAL_REFERENCE_N = 8192
H, P, X = "hybrid_first_final","pure_approx256","three_checkpoint_exact_only"
ARMS = (H,P,X)
ORDERS = tuple(permutations(ARMS))
FAST = {"certain-unanimous-prefix":88,"checkpoint-192":192,"checkpoint-256":256}
PINS = {
    "hybrid_source":"4758b14f32f8b3c5ec73f52988f2970458e36b84e749ddb49be6ca57d367afa1",
    "approx_source":"354d0fe89e1cf1738a1df01d678755b110caefae22b01712fb8c256811e5debf",
    "three_source":"344718eafb2799cc7e37713c9dcff856f974a1ea33fef0b8aee66090be697846",
    "wall_source":"9d064aeb9f5a5ca2048693fd4f1d9093cdad5464838e464b95a5e9351213a5a8",
    "three_table":"736d15dc479e73d12f43151ff66e75a55747a603988237951503ec87c631d7de",
    "approx_table":"9c88e46b6942238457f407f9330445d5e370bcbbf8f85b091e006b0ca7ae046c",
}
TV_SCOPE = {"source_band":[.33,.67],"hybrid_first_ordered_group_TV_upper":.013818013486378,
            "pure_first_ordered_group_TV_upper":.016365276430048,
            "scope":"Proved for the full first-word law on the band, not conditional on later exact completion."}


def pure_cached(draw,label,coins,table):
    """Same ordering, weights and coins as the audited pure arm; no file I/O."""
    marks = ([],[])
    for _ in range(approx.N):
        x = draw()
        b = label(x)
        need(type(b) is int and b in (0,1),"binary marks required")
        marks[b].append(x)
    u = coins.randrange(approx.DEN)
    for j,w in enumerate(table[len(marks[1])]):
        if u<w:
            y = marks[0][:M-j]+marks[1][:j]
            coins.shuffle(y)
            return tuple(y)
        u-=w
    raise ArithmeticError("invalid pinned approximate probability row")


def prepare_factories():
    for k,mod in (("hybrid_source",hybrid),("approx_source",approx),("three_source",three),("wall_source",base)):
        need(sha(Path(mod.__file__).read_bytes())==PINS[k],"unregistered implementation bytes")
    need((three.PIN,approx.PIN,approx.N,three.N1,three.A,three.D,three.M)==
         (PINS["three_table"],PINS["approx_table"],256,256,11,4,M),"incompatible pinned arm")
    exact,_,_ = hybrid.components()
    return exact,approx.load()


def check_marks(word,draw,tape):
    need(len(word)==len({i for i,_ in word})==M and all(
        type(i) is int and type(b) is int and 0<=i<draw.used and
        tape[i//MICRO][i%MICRO]==b for i,b in word),
        "output is not 32 distinct original paid marks")


def request(arm,source,latent,exact_rng,approx_rng,sync,factories,cap=CAP):
    """All three arms share physical billing; clocks are observed, not gates."""
    exact,table = factories
    need(arm in ARMS,"unsupported arm")
    tape,ties = [],[]
    first,final = None,None
    sync()
    t0 = perf_counter_ns()
    def supply():
        b,t = received(source,latent)
        tape.append(b)
        ties.append(t)
        return b
    draw = Ledger(supply,cap)
    route = None
    first_word,final_word = None,None
    def snapshot(word):
        check_marks(word,draw,tape)
        sync()
        return (perf_counter_ns()-t0,draw.used,draw.paid)
    try:
        if arm==H:
            r = hybrid.Request(draw,lambda row:row[1],exact_rng,approx_rng)
            need(r.used==draw.used,"hybrid first checkpoint and FIFO disagree")
            first_word,route = r.first,r.route
            first = snapshot(first_word)
            first_is_final = r.final is not None
            final_word = r.finalize()  # never conditional on what first returned
            need(r.used==draw.used,"hybrid final and paid FIFO disagree")
            if first_is_final:
                need(final_word==first_word and (draw.used,draw.paid)==first[1:],
                     "already-definitive checkpoint changed on finalize")
                final = first
            else:
                final = snapshot(final_word)
        elif arm==P:
            first_word = pure_cached(draw,lambda row:row[1],approx_rng,table)
            first,route = snapshot(first_word),"always-approximate"
        else:
            state = {}
            first_word = exact.run_marked(draw,lambda row:row[1],exact_rng,state)
            need(state["logical"]==draw.used,"exact-only runtime and paid FIFO disagree")
            first = final = snapshot(first_word)
            final_word,route = first_word,state["route"]
        terminal = "approximate-only" if arm==P else "completed-exact"
    except Budget:
        terminal = "paid-cap-abstention"
        if arm==X:
            route = "paid_cap"
        # With cap at least 256 this can occur only during hybrid repair
        # or exact-only execution. It must not erase an emitted first.
        need(arm==X or (arm==H and route=="provisional" and first is not None),
             "first contract failed below its certified paid cap")
    sync()
    terminal_ns = perf_counter_ns()-t0
    need(MICRO*len(tape)==draw.paid and 0<draw.used<=draw.paid<=cap,"unaccounted physical billing")
    h = sha256()
    digests = []
    for b in tape:
        h.update(b)
        digests.append(h.hexdigest())
    def stamp(v,word):
        if v is None:
            return None
        return {"elapsed_ns":v[0],"logical":v[1],"physical":v[2],"marked_sha256":sha(pack(word))}
    return {"first":stamp(first,first_word),"final":stamp(final,final_word),"terminal":terminal,
            "terminal_ns":terminal_ns,"route":route,"logical":draw.used,"physical":draw.paid,
            "paid_prefixes":digests,"ties":ties,
            "changed_labels":None if first is None or final is None else
                sum(a[1]!=b[1] for a,b in zip(first_word,final_word)),
            "changed_marked_positions":None if first is None or final is None else
                sum(a!=b for a,b in zip(first_word,final_word))}


def compare_paths(records):
    need(set(records)==set(ARMS),"missing arm from a paid source pair")
    for a,b in combinations(ARMS,2):
        check_pair(records[a],records[b])
    h,x = (records[a] for a in (H,X))
    law = ("terminal","logical","physical","paid_prefixes","ties")
    need(all(h[k]==x[k] for k in law) and (h["final"] is None)==(x["final"] is None),
         "hybrid continuation and exact-only used different paid paths")
    if h["final"] is not None:
        need(all(h["final"][k]==x["final"][k] for k in ("logical","physical","marked_sha256")),
             "hybrid and exact-only final marked words differ")
    if h["route"] in FAST:
        need(h["route"]==x["route"],"exact checkpoint disagrees under identical exact coins")
    else:
        need(h["route"]=="provisional" and x["route"] in {"exact-repair","paid_cap"},
             "first-response state did not match exact-only repair state")


def check_record(a,r):
    p,l,wall = (r[k] for k in ("physical","logical","terminal_ns"))
    need(type(p) is type(l) is type(wall) is int and 0<l<=p<=CAP and p%MICRO==0 and wall>0 and
         (l+MICRO-1)//MICRO==p//MICRO==len(r["paid_prefixes"])==len(r["ties"]) and
         all(hexsha(x) for x in r["paid_prefixes"]) and
         all(type(x) is int and 0<=x<=MICRO for x in r["ties"]),"bad paid terminal ledger")
    f,g = r["first"],r["final"]
    for v in (f,g):
        if v is not None:
            need(type(v["physical"]) is type(v["logical"]) is type(v["elapsed_ns"]) is int and
                 0<v["logical"]<=l and 0<v["physical"]<=p and 0<v["elapsed_ns"]<=wall and
                 (v["logical"]+MICRO-1)//MICRO*MICRO==v["physical"] and
                 hexsha(v["marked_sha256"]),"invalid response checkpoint")
    if a==P:
        need(r["terminal"]=="approximate-only" and r["route"]=="always-approximate" and
             f is not None and l==p==f["logical"]==f["physical"]==256 and g is None,
             "pure approximation misreported as a final exact result")
    else:
        complete = r["terminal"]=="completed-exact"
        need((complete and g is not None and g["logical"]==l and g["physical"]==p) or
             (not complete and r["terminal"]=="paid-cap-abstention" and g is None and p==CAP),
             "censored request misreported as final")
        if r["route"] in FAST:
            need(l==FAST[r["route"]] and p==(l+MICRO-1)//MICRO*MICRO,
                 "exact checkpoint has the wrong physical invoice")
        if a==X:
            need(f==g and r["route"] in (set(FAST)|{"exact-repair"} if complete else {"paid_cap"}),
                 "exact-only emitted a provisional response")
        else:
            need(f is not None and f["physical"]<=256 and
                 ((r["route"] in FAST and f==g) or (r["route"]=="provisional" and f["logical"]==256)),
                 "invalid hybrid first/final transition")
    if f is not None and g is not None:
        need(f["elapsed_ns"]<=g["elapsed_ns"] and f["physical"]<=g["physical"] and
             all(type(r[z]) is int and 0<=r[z]<=M for z in ("changed_labels","changed_marked_positions")) and
             r["changed_labels"]<=r["changed_marked_positions"] and
             (f["marked_sha256"]==g["marked_sha256"])==(r["changed_marked_positions"]==0),
             "inconsistent actual revision accounting")
    else:
        need(r["changed_labels"] is None and r["changed_marked_positions"] is None,
             "unobserved revision treated as a match")


def order(i,j):
    return ORDERS[((seed(SCHEMA,i,"cell-order")%len(ORDERS))+j)%len(ORDERS)]


def selected(rows,stage):
    need(stage in SPLITS and len(rows)==28 and len({r["id"] for r in rows})==28 and
         len({r["prompt_sha256"] for r in rows})==28,"frozen roster is not distinct")
    q = [x for x in rows if x["split"]==SPLITS[stage]]
    need(len(q)==CONTEXTS[stage] and all(
         re.fullmatch(r"boolq-validation-\d+",x["id"]) and
         sha(x["prompt"].encode())==x["prompt_sha256"] for x in q),"changed frozen stage")
    return q


def source_reference(source,gen):
    count = ties = 0
    for _ in range(OPTIONAL_REFERENCE_N//MICRO):
        b,t = received(source,gen)
        count += sum(b)
        ties += t
    return count,ties


def classify_source(k):
    need(type(k) is int and 0<=k<=OPTIONAL_REFERENCE_N,"invalid evaluator-only count")
    n,m = OPTIONAL_REFERENCE_N,CONTEXTS["holdout"]
    radius = math.sqrt(math.log(2*m/.05)/(2*n)) + 1e-12
    lo,hi = max(0,k/n-radius),min(1,k/n+radius)
    a,b = TV_SCOPE["source_band"]
    return "wholly_in_band" if a<=lo<=hi<=b else ("out_of_band" if hi<a or lo>b else "unresolved")


def run(out,rows,stage,prep,gen,sync,check,runtime,inputs,mock):
    need(not (mock and stage=="holdout"),"mock cannot consume the frozen heldout cohort")
    need(not out.exists(),"require a fresh study path")
    chosen = selected(rows,stage)
    factories = prepare_factories()  # all cached exact and approximate table work outside timing
    out.mkdir()
    tier = inputs.get("holdout_reference_rows_per_context",0)
    need(tier in (0,OPTIONAL_REFERENCE_N),"unregistered evaluator-only budget")
    ref_n = tier if stage=="holdout" else 0
    m = {"schema":SCHEMA,"stage":stage,"mock":mock,"runtime":json.loads(pack(runtime)),
         "inputs":inputs,"pins":PINS,"code_sha256":sha(Path(__file__).read_bytes()),
         "outputs":M,"alpha":"11/4","physical_cap":CAP,"slo_ms":SLO_MS,"reps":REPS[stage],
         "contexts":{x["id"]:x["prompt_sha256"] for x in chosen},"tv_scope":TV_SCOPE,
         "reference_n":ref_n}
    put(out/"manifest.json",pack(m))
    done,refs,sources = {},{},{}
    used = set()
    def distinct(*args):
        k = seed(SCHEMA,*args)
        need(k not in used,"same source seed reused outside an intended pair")
        used.add(k)
        return k
    try:
        for x in chosen:
            check()
            i = x["id"]
            sync()
            a = perf_counter_ns()
            source,tok = prep(x["prompt"])
            sync()
            prefill_ns = perf_counter_ns()-a
            if ref_n:
                sources[i] = source,tok
            received(source,gen(distinct(i,"warmup-outside-clock")))
            sync()
            pairs = []
            for j in range(REPS[stage]):
                k = distinct(i,j,"paired-source-physically-regenerated")
                ex = seed(SCHEMA,i,j,"identical-exact-coin-seed")
                prov = seed(SCHEMA,i,j,"independent-provisional-coin-seed")
                ap = seed(SCHEMA,i,j,"independent-pure-approx-coin-seed")
                need(len({k,ex,prov,ap})==4,"aliased source/private streams")
                arms = {}
                for arm in order(i,j):
                    r = request(arm,source,gen(k),Random(ex),Random(prov if arm==H else ap),sync,factories)
                    check_record(arm,r)
                    arms[arm] = r
                compare_paths(arms)
                pairs.append({"order":order(i,j),"rep":j,"arms":arms})
            z = pack({"id":i,"prompt_sha256":x["prompt_sha256"],"token_sha256":tok,
                      "prefill_ns":prefill_ns,"warmup_rows_outside_requests":MICRO,"pairs":pairs})
            put(out/(i+".json"),z)
            done[i] = sha(z)
        check()
        if ref_n:
            put(out/"timed-closed.json",pack(done))
            for x in chosen:
                check()
                i = x["id"]
                source,tok = sources[i]
                k = distinct(i,"independent-source-calibration-after-all-timing")
                count,ties = source_reference(source,gen(k))
                sync()
                u = pack({"id":i,"token_sha256":tok,"physical":ref_n,"count_B":count,"ties":ties})
                put(out/(i+".reference.json"),u)
                refs[i] = sha(u)
            check()
    except BaseException as exc:
        put(out/"failed.json",pack({"schema":SCHEMA,"reason_type":type(exc).__name__,
                                    "closed_contexts":len(done)}))
        raise
    put(out/"complete.json",pack({"manifest_sha256":sha(pack(m)),"timed":done,"references":refs}))


def summary(folder):
    mraw = (folder/"manifest.json").read_bytes()
    h = json.loads(mraw)
    d = json.loads((folder/"complete.json").read_bytes())
    st = h["stage"]
    need(h["schema"]==SCHEMA and st in SPLITS and h["pins"]==PINS and h["tv_scope"]==TV_SCOPE and
         len(h["contexts"])==CONTEXTS[st] and len(set(h["contexts"].values()))==CONTEXTS[st] and
         (h["outputs"],h["alpha"],h["physical_cap"],h["slo_ms"],h["reps"])==(M,"11/4",CAP,SLO_MS,REPS[st]) and
         d["manifest_sha256"]==sha(mraw) and set(d["timed"])==set(h["contexts"]) and
         not (folder/"failed.json").exists(),"unsealed or changed hybrid trial")
    if not h["mock"]:
        need(hexsha(h["runtime"]["runtime_id"]) and h["inputs"]["anchor_6e_sha256"]==WALL_SHA,
             "missing verified native owner provenance")
    tier = h["inputs"].get("holdout_reference_rows_per_context",0)
    ref_n = h["reference_n"]
    need(tier in (0,OPTIONAL_REFERENCE_N) and ref_n==(tier if st=="holdout" else 0),
         "changed independent source registration")
    if ref_n:
        need(h["mock"] is False and set(d["references"])==set(h["contexts"]) and
             json.loads((folder/"timed-closed.json").read_bytes())==d["timed"],
             "calibration missing or not after sealed timing")
    else:
        need(not d["references"] and not (folder/"timed-closed.json").exists(),
             "unregistered evaluator receipts")
    rows = []
    for i,z in sorted(h["contexts"].items()):
        need(re.fullmatch(r"boolq-validation-\d+",i) and hexsha(z),"unregistered context ID")
        raw = (folder/(i+".json")).read_bytes()
        need(sha(raw)==d["timed"][i],"timed context seal changed")
        q = json.loads(raw)
        need(q["id"]==i and q["prompt_sha256"]==z and hexsha(q["token_sha256"]) and
             len(q["pairs"])==REPS[st] and q["warmup_rows_outside_requests"]==MICRO,
             "invalid warm-context provenance")
        for j,p in enumerate(q["pairs"]):
            need(p["rep"]==j and tuple(p["order"])==order(i,j),"changed paired run order")
            compare_paths(p["arms"])
            for a,y in p["arms"].items():
                check_record(a,y)
        if ref_n:
            u = (folder/(i+".reference.json")).read_bytes()
            need(sha(u)==d["references"][i],"independent source seal changed")
            ev = json.loads(u)
            need(ev["id"]==i and ev["token_sha256"]==q["token_sha256"] and ev["physical"]==ref_n and
                 type(ev["ties"]) is int and 0<=ev["ties"]<=ref_n,"calibration didn't match fixed source")
            q["reference_band"] = classify_source(ev["count_B"])
        rows.append(q)
    return analyze(h,rows)


def analyze(h,rows):
    def describe(arm):
        b = [p["arms"][arm] for v in rows for p in v["pairs"]]
        o = {"requests":len(b),"routes":dict(sorted(Counter(x["route"] for x in b).items())),
             "terminals":dict(sorted(Counter(x["terminal"] for x in b).items())),
             "any_terminal_paid_total":sum(x["physical"] for x in b)}
        for k in ("first","final"):
            w = [x[k] for x in b if x[k] is not None]
            if arm==P and k=="final":
                o[k] = None  # approximate-only is not a failed exact arm
                continue
            ns = sorted(y["elapsed_ns"] for y in w)
            rank = math.ceil(.95*len(b))-1
            o[k] = {"returned":len(w),"within_1s":sum(z<=SLO_MS*1_000_000 for z in ns),
                    "by_192":sum(y["physical"]<=192 for y in w),
                    "by_256":sum(y["physical"]<=256 for y in w),
                    "full_mean_ms":mean(ns)/1e6 if len(w)==len(b) else None,
                    "full_mean_paid":mean(y["physical"] for y in w) if len(w)==len(b) else None,
                    "p95_ms":ns[rank]/1e6 if len(ns)>rank else None}
        if arm==H:
            o["provisional_firsts"] = sum(r["route"]=="provisional" for r in b)
            o["already_final_at_first"] = sum(r["route"] in FAST for r in b)
            o["completed_with_marked_revision"] = sum(bool(x["changed_marked_positions"]) for x in b)
            o["completed_with_label_revision"] = sum(bool(x["changed_labels"]) for x in b)
        return o

    def paired(left,right,mask,tag):
        v = []
        contexts = 0
        requests = 0
        unavailable = False
        for r in rows:
            z = [p["arms"] for p in r["pairs"] if mask(p["arms"])]
            if not z:
                continue
            contexts += 1
            requests += len(z)
            a,b = ([u[arm][phase] for u in z] for arm,phase in (left,right))
            if any(x is None for x in a+b):
                unavailable = True
                continue
            v.append((mean(x["elapsed_ns"] for x in a),mean(y["elapsed_ns"] for y in b)))
        if unavailable or not v:
            return {"contexts":contexts,"requests":requests,"ratio":None,"paired_prompt_percentile_95":None}
        n = len(v)
        q = Random(seed(SCHEMA,tag,"bootstrap"))
        def effect(ix):
            return sum(v[i][0] for i in ix)/sum(v[i][1] for i in ix)
        estimate = effect(range(n))
        draws = sorted(effect([q.randrange(n) for _ in v]) for _ in range(4096)) if n>=4 else []
        return {"contexts":contexts,"requests":requests,"ratio":estimate,
                "paired_prompt_percentile_95":[draws[102],draws[3993]] if draws else None}

    totals = {a:describe(a) for a in ARMS}
    any_request = lambda q: True
    repair = lambda q:q[H]["route"]=="provisional"
    contrasts = {
        "hybrid_first_vs_pure_approx_first":paired((H,"first"),(P,"first"),any_request,"first_vs_pure"),
        "hybrid_first_vs_exact_only_first":paired((H,"first"),(X,"first"),any_request,"first_vs_exact"),
        "hybrid_final_vs_exact_only_final":paired((H,"final"),(X,"final"),any_request,"final_vs_exact"),
        "repair_latency_hybrid_first_vs_exact_only_final":paired((H,"first"),(X,"final"),repair,"repair"),
    }
    f,j,r = (contrasts[k] for k in ("hybrid_first_vs_pure_approx_first",
              "hybrid_final_vs_exact_only_final","repair_latency_hybrid_first_vs_exact_only_final"))
    pre,con = None,None
    if h["stage"]=="preflight":
        pre = (not h["mock"] and all(totals[a]["first"]["returned"]==32 for a in ARMS) and
               all(totals[a]["final"]["returned"]==32 for a in (H,X)) and
               (f["ratio"] or math.inf)<=1.10 and (j["ratio"] or math.inf)<=1.10)
    else:
        def below(x,b):
            ci = x["paired_prompt_percentile_95"]
            return ci is not None and ci[1]<b
        con = (not h["mock"] and r["contexts"]>=4 and below(r,.80) and below(f,1.10) and below(j,1.10))
    source_bands = Counter(v["reference_band"] for v in rows if "reference_band" in v)
    membership = {k:source_bands[k] for k in ("wholly_in_band","out_of_band","unresolved")} if source_bands else None
    return {"schema":SCHEMA,"stage":h["stage"],"mock":h["mock"],"inputs":h["inputs"],
            "runtime":h["runtime"],"pins":PINS,"per_arm":totals,"paired_timing":contrasts,
            "matched_final_mark_and_physical_path":True,
            "paired_requests_checked":totals[H]["requests"],"slo_ms_descriptive":SLO_MS,
            "source_contract":TV_SCOPE,"fresh_band_counts_95pct_simultaneous":membership,
            "evaluator_only_physical_rows":sum(source_bands.values())*OPTIONAL_REFERENCE_N,
            "repair_subset_note":"timing only, no conditional target-law claim",
            "preflight_pass":pre,"heldout_service_confirmation_pass":con}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest","panel","out","owner-root","wall-receipt","preflight-dir"):
        ap.add_argument("--"+name,type=Path)
    ap.add_argument("--stage",choices=SPLITS)
    ap.add_argument("--reference",action="store_true",
                    help="predeclare 8192 independent source labels/context in the heldout stage; pass at both stages")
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
    from native_binary_alpha275_hybrid_panel import load
    rows = load(a.manifest,a.panel)
    selected(rows,a.stage)
    inputs = {"hybrid_manifest_sha256":sha(a.manifest.read_bytes()),"hybrid_panel_sha256":sha(a.panel.read_bytes()),
              "holdout_reference_rows_per_context":OPTIONAL_REFERENCE_N if a.reference else 0,
              "anchor_6e_sha256":WALL_SHA}
    if a.validate_only:
        prepare_factories()
        print(json.dumps({"pins":PINS,"inputs":inputs,"stage":a.stage,"native":False},sort_keys=True))
        return
    if not a.out or a.out.exists():
        ap.error("require a fresh --out")
    if a.cpu_mock:
        run(a.out,rows,a.stage,mock_prep,Random,lambda:None,lambda:None,{},inputs,True)
        return
    if not (a.owner_root and a.wall_receipt):
        ap.error("native requires original --owner-root and --wall-receipt")
    recorded = wall_provenance(a.wall_receipt)
    prior = None
    if a.stage=="holdout":
        if not a.preflight_dir:
            ap.error("heldout requires sealed passing native --preflight-dir")
        prior = summary(a.preflight_dir)
        need(prior["preflight_pass"] is True and prior["inputs"]==inputs and prior["pins"]==PINS and
             prior["runtime"]["runtime_id"]==recorded,"unscored native preflight did not admit the request")
    with backend(a) as (prep,gen,sync,check,meta):
        meta = json.loads(pack(meta))
        need(meta["runtime_id"]==recorded and (prior is None or meta==prior["runtime"]),
             "original owner/model/runtime changed")
        run(a.out,rows,a.stage,prep,gen,sync,check,meta,inputs,False)


if __name__=="__main__":
    main()
