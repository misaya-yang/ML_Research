"""Resume only Q's two digit-tree readouts, one cached context and one branch at a time."""

import argparse
import csv
import ctypes
import fcntl
import gc
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys
import threading
import time


ROOT=Path(__file__).resolve().parents[4]
OUT=ROOT/"results/pro_screen/a1_answers/drafts"
CHECKS=OUT/"q_checkpoints_prefill"
LOCAL=ROOT/"results/local_runs/pro-a1-answers/drafts"
PARENT=Path(__file__).resolve().parents[1]
GIB=1024**3
RESERVE=6*GIB
ALLOCATOR_LIMIT=1408*1024**2
PROCESS_LIMIT=2*GIB
PREFILL_CHUNK=64
REPLAY_TAIL=32
DUTY=0.10


def write_json(path, obj):
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(obj,separators=(",",":"),allow_nan=False)+"\n")
    tmp.replace(path)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def gzrows(path):
    with gzip.open(path,"rt") as f:
        return [json.loads(line) for line in f]


class UsageV4(ctypes.Structure):
    # Darwin <sys/resource.h>, rusage_info_v4 prefix and padding through the last member.
    _fields_=[("uuid",ctypes.c_ubyte*16)]+[(key,ctypes.c_uint64) for key in (
        "user system package_wakes interrupts pageins wired resident physical start exit "
        "child_user child_system child_wakes child_interrupts child_pageins child_elapsed "
        "disk_read disk_write qos_default qos_maintenance qos_background qos_utility qos_legacy "
        "qos_user_initiated qos_interactive billed serviced logical_writes physical_peak instructions "
        "cycles billed_energy serviced_energy interval_peak runnable").split()]


LIBPROC=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
LIBPROC.proc_pid_rusage.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_void_p]


def resources():
    u=UsageV4()
    if LIBPROC.proc_pid_rusage(os.getpid(),4,ctypes.byref(u))!=0:
        raise OSError(ctypes.get_errno(),"proc_pid_rusage")
    pressure=int(subprocess.check_output(["/usr/sbin/sysctl","-n","kern.memorystatus_vm_pressure_level"],text=True))
    vm=subprocess.check_output(["/usr/bin/vm_stat"],text=True)
    page=int(re.search(r"page size of (\d+) bytes",vm)[1])
    counts=[int(re.search(rf"^Pages {key}:\s*(\d+)\.",vm,re.M)[1]) for key in ("free","inactive")]
    return {"pressure_level":pressure,"free_plus_inactive_bytes":page*sum(counts),
            "resident_bytes":u.resident,"physical_bytes":u.physical,"lifetime_peak_physical_bytes":u.physical_peak,
            "peak_rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}


class Guard:
    def __init__(self):
        self.stop=threading.Event()
        self.lowest=None
        self.last=None

    def check(self, start=False):
        r=resources()
        self.last=r
        self.lowest=min(self.lowest if self.lowest is not None else r["free_plus_inactive_bytes"],r["free_plus_inactive_bytes"])
        floor=RESERVE+(ALLOCATOR_LIMIT if start else 0)
        if r["pressure_level"]>1 or r["free_plus_inactive_bytes"]<floor or r["lifetime_peak_physical_bytes"]>PROCESS_LIMIT:
            raise RuntimeError("Resource boundary "+json.dumps(r))
        return r

    def watch(self):
        while not self.stop.wait(.8):
            try:
                self.check()
            except Exception as exc:
                write_json(CHECKS/f"resource_stop_{os.getpid()}.json",{"reason":str(exc),"last":self.last})
                print(str(exc),file=sys.stderr,flush=True)
                os._exit(75)


class DutyCycle:
    def __init__(self, mx,guard):
        self.mx=mx
        self.guard=guard
        self.active=0.
        self.rest=0.
        self.max_burst=0.

    def run(self, fn):
        t=time.monotonic()
        out=fn()
        self.mx.synchronize()
        spent=time.monotonic()-t
        self.active+=spent
        self.max_burst=max(self.max_burst,spent)
        if self.mx.get_peak_memory()>ALLOCATOR_LIMIT:
            raise RuntimeError(f"MLX allocation budget exceeded: {self.mx.get_peak_memory()}")
        sleep=spent*(1/DUTY-1)
        self.guard.stop.wait(sleep)
        self.rest+=sleep
        return out


def prefix(tok,user,base,np):
    rendered=tok.apply_chat_template([{"role":"user","content":user}],tokenize=False,
                                     add_generation_prompt=True,enable_thinking=False)
    ids=tok.encode(rendered,add_special_tokens=False)
    return ids,{"prompt_sha256":base.hash_text(rendered),"prompt_tokens":len(ids),
                "prompt_ids_sha256":hashlib.sha256(np.asarray(ids,dtype="<i4").tobytes()).hexdigest()}


def prompt_rows(tok,alias,parent,spec,docs,questions,drafts,base,np):
    out={}
    for i,doc in enumerate(docs):
        q=questions[doc["title"]]
        assert base.hash_text(q)==doc["problem_sha256"]
        dr=drafts[i]
        assert dr["unique_id"]==doc["title"] and base.hash_text(dr["draft"])==dr["draft_sha256"]
        combined=spec["problem_and_draft"].format(problem=q,draft=dr["draft"])
        for arm,user in (("direct",parent["prompt"].format(problem=q)),
                         ("draft",spec["final_user_template"].format(problem=combined))):
            out[(i,arm)]=prefix(tok,user,base,np)
    if alias=="p":
        for arm in ("direct","draft"):
            refs=gzrows(OUT/f"{arm}_laws_p.jsonl.gz")
            assert len(refs)==len(docs)
            for i,r in enumerate(refs):
                assert all(r[k]==v for k,v in out[(i,arm)][1].items())
    return out


def digit_tree(model,mx,np,ids,digits,clock,make_cache,trim,softmax):
    cache=make_cache(model)
    digit_idx=mx.array(digits)
    def forward(tokens,project):
        hidden=model.model(mx.array([tokens]),cache=cache)
        tensors=[arr for c in cache for arr in (c.keys,c.values)]
        if project:
            # Reproduce the reference tied-head GEMM's twenty rows. Only the two
            # final hidden states are broadcast. The decoder batch remains one.
            head_input=mx.broadcast_to(hidden[:,-2:,:],(10,2,hidden.shape[-1]))
            l=model.model.embed_tokens.as_linear(head_input)[0][:,digit_idx]
            mx.eval(l,*tensors)
            return np.array(l.astype(mx.float32))
        mx.eval(*tensors)
    shared=len(ids)-REPLAY_TAIL if len(ids)>=2*REPLAY_TAIL else 0
    if shared:
        groups=(shared+PREFILL_CHUNK-1)//PREFILL_CHUNK
        for i in range(groups):
            group=ids[i*shared//groups:(i+1)*shared//groups]
            clock.run(lambda: forward(group,False))
    assert all(c.offset==shared for c in cache)
    conditional=[]
    first=None
    for digit in digits:
        branch=ids[shared:]+[digit]
        pair=clock.run(lambda: forward(branch,True))
        if first is None: first=pair[0]
        if not np.array_equal(first,pair[0]):
            raise ArithmeticError("Tens logits changed with the later units branch")
        if trim(cache,len(branch))!=len(branch) or any(c.offset!=shared for c in cache):
            raise ArithmeticError("KV branch failed to return to the original causal prefix")
        conditional.append(pair[1])
    second=np.stack(conditional)
    p1,p2=softmax(first),softmax(second)
    law=(p1[:,None]*p2).reshape(100)
    error=float(max(abs(law.sum()-1),abs(p1.sum()-1),np.abs(p2.sum(1)-1).max()))
    if not np.all(np.isfinite(law)&(law>0)) or error>2e-14:
        raise ArithmeticError("Invalid complete-answer law")
    return {"tens_logits":first.tolist(),"units_logits_by_tens":second.tolist(),"complete_answer_weights":law.tolist(),
            "minimum_probability":float(law.min()),"max_sum_error":error,"prefix_kv_rollbacks_checked":10,
            "causal_prefix_max_logit_difference":0.0,"shared_prefix_tokens":shared,"replayed_tail_tokens":len(ids)-shared}


def finish_laws(docs,np):
    laws={}
    for arm in ("direct","draft"):
        qs=[json.loads((CHECKS/f"{i:03d}_{arm}.json").read_text()) for i in range(len(docs))]
        ps=gzrows(OUT/f"{arm}_laws_p.jsonl.gz")
        with (OUT/f"{arm}_laws_q.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(fileobj=raw,mode="wb",mtime=0) as f:
                for row in qs:
                    f.write((json.dumps(row,separators=(",",":"))+"\n").encode())
        assert [r["unique_id"] for r in ps]==[r["unique_id"] for r in qs]==[d["title"] for d in docs]
        p,q=(np.array([r["complete_answer_weights"] for r in rows]) for rows in (ps,qs))
        t=p*q; t=t/t.sum(1,keepdims=True)
        laws[arm]={"p":p,"q":q,"target":t}
    labels=np.array([int(d["observed_answer"]) for d in docs])
    ix=np.random.default_rng(720119).integers(len(docs),size=(10000,len(docs)))
    results={}
    for name in ("p","q","target"):
        results[name]={}
        vals={}
        for arm in ("direct","draft"):
            law=laws[arm][name]
            correct=law.argmax(1)==labels
            gold=law[np.arange(len(labels)),labels]
            vals[arm]=(correct.astype(float),gold)
            results[name][arm]={"correct":int(correct.sum()),"n":len(labels),"mean_gold_probability":float(gold.mean()),
                               "mean_nll":float(-np.log(gold).mean())}
        for j,metric in enumerate(("correct","gold")):
            diff=vals["draft"][j]-vals["direct"][j]
            results[name][metric+"_difference"]={"mean":float(diff.mean()),"paired_question_ci95":np.quantile(diff[ix].mean(1),[.025,.975]).tolist(),
                                                "increases":int((diff>0).sum()),"decreases":int((diff<0).sum())}
    write_json(OUT/"matched_gold_comparisons.json",{"questions":len(labels),"by_source":results,
               "bootstrap":"10,000 paired question resamples; seed 720119.","sampler_outputs":0})


def main(limit):
    os.setpriority(os.PRIO_PROCESS,0,max(15,os.getpriority(os.PRIO_PROCESS,0)))
    for key in ("HF_HUB_OFFLINE","TRANSFORMERS_OFFLINE","HF_HUB_DISABLE_TELEMETRY","OMP_NUM_THREADS",
                "OPENBLAS_NUM_THREADS","VECLIB_MAXIMUM_THREADS","MKL_NUM_THREADS"):
        os.environ[key]="1"
    os.environ["TOKENIZERS_PARALLELISM"]="false"
    os.environ["USE_TORCH"]="0"
    CHECKS.mkdir(exist_ok=True)
    lock=(CHECKS/"worker.lock").open("a")
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    guard=Guard()
    initial=guard.check(start=True)
    print("preflight",json.dumps(initial),flush=True)
    watcher=threading.Thread(target=guard.watch,daemon=True)
    watcher.start()
    import mlx.core as mx
    mx.set_cache_limit(0)
    mx.set_memory_limit(ALLOCATOR_LIMIT)
    import numpy as np
    from mlx_lm.utils import load_model
    from mlx_lm.models.cache import make_prompt_cache, trim_prompt_cache
    from transformers import AutoTokenizer
    sys.path.insert(0,str(PARENT))
    import prepare as base
    parent=json.loads(base.SPEC.read_text()); spec=json.loads(Path(__file__).with_name("protocol.json").read_text())
    panel=json.loads((OUT/"panel_lock.json").read_text()); drlock=json.loads((OUT/"draft_lock.json").read_text())
    assert digest(base.SPEC)==spec["parent_protocol_sha256"] and digest(OUT/"documents.csv")==panel["documents_sha256"]==drlock["documents_sha256"]
    assert digest(Path(__file__).with_name("protocol.json"))==drlock["protocol_sha256"]==panel["protocol_sha256"]
    docs=list(csv.DictReader((OUT/"documents.csv").read_text().splitlines()))
    questions={r["unique_id"]:r["problem"] for r in base.source(parent)}
    assert len(docs)==64
    for alias in ("p","q"):
        meta=parent["models"][alias]; path=base.MODELS/meta["cache"]
        file=OUT/f"greedy_drafts_{alias}.jsonl.gz"
        assert digest(file)==drlock["draft_sha256"][alias] and digest(path/"tokenizer.json")==meta["tokenizer_sha256"]
        tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
        inputs=prompt_rows(tok,alias,parent,spec,docs,questions,gzrows(file),base,np)
        if alias=="p":
            del tok,inputs
            gc.collect()
    digits=base.digit_ids(tok)
    old_docs=list(csv.DictReader((base.OUT/"documents.csv").read_text().splitlines()))
    old_laws=gzrows(base.OUT/"full_answer_laws.jsonl.gz")
    for i,r in enumerate(old_laws):
        old_ids,pinfo=prefix(tok,parent["prompt"].format(problem=questions[old_docs[i]["title"]]),base,np)
        assert all(r["q"][k]==v for k,v in pinfo.items())
        if i==0: pilot_ids,reference=old_ids,r["q"]
    assert len(old_laws)==64 and digest(path/"model.safetensors")==meta["weight_sha256"]
    signature={"code_sha256":digest(Path(__file__)),"panel_sha256":panel["documents_sha256"],"model_sha256":meta["weight_sha256"],
               "draft_lock_sha256":digest(OUT/"draft_lock.json"),"batch":1,"prefill_chunk":PREFILL_CHUNK,"replay_tail":REPLAY_TAIL}
    sig=CHECKS/"signature.json"
    if sig.exists() and json.loads(sig.read_text())!=signature:
        raise RuntimeError("Resume signature changed")
    if not sig.exists(): write_json(sig,signature)
    remaining=[i for i in range(len(docs)) if any(not (CHECKS/f"{i:03d}_{a}.json").is_file() for a in ("direct","draft"))]
    clock=DutyCycle(mx,guard)
    start=time.monotonic()
    completed=0
    if remaining:
        guard.check(start=True)
        def load_one():
            model,_=load_model(path,lazy=True); model.eval()
            return model
        model=clock.run(load_one)
        valid=CHECKS/"prefix_validation.json"
        if not valid.exists():
            row=digit_tree(model,mx,np,pilot_ids,digits,clock,make_prompt_cache,trim_prompt_cache,base.softmax)
            a,b=(np.array(r["complete_answer_weights"]) for r in (row,reference))
            maxdiff=max(float(np.abs(np.array(row[k])-np.array(reference[k])).max()) for k in ("tens_logits","units_logits_by_tens"))
            tv=float(np.abs(a-b).sum()/2)
            verdict={"first_panel_q_prompts_exact":64,"second_panel_p_direct_and_draft_prompts_exact":128,
                     "reference_doc":old_docs[0]["title"],"max_digit_logit_difference":maxdiff,"joint_tv":tv,
                     "same_argmax":bool(a.argmax()==b.argmax()),"max_allowed_tv":.02,"max_allowed_absolute_logit_difference":.5,
                     "within_reference_tolerance":bool(tv<=.02 and maxdiff<=.5 and a.argmax()==b.argmax()),
                     "mlx_peak_bytes":mx.get_peak_memory(),"resources":guard.check(),
                     "protocol":"New batch-one, 32-token-tail Qwen3 graph, identical for the paired direct and fixed-draft readouts."}
            write_json(valid,verdict)
        for i in remaining[:limit]:
            for arm in ("direct","draft"):
                output=CHECKS/f"{i:03d}_{arm}.json"
                if output.exists(): continue
                tokens,info=inputs[i,arm]
                row=digit_tree(model,mx,np,tokens,digits,clock,make_prompt_cache,trim_prompt_cache,base.softmax)
                write_json(output,{"doc":i,"unique_id":docs[i]["title"],**info,**row})
            completed+=1
            print("completed",i+1,"resources",json.dumps(guard.check()),"mlx_peak",mx.get_peak_memory(),flush=True)
        del model
        gc.collect(); mx.clear_cache()
    if all((CHECKS/f"{i:03d}_{arm}.json").is_file() for i in range(len(docs)) for arm in ("direct","draft")):
        finish_laws(docs,np)
    latest=guard.check()
    receipt={"pid":os.getpid(),"nice":os.getpriority(os.PRIO_PROCESS,0),"completed_this_process":completed,
             "preflight":initial,"final":latest,"minimum_free_plus_inactive_bytes":guard.lowest,
             "mlx_peak_bytes":mx.get_peak_memory(),"mlx_cache_limit_bytes":0,"mlx_allocator_limit_bytes":ALLOCATOR_LIMIT,
             "process_footprint_limit_bytes":PROCESS_LIMIT,"minimum_free_plus_inactive_reserve_bytes":RESERVE,
             "synced_burst_seconds":clock.active,"scheduled_idle_seconds":clock.rest,"max_synced_burst_seconds":clock.max_burst,
             "wall_seconds_after_prompt_verification":time.monotonic()-start,"target_duty":DUTY}
    write_json(CHECKS/f"runtime_{os.getpid()}.json",receipt)
    print("receipt",json.dumps(receipt),flush=True)
    guard.stop.set()


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--max-documents",type=int,default=1)
    n=ap.parse_args().max_documents
    if not 1<=n<=64: ap.error("--max-documents must be between 1 and 64")
    main(n)
