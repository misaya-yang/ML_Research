#!/usr/bin/env python3
"""Matched live opaque-output latency probe. This file is NOT a launch order."""
import argparse
import hashlib
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
from random import Random
from statistics import mean
import subprocess
import sys
from time import perf_counter_ns

from native_binary_wall_panel import load as load_wall
from native_binary_calm_provider import (MICRO,cache_root,from_backend,
                                        native_prepare,validate_cache)
from native_binary_provider import mask_ids,put,seed,sha
from sealed_calm_dev_replay import Ledger,Budget,engines as basic,statesha

PANEL="2317ce85a21d74b0c24cb3eee47bf7e6f50aff6527626ce7770a3b969e2f1200"
ROOT="calm-native-actual-latency-v1"
PREFERRED=("global_exact","edge_exact","mendo_exact","broad_approx320")
# Native runs require the executable global table to be named and pinned HERE
# before release. Until then, validate-only and CPU mock work, native cannot run.
GLOBAL_TABLE_SHA="2ded71657d3c8569f7f303dde8b946ec81732401299a81b658bdef9bcc74b077"
GLOBAL_MODULE="oral_binary_global_joint_runtime"
APPROX_TABLE_SHA="c8e2700172eb1f68a35062f036fd159e76bb2c051c0ce7be3a7e0053d2ffebab"

class Deadline(Exception):
    pass

class SourceError(Exception):
    pass

def plan(profile):
    doc=json.loads(profile.read_bytes())
    if set(doc)!={"scenario","reps","hard_physical_cap","deadline_ms","global_table_sha256","profile_state"}:
        raise ValueError("unexpected trial profile fields")
    if doc["scenario"] not in ("development-unscored","fresh-holdout"):
        raise ValueError("bad study scenario")
    if doc["reps"] not in (4,12) or doc["hard_physical_cap"] not in (1024,2048):
        raise ValueError("registered profile expects 4/12 repeats and 1024/2048 paid rows")
    if doc["scenario"]=="fresh-holdout" and doc["reps"]!=12:
        raise ValueError("holdout repeats cannot be trimmed")
    if type(doc["deadline_ms"]) is not int or not 100<=doc["deadline_ms"]<=4000:
        raise ValueError("recorded administrative time threshold outside registered design")
    return doc

def engines(mock):
    engines=basic()
    mod=__import__(GLOBAL_MODULE)
    if mod.PIN!=GLOBAL_TABLE_SHA:
        raise RuntimeError("global exact certificate differs from benchmark")
    obj=mod.GlobalJointExact()
    def run(draw,rng):
        counters={}
        y=obj.run_marked(draw,lambda t:t[1],rng,counters)
        return y,counters["route"]
    from native_binary_320_skew_certificate import sampler_marked,ROW_SHA
    if ROW_SHA!=APPROX_TABLE_SHA:
        raise RuntimeError("positive-TV control differs from frozen certified table")
    approximation=sampler_marked(lambda t:t[1])
    engines["global_exact"]=run
    engines["broad_approx320"]=lambda draw,rng:(approximation(draw,rng),"approximate")
    return {k:engines[k] for k in PREFERRED}

@contextmanager
def backend(a):
    """Reuse the same public mask/cache/model/geometry on the authorized owner."""
    from simple_joint_gate.oral_gpu_capacity import lease
    b=from_backend()
    src,snap,revs=validate_cache(a.hub_cache,a.vendor_cache,b)
    with lease(a.owner_root) as device_check:
        os.environ["HF_HUB_OFFLINE"]="1"
        os.environ["TRANSFORMERS_OFFLINE"]="1"
        import torch
        import transformers
        import huggingface_hub.constants as hc
        if (not hc.HF_HUB_OFFLINE or not torch.cuda.is_available()
                or not torch.cuda.is_bf16_supported() or transformers.__version__!="4.43.0"):
            raise RuntimeError("requires the already installed, pinned offline CUDA source")
        device_check()
        if torch.cuda.mem_get_info()[0]<6*2**30:
            raise RuntimeError("insufficient device memory")
        sys.path.insert(0,str(src))
        from models.configuration_calm import CALMConfig
        from models.modeling_energy import EnergyTransformer
        model=str(snap[b.MODEL_NAMES["L"]])
        tok=transformers.AutoTokenizer.from_pretrained(model,local_files_only=True)
        if tok.pad_token is None:
            tok.add_special_tokens({"pad_token":"<|pad|>"})
        ids=mask_ids(tok)
        if ids!=(32,33):
            raise RuntimeError("changes CALM's pinned action law")
        cfg=CALMConfig.from_pretrained(model,local_files_only=True)
        cfg.ae_path=str(snap[b.AE])
        cfg.vocab_size=len(tok)
        cfg._attn_implementation="sdpa"
        net=EnergyTransformer.from_pretrained(model,config=cfg,local_files_only=True,
                                             torch_dtype=torch.bfloat16).to("cuda").eval()
        net.ae_model.to(device="cuda",dtype=torch.bfloat16).eval()
        prep,gen=native_prepare(net,tok,ids,torch)
        torch.cuda.synchronize()
        device_check()
        driver,uuid=subprocess.check_output(["nvidia-smi","--query-gpu=driver_version,uuid","--format=csv,noheader","-i","0"],
                                            text=True,timeout=10).strip().split(", ")
        boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        meta={"warm_checkpoint_revisions":revs,"source_vendor_rev":b.CODE_REV,
              "semantic_action_ids":ids,"gpu_uuid":uuid,"runtime_id":sha((boot+"|"+uuid).encode()),
              "version":{"pytorch":torch.__version__,"transformers":transformers.__version__,"driver":driver}}
        yield prep,gen,torch.cuda.synchronize,device_check,meta


def mock_prep(prompt):
    p=(int(state_sha(prompt)[:8],16)%321+221)/1000
    def burst(rng):
        return [int(rng.random()<p) for _ in range(MICRO)],0
    return burst,state_sha(prompt)

def state_sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def run_request(source, arm, private, sync, ms, paid_cap):
    counts=0; launched=0
    sync()
    t0=perf_counter_ns()
    cstop=t0+ms*1_000_000
    def supply():
        nonlocal counts,launched
        if perf_counter_ns()>=cstop:
            raise Deadline
        launched+=MICRO
        try:
            bits,ties=source()
        except Exception as e:
            raise SourceError(type(e).__name__) from e
        if (type(ties) is not int or not 0<=ties<=MICRO
                or len(bits)!=MICRO or any(type(b) is not int or b not in (0,1) for b in bits)):
            raise SourceError("invalid-full-burst")
        counts+=ties
        return bits
    ticket=Ledger(supply,paid_cap)
    route=None
    try:
        y,route=arm(ticket,private)
        ix=[i for i,b in y]
        if (len(y)!=128 or len(set(ix))!=128 or not all(0<=i<ticket.used for i in ix)
                 or any(type(b) is not int or b not in (0,1) for i,b in y)):
            raise RuntimeError("invalid request result or provenance")
    except Budget:
        route="physical_cap"
    except Deadline:
        route="elapsed_cap"
    except SourceError as e:
        route="source_failure:"+str(e)
    sync()
    elapsed=(perf_counter_ns()-t0)/1_000_000
    complete=route not in ("elapsed_cap","physical_cap") and not route.startswith("source_failure:")
    deliver=complete and elapsed<=ms
    return {"ontime":deliver,"completed_word":complete,
            "route":route,"physical_rows":max(launched,ticket.paid),"logical_rows":ticket.used,
            "ties_billed":counts,"elapsed_ms":elapsed,"restricted_ms":elapsed if deliver else ms}


def run_plan(args,cfg,rows,prep,gen,sync,check,meta,mock):
    cards=engines(mock)
    if args.out.exists():
        raise ValueError("use a fresh output directory, never silently resume a timing trial")
    args.out.mkdir(parents=True)
    raw=(json.dumps({"spec":cfg,"profile_sha256":sha(args.profile.read_bytes()),"source_manifest_sha256":PANEL,
                     "warm_source":meta,"arms":PREFERRED,"scope":"single request, warm prefix, same micro64 FIFO",
                     "code_sha256":sha(Path(__file__).read_bytes()),"mock":mock,
                     "exact_table_sha256":GLOBAL_TABLE_SHA,"approximate_table_sha256":APPROX_TABLE_SHA},
                    sort_keys=True,indent=2)+"\n").encode()
    put(args.out/"manifest.json",raw)
    selected=[r for r in rows if r["split"]==("timing-heldout" if cfg["scenario"]=="fresh-holdout"
                                                else "timing-unscored-dev")]
    done={}
    for item in selected:
        check()
        sync()
        t0=perf_counter_ns()
        generate,token_hash=prep(item["prompt"])
        sync()
        prefix_ms=(perf_counter_ns()-t0)/1e6
        # Fixed unmeasured same-shape warmup, excluded from all service counts.
        generate(gen(seed(ROOT,item["id"],"unscored-preflight")))
        sync()
        req=[]
        order=list(cards)
        Random(seed(ROOT,item["id"],"arm-order")).shuffle(order)
        for j in range(cfg["reps"]):
            shift=j%len(order)
            this=[*order[shift:],*order[:shift]]
            if (j//len(order))%2:
                this.reverse()
            latent=seed(ROOT,item["id"],j,"paired-latent-physically-regenerated")
            block={}
            for ar in this:
                latent_rng=gen(latent)
                pri=Random(seed(ROOT,item["id"],j,ar,"private"))
                block[ar]=run_request(lambda:generate(latent_rng),cards[ar],pri,sync,
                                      cfg["deadline_ms"],cfg["hard_physical_cap"])
            req.append({"order":this,"arms":block})
        doc={"context_id":item["id"],"prompt_sha256":item["prompt_sha256"],"tokenized_prefix_sha256":token_hash,
             "warm_prefill_ms":prefix_ms,"trials":req}
        v=(json.dumps(doc,sort_keys=True)+"\n").encode()
        put(args.out/(item["id"]+".json"),v)
        done[item["id"]]=sha(v)
    put(args.out/"complete.json",(json.dumps(done,sort_keys=True)+"\n").encode())


def summarize(path):
    m=json.loads((path/"manifest.json").read_bytes())
    plan=m["spec"]
    seal=json.loads((path/"complete.json").read_bytes())
    expected=4 if plan["scenario"]=="development-unscored" else 24
    assert len(seal)==expected
    per=[]
    for id,h in sorted(seal.items()):
        b=(path/(id+".json")).read_bytes()
        if sha(b)!=h:
            raise ValueError("timing seal mismatch")
        row=json.loads(b)
        assert row["context_id"]==id and len(row["trials"])==plan["reps"]
        per.append(row)
    arms={}
    for a in m["arms"]:
        z=[j["arms"][a] for p in per for j in p["trials"]]
        n=len(z)
        for x in z:
            assert 0<=x["logical_rows"]<=x["physical_rows"]<=plan["hard_physical_cap"]
            assert x["physical_rows"]%64==0
            if not x["ontime"]:
                assert x["restricted_ms"]==plan["deadline_ms"]
        wall=sorted(x["restricted_ms"] for x in z)
        arms[a]={"requests":n,"ontime":sum(x["ontime"] for x in z),
                 "restricted_mean_ms":mean(wall),
                 "capped_p95_ms":wall[math.ceil(.95*n)-1],
                 "physical_mean_at_cap":mean(x["physical_rows"] for x in z),
                 "source_failures":sum(x["route"].startswith("source_failure:") for x in z),
                 "full_completion_physical_mean":None if not all(x["completed_word"] for x in z)
                    else mean(x["physical_rows"] for x in z)}
    comparisons={}
    rng=Random(seed(ROOT,"context-cluster-bootstrap"))
    n=len(per)
    ix=[[rng.randrange(n) for _ in per] for j in range(4096)]
    for other in ("edge_exact","mendo_exact"):
        x=[mean(j["arms"]["global_exact"]["restricted_ms"] for j in p["trials"]) for p in per]
        y=[mean(j["arms"][other]["restricted_ms"] for j in p["trials"]) for p in per]
        dist=sorted(mean(x[i] for i in a)/mean(y[i] for i in a) for a in ix)
        comparisons[other]={"restricted_time_ratio":mean(x)/mean(y),
                            "cluster_percentile_95":[dist[102],dist[3993]]}
    admission=None
    if plan["scenario"]=="development-unscored":
        admission=(not m["mock"] and all(r["source_failures"]==0 for r in arms.values())
           and all(arms[a]["ontime"]>=15 for a in ("global_exact","edge_exact","mendo_exact"))
           and arms["broad_approx320"]["ontime"]==16
           and comparisons["mendo_exact"]["restricted_time_ratio"]<=.90
           and comparisons["edge_exact"]["restricted_time_ratio"]<=.98)
    return {"mock":m["mock"],"protocol":plan,"scope":m["scope"],"contexts":n,"arms":arms,
            "exact_comparisons":comparisons,"native_preflight_pass":admission,
            "runtime_id":m["warm_source"].get("runtime_id"),
            "exact_table_sha256":m["exact_table_sha256"],
            "approximate_table_sha256":m["approximate_table_sha256"]}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest",type=Path)
    ap.add_argument("--panel",type=Path)
    ap.add_argument("--profile",type=Path)
    ap.add_argument("--out",type=Path)
    ap.add_argument("--owner-root",type=Path)
    ap.add_argument("--preflight-dir",type=Path)
    ap.add_argument("--hub-cache",type=Path,default=cache_root())
    ap.add_argument("--vendor-cache",type=Path,
                    default=Path(os.environ.get("A2_CALM_SOURCE_CACHE","/content/a2-pinned-calm")))
    op=ap.add_mutually_exclusive_group(required=True)
    op.add_argument("--validate-only",action="store_true")
    op.add_argument("--cpu-mock",action="store_true")
    op.add_argument("--native",action="store_true")
    op.add_argument("--summary",type=Path)
    a=ap.parse_args()
    if a.summary is not None:
        print(json.dumps(summarize(a.summary),sort_keys=True,indent=2))
    else:
        cfg=plan(a.profile)
        rows=load_wall(a.manifest,a.panel,PANEL)
        if a.validate_only:
            print(json.dumps({"cold_cuda":False,"panel_sha256":PANEL,
                  "profile_sha256":sha(a.profile.read_bytes()),"registered_rows":len(rows),
                  "global_native_pin_present":bool(GLOBAL_TABLE_SHA)},sort_keys=True))
        elif a.cpu_mock:
            if cfg["scenario"]!="development-unscored":
                ap.error("mock cannot generate untouched holdout records")
            run_plan(a,cfg,rows,mock_prep,Random,lambda:None,lambda:None,{},True)
        elif not a.owner_root or cfg["profile_state"]!="authorized-queue-slot" or not GLOBAL_TABLE_SHA or cfg["global_table_sha256"]!=GLOBAL_TABLE_SHA:
            ap.error("not an approved pinned native profile")
        else:
            previous=None
            if cfg["scenario"]=="fresh-holdout":
                if a.preflight_dir is None:
                    ap.error("heldout requires the sealed passing unscored trial")
                previous=summarize(a.preflight_dir)
                if (previous["native_preflight_pass"] is not True
                    or previous["exact_table_sha256"]!=GLOBAL_TABLE_SHA
                    or previous["approximate_table_sha256"]!=APPROX_TABLE_SHA
                    or previous["protocol"]["deadline_ms"]!=cfg["deadline_ms"]
                    or previous["protocol"]["hard_physical_cap"]!=cfg["hard_physical_cap"]):
                    ap.error("unscored paper admission rule did not pass")
            with backend(a) as (prep,gen,sync,check,meta):
                if previous is not None and previous["runtime_id"]!=meta["runtime_id"]:
                    raise RuntimeError("timing holdout must use the same recorded runtime/device")
                run_plan(a,cfg,rows,prep,gen,sync,check,meta,False)
