#!/usr/bin/env python3
"""New locked CALM-L A/B trial: exact alpha=11/4, 32 ordered marked rows.

Not a launch instruction. Only the paid cap interrupts a factory; cutoffs
abstain, and the one-second SLO is scored afterwards. Independent heldout
source references run after *all* timed requests and never reach a sampler.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from random import Random
import re
from statistics import mean
from time import perf_counter_ns

from native_binary_calm_provider import MICRO, cache_root
from native_binary_provider import put, seed
from native_binary_wall_trial import backend, mock_prep
from sealed_calm_dev_replay import Budget, Ledger
import rational_275_escort_32 as scalar32
import rational_275_prefix_escort_32 as prefix32

SCHEMA = "calm-native-binary-alpha275-ordered32-v1"
SPLIT = {"preflight":"alpha275-unscored-dev", "holdout":"alpha275-fresh-holdout"}
CONTEXTS = {"preflight":4,"holdout":32}
REPS = {"preflight":8,"holdout":12}
ARM = ("prefix_exact_275","scalar_exact_275")
M, CAP, EARLY_PAID, SLO_MS, REF_N = 32,2048,256,1000,16384
OUTER, INNER = (.425,.575),(.43,.57)
MIN_BAND = 8
TABLE_SHA = "b311720abdf7f4c0d13131e400cecd520a345d750d842660d5f536e9ff0d7151"
WALL_SHA = "bdee1b1a0582bc5ad54f49ae4f767153af42ed68dc2980bde9dcd9b23923ecf7"
SCALAR_SOURCE_SHA = "8d3c4b660ef3fbb6a497b69063bc972a9a3c9349e814c030e776a0ed29296691"
PREFIX_SOURCE_SHA = "081076b8bb95b1a873a456f34fe7a4c137894a41087dc99cb711354e7b8ac248"


def sha(x):
    return sha256(x).hexdigest()


def pack(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def need(p,msg):
    if not p:
        raise ValueError(msg)


def hexsha(x):
    return type(x) is str and re.fullmatch(r"[a-f0-9]{64}",x) is not None


def engines():
    need(prefix32.PIN==TABLE_SHA and prefix32.M==scalar32.M==M and
         (scalar32.A,scalar32.B,prefix32.N)==(11,4,256),"mismatched audited escort factory")
    need(sha(Path(scalar32.__file__).read_bytes())==SCALAR_SOURCE_SHA and
         sha(Path(prefix32.__file__).read_bytes())==PREFIX_SOURCE_SHA,
         "actual exact comparator/compiler source differs from registered bytes")
    kernel = prefix32.PrefixExact275()
    def joint(draw,rng):
        stats = {}
        z = kernel.run_marked(draw,lambda x:x[1],rng,stats)
        need(stats["logical"]==draw.used,"compiler and paid FIFO disagree")
        return z,stats["route"]
    def scalar(draw,rng):
        # One disjoint logical segment per exact scalar coin, sharing only
        # unread paid FIFO padding. Return the first seen matching mark
        # from that coin's own segment, not its label or a reused mark.
        results = []
        for _ in range(M):
            first = {}
            def bit():
                mark = draw()
                first.setdefault(mark[1],mark)
                return mark[1]
            v = scalar32.scalar(bit,rng)
            results.append(first[v])
        return tuple(results),"serial"
    return dict(zip(ARM,(joint,scalar)))


def received(burst,rng):
    bits,ties = burst(rng)
    need(len(bits)==MICRO and all(type(b) is int and b in (0,1) for b in bits)
         and type(ties) is int and 0<=ties<=MICRO,"provider returned nonconforming physical micro64")
    return bytes(bits),ties


def trial(provider,latent_rng,algorithm,private_rng,sync,paid_cap=CAP):
    sync()
    t0 = perf_counter_ns()
    tape,count_ties = [],[]
    def supply():
        # No time cutoff, rewards, estimates, retries, or speculative draw.
        bits,ties = received(provider,latent_rng)
        tape.append(bits)
        count_ties.append(ties)
        return bits
    draw = Ledger(supply,paid_cap)
    try:
        word,route = algorithm(draw,private_rng)
        need(len(word)==len({i for i,_ in word})==M and
             all(type(i) is int and type(b) is int and 0<=i<draw.used and
                 tape[i//MICRO][i%MICRO]==b for i,b in word),
             "not 32 distinct original paid marks")
    except Budget:
        word,route = None,"paid_cap"
    sync()
    wall_ns = perf_counter_ns()-t0
    need(draw.paid==MICRO*len(tape),"hidden or unaccounted physical rows")
    # Build audit digests after stopping the service clock. Original rows
    # remain local to this call; no outcome or latent tape is returned.
    h = sha256()
    paid_digests = []
    for block in tape:
        h.update(block)
        paid_digests.append(h.hexdigest())
    return {"wall_ns":wall_ns,"route":route,"physical":draw.paid,"logical":draw.used,
            "ties":count_ties,"paid_prefixes":paid_digests,"final_exact":word is not None,
            "word_sha256":None if word is None else sha(pack(word))}


def check_pair(x,y):
    n = min(len(x["paid_prefixes"]),len(y["paid_prefixes"]))
    need(n>0 and x["paid_prefixes"][:n]==y["paid_prefixes"][:n] and
         x["ties"][:n]==y["ties"][:n],
         "same seed failed to regenerate the same paid chronological source prefix")


def collect_ref(provider,rng):
    b = ties = 0
    for _ in range(REF_N//MICRO):
        row,t = received(provider,rng)
        b += sum(row)
        ties += t
    return b,ties


def strata(k,n=REF_N,m=CONTEXTS["holdout"]):
    need(type(k) is int and 0<=k<=n and n>=1 and m>=1,"invalid independent source reference")
    # Hoeffding simultaneous 95% over the entire frozen prompt family.
    # Small directed slack around doubles makes threshold equality safe.
    r = math.sqrt(math.log(2*m/.05)/(2*n))+1e-12
    a,b = max(0,k/n-r),min(1,k/n+r)
    scope = "in-band" if OUTER[0]<=a<=b<=OUTER[1] else (
        "out-of-band" if b<OUTER[0] or a>OUTER[1] else "unresolved")
    return {"simultaneous_95_interval":[a,b],"band":scope,
            "inner":INNER[0]<=a<=b<=INNER[1]}


def pick_rows(rows,stage):
    need(stage in SPLIT and len(rows)==36 and len({x["id"] for x in rows})==36 and
         len({x["prompt_sha256"] for x in rows})==36,"unexpected frozen prompt list")
    chosen = [x for x in rows if x["split"]==SPLIT[stage]]
    need(len(chosen)==CONTEXTS[stage] and all(re.fullmatch(r"boolq-validation-\d+",x["id"])
         and hexsha(x["prompt_sha256"]) and
         sha(x["prompt"].encode())==x["prompt_sha256"] for x in chosen),"changed frozen cohort")
    return chosen


def wall_provenance(path):
    raw = path.read_bytes()
    need(sha(raw)==WALL_SHA,"fixed actual 6e anchor bytes are required")
    d = json.loads(raw)
    need(not d["mock"] and d["protocol"]["scenario"]=="fresh-holdout" and
         all(x["ontime"]==288 and not x["source_failures"] for x in d["arms"].values()) and
         hexsha(d["runtime_id"]),"6e anchor does not establish actual native source")
    return d["runtime_id"]


def method_order(ctx,rep):
    return ARM[::1 if ((seed(SCHEMA,ctx,"order")&1)^ (rep&1))==0 else -1]


def keys(ctx,rep):
    return seed(SCHEMA,ctx,rep,"paired-independent-refills")


def run(out, rows, stage, prep, gen, sync, check, runtime, inputs, mock):
    need(not (mock and stage=="holdout"),"mock never consumes the new heldout cohort")
    chosen = pick_rows(rows,stage)
    need(not out.exists(),"timing output must be new")
    cards = engines()
    out.mkdir()
    meta = {"schema":SCHEMA,"stage":stage,"mock":mock,"reference_n":0 if stage=="preflight" else REF_N,
            "source":"CALM-L fixed binary pre-argmax A/B, unchanged micro64 provider",
            "code_sha256":sha(Path(__file__).read_bytes()),"compiler_table_sha256":TABLE_SHA,
            "scalar_source_sha256":SCALAR_SOURCE_SHA,"prefix_source_sha256":PREFIX_SOURCE_SHA,
            "runtime":runtime,"inputs":inputs,"alpha":"11/4","outputs":M,"max_paid_rows":CAP,
            "before_or_at_paid_rows":EARLY_PAID,"descriptive_slo_ms":SLO_MS,"reps":REPS[stage],
            "contexts":{z["id"]:z["prompt_sha256"] for z in chosen}}
    put(out/"manifest.json",pack(meta))
    study,ref,prefixes = {},{},{}
    used_keys = set()
    try:
        for row in chosen:
            check()
            i = row["id"]
            sync()
            tp = perf_counter_ns()
            provider,tokens = prep(row["prompt"])
            sync()
            prefill = perf_counter_ns()-tp
            # Exactly one standard warmup burst, common to both methods.
            warmkey=seed(SCHEMA,i,"warmup-unused")
            received(provider,gen(warmkey))
            sync()
            need(warmkey not in used_keys,"duplicate source warmup seed")
            used_keys.add(warmkey)
            prefixes[i] = provider,tokens
            pairs = []
            for j in range(REPS[stage]):
                key = keys(i,j)
                need(key not in used_keys,"duplicate paid source seed")
                used_keys.add(key)
                order = method_order(i,j)
                d = {}
                for a in order:
                    # Re-generate the paid stream on GPU for each arm,
                    # deliberately not replay its bits or seed a shared RNG.
                    d[a] = trial(provider,gen(key),cards[a],
                                 Random(seed(SCHEMA,i,j,a,"private")),sync)
                check_pair(d[ARM[0]],d[ARM[1]])
                pairs.append({"rep":j,"order":order,"arms":d})
            raw = pack({"id":i,"input_sha256":row["prompt_sha256"],"token_sha256":tokens,
                        "prefill_ns":prefill,"warmup_rows":MICRO,"pairs":pairs})
            put(out/(i+".json"),raw)
            study[i] = sha(raw)
        if stage=="holdout":
            # The timings are fully closed before the first p evaluation.
            # Only source counts are retained; not even the output gold
            # label or a sampled probability enters either runtime.
            put(out/"timed-closed.json",pack(study))
            for row in chosen:
                check()
                i = row["id"]
                provider,tokens = prefixes[i]
                e = seed(SCHEMA,i,"disjoint-source-evaluator-post-timing")
                need(e not in used_keys,"overlapping evaluator seed")
                used_keys.add(e)
                count_b,ties = collect_ref(provider,gen(e))
                sync()
                v = pack({"id":i,"token_sha256":tokens,"n":REF_N,"count_B":count_b,"ties":ties,
                          "scope":"source-only, not reused in timed algorithms"})
                put(out/(i+".reference.json"),v)
                ref[i] = sha(v)
        check()
    except BaseException as exc:
        put(out/"failed.json",pack({"schema":SCHEMA,"reason_type":type(exc).__name__,
                                    "closed_timed_contexts":sorted(study),
                                    "closed_references":sorted(ref)}))
        raise
    put(out/"complete.json",pack({"manifest_sha256":sha(pack(meta)),"timed":study,"references":ref}))


def check_trial(em):
    p,l,y=em["physical"],em["logical"],em["final_exact"]
    need(type(p) is type(l) is int and 0<l<=p<=CAP and p%MICRO==0 and
         ((l+MICRO-1)//MICRO)==p//MICRO==len(em["paid_prefixes"])==len(em["ties"]) and
         type(y) is bool and y==hexsha(em["word_sha256"]) and
         (y or (p==CAP and em["route"]=="paid_cap")) and
         type(em["wall_ns"]) is int and em["wall_ns"]>0 and
         all(hexsha(z) for z in em["paid_prefixes"]) and
         all(type(c) is int and 0<=c<=MICRO for c in em["ties"]),"invalid physical or wall receipt")


def summary(path):
    m = (path/"manifest.json").read_bytes()
    h = json.loads(m)
    d = json.loads((path/"complete.json").read_bytes())
    s = h["stage"]
    need(h["schema"]==SCHEMA and s in CONTEXTS and
         h["reps"]==REPS[s] and len(h["contexts"])==CONTEXTS[s] and
         h["scalar_source_sha256"]==SCALAR_SOURCE_SHA and h["prefix_source_sha256"]==PREFIX_SOURCE_SHA and
         h["compiler_table_sha256"]==TABLE_SHA and (h["outputs"],h["alpha"])==(M,"11/4") and
         (h["max_paid_rows"],h["descriptive_slo_ms"],h["before_or_at_paid_rows"])==(CAP,SLO_MS,EARLY_PAID) and
         d["manifest_sha256"]==sha(m) and set(d["timed"])==set(h["contexts"]) and
         not (path/"failed.json").exists(),"unsealed or changed trial")
    if not h["mock"]:
        need(hexsha(h["runtime"]["runtime_id"]) and h["inputs"]["six_e_holdout_receipt_sha256"]==WALL_SHA,
             "native source fingerprint absent")
    if s=="holdout":
        need(h["mock"] is False and h["reference_n"]==REF_N and
             set(d["references"])==set(h["contexts"]) and
             json.loads((path/"timed-closed.json").read_bytes())==d["timed"],
             "incomplete independent heldout evaluation")
    else:
        need(h["reference_n"]==0 and not d["references"] and not (path/"timed-closed.json").exists(),
             "preflight did not isolate the source reference")
    rows = []
    for i,w in sorted(h["contexts"].items()):
        need(type(i) is str and re.fullmatch(r"boolq-validation-\d+",i),"unsafe or unregistered context ID")
        raw = (path/(i+".json")).read_bytes()
        need(sha(raw)==d["timed"][i],"timed context seal changed")
        v = json.loads(raw)
        need(v["id"]==i and v["input_sha256"]==w and hexsha(v["token_sha256"]) and
             v["warmup_rows"]==MICRO and len(v["pairs"])==REPS[s],"wrong timed context")
        for j,q in enumerate(v["pairs"]):
            need(q["rep"]==j and tuple(q["order"])==method_order(i,j) and set(q["arms"])==set(ARM),
                 "altered chronological pairing")
            for x in q["arms"].values():
                check_trial(x)
            check_pair(*(q["arms"][a] for a in ARM))
        v["reference"] = None
        if s=="holdout":
            rb = (path/(i+".reference.json")).read_bytes()
            need(sha(rb)==d["references"][i],"changed independent reference receipt")
            ev = json.loads(rb)
            need(ev["id"]==i and ev["token_sha256"]==v["token_sha256"] and
                ev["n"]==REF_N and type(ev["ties"]) is int and 0<=ev["ties"]<=REF_N,
                 "untethered independent source draws")
            v["reference"] = strata(ev["count_B"])
        rows.append(v)
    return analyze(h,rows)


def analyze(h, rows):
    def early(x):
        return x["final_exact"] and x["physical"]<=EARLY_PAID
    def restrict(x):
        return min(x["wall_ns"]/1e6,SLO_MS) if x["final_exact"] else SLO_MS
    def arm_stats(t):
        done = [x for x in t if x["final_exact"]]
        n = len(t)
        rank = math.ceil(n*.95)-1
        wall = sorted(x["wall_ns"]/1e6 for x in done)
        net = {"requests":n,"completed_exact":len(done),"by_256_paid":sum(map(early,t)),
               "on_time_exact":sum(x["wall_ns"]<=SLO_MS*1_000_000 for x in done),
               "restricted_mean_ms":mean(map(restrict,t)),
               "p95_ms":wall[rank] if rank<len(wall) else None,
               "mean_actual_paid_including_censors":mean(x["physical"] for x in t),
               "routes":dict(sorted(Counter(x["route"] for x in t).items()))}
        net["mean_paid_to_final"] = net["mean_actual_paid_including_censors"] if len(done)==n else None
        net["mean_wall_to_final_ms"] = mean(wall) if len(done)==n else None
        return net
    def readout(rr,label):
        if not rr:
            return {"contexts":0}
        options = {a:arm_stats([v["arms"][a] for r in rr for v in r["pairs"]]) for a in ARM}
        signals = {"paid_ratio":lambda x:x["physical"],"restricted_wall_ratio":restrict,
                   "early_delivery_difference":early}
        n = len(rr)
        c = {}
        rng = Random(seed(SCHEMA,label,"paired-prompt-bootstrap"))
        ix = [[rng.randrange(n) for _ in range(n)] for _ in range(4096)] if n>=4 else []
        for key,func in signals.items():
            u,v = ([mean(func(z["arms"][a]) for z in q["pairs"]) for q in rr] for a in ARM)
            def estimate(ids):
                x,y = sum(u[i] for i in ids),sum(v[i] for i in ids)
                return (x-y)/len(ids) if key=="early_delivery_difference" else x/y
            bs = sorted(map(estimate,ix))
            c[key] = {"value":estimate(range(n)),
                      "paired_prompt_percentile_95":[bs[102],bs[3993]] if bs else None}
        if not all(v["completed_exact"]==v["requests"] for v in options.values()):
            c["paid_ratio"]["note"] = "administratively capped observed billing, not unconditional"
        return {"contexts":n,"per_arm":options,"comparisons_prefix_vs_scalar":c}
    h0 = {"all":readout(rows,"all")}
    op,wa = None,None
    verdict = None
    if h["stage"]=="preflight":
        x,y = (h0["all"]["per_arm"][a] for a in ARM)
        r = h0["all"]["comparisons_prefix_vs_scalar"]["restricted_wall_ratio"]["value"]
        verdict = (not h["mock"] and x["completed_exact"]==y["completed_exact"]==32 and
                   x["by_256_paid"]>=y["by_256_paid"]+4 and r<=1.10)
    else:
        for key in ("in-band","out-of-band","unresolved"):
            h0[key]=readout([r for r in rows if r["reference"]["band"]==key],key)
        h0["inner"] = readout([r for r in rows if r["reference"]["inner"]],"inner")
        q = h0["in-band"]
        if q["contexts"]>=MIN_BAND:
            c = q["comparisons_prefix_vs_scalar"]
            completed = all(x["completed_exact"]==x["requests"] for x in q["per_arm"].values())
            op = completed and c["paid_ratio"]["paired_prompt_percentile_95"][1]<1
            wa = completed and c["restricted_wall_ratio"]["paired_prompt_percentile_95"][1]<1
    return {"schema":SCHEMA,"stage":h["stage"],"mock":h["mock"],"runtime":h["runtime"],
            "inputs":h["inputs"],"compiler_table_sha256":TABLE_SHA,
            "preflight_pass":verdict,"scored_paid_confirmed_in_band":op,
            "scored_wall_confirmed_in_band":wa,"min_band_n":MIN_BAND,
            "source_uncertainty":"separate simultaneous 95% Hoeffding, not joint with trial intervals",
            "scope_reports":h0}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest","panel","out","owner-root","wall-receipt","preflight-dir"):
        ap.add_argument("--"+name,type=Path)
    ap.add_argument("--stage",choices=SPLIT)
    ap.add_argument("--hub-cache",type=Path,default=cache_root())
    ap.add_argument("--vendor-cache",type=Path,
                    default=Path(os.environ.get("A2_CALM_SOURCE_CACHE","/content/a2-pinned-calm")))
    x = ap.add_mutually_exclusive_group(required=True)
    for name in ("validate-only","cpu-mock","native"):
        x.add_argument("--"+name,action="store_true")
    x.add_argument("--summary",type=Path)
    a = ap.parse_args()
    if a.summary:
        print(json.dumps(summary(a.summary),indent=2,sort_keys=True))
        return
    if not (a.stage and a.manifest and a.panel):
        ap.error("require --stage --manifest --panel")
    from native_binary_alpha275_panel import load
    rows = load(a.manifest,a.panel)
    pick_rows(rows,a.stage)
    inputs = {"alpha275_manifest_sha256":sha(a.manifest.read_bytes()),
              "alpha275_panel_sha256":sha(a.panel.read_bytes()),
              "six_e_holdout_receipt_sha256":WALL_SHA}
    if a.validate_only:
        engines()
        print(json.dumps({"inputs":inputs,"stage":a.stage,"contexts":CONTEXTS[a.stage],
                          "compiler_table_sha256":TABLE_SHA,"native":False},sort_keys=True))
        return
    if not a.out or a.out.exists():
        ap.error("require a fresh --out")
    if a.cpu_mock:
        run(a.out,rows,a.stage,mock_prep,Random,lambda:None,lambda:None,{},inputs,True)
        return
    if not (a.owner_root and a.wall_receipt):
        ap.error("native requires original --owner-root and --wall-receipt")
    ident = wall_provenance(a.wall_receipt)
    prior = None
    if a.stage=="holdout":
        if not a.preflight_dir:
            ap.error("heldout model scoring requires the sealed unscored native --preflight-dir")
        prior = summary(a.preflight_dir)
        need(prior["preflight_pass"] is True and prior["inputs"]==inputs and
             prior["runtime"]["runtime_id"]==ident and prior["compiler_table_sha256"]==TABLE_SHA,
             "native preflight did not admit this frozen study")
    with backend(a) as (prep,gen,sync,check,meta):
        # Tuple fields from the live backend are lists in the on-disk seal.
        meta = json.loads(pack(meta))
        need(meta["runtime_id"]==ident and (prior is None or prior["runtime"]==meta),
             "different runtime/device/model than the sealed native preflight")
        run(a.out,rows,a.stage,prep,gen,sync,check,meta,inputs,False)


if __name__ == "__main__":
    main()
