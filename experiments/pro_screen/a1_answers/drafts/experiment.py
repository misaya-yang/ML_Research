"""One fixed, greedy scratch draft per source on the next pre-specified panel."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import re
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import prepare as base
import finish
import mlx.core as mx
from mlx_lm.generate import batch_generate
from mlx_lm.tokenizer_utils import TokenizerWrapper
from mlx_lm.utils import load_model
import numpy as np
from transformers import AutoTokenizer


SPEC=Path(__file__).with_name("protocol.json")
OUT=base.OUT/"drafts"
LOCAL=base.LOCAL/"drafts"


def write_gz(path, objects):
    with path.open("wb") as h:
        with gzip.GzipFile(fileobj=h,mode="wb",mtime=0) as z:
            for o in objects:
                z.write((json.dumps(o,separators=(",",":"),allow_nan=False)+"\n").encode())


def read_gz(path):
    with gzip.open(path,"rt") as f:
        return [json.loads(l) for l in f]


def freeze(parent,spec):
    data=base.source(parent)
    eligible=[r for r in data if re.fullmatch(r"(?:0|[1-9][0-9]?)",r["answer"],flags=re.ASCII)]
    order=sorted(eligible,key=lambda r:base.hash_text(r["unique_id"]))
    selected=order[64:128]
    parent_ids={r["title"] for r in csv.DictReader((base.OUT/"documents.csv").read_text().splitlines())}
    assert len(parent_ids)==64 and not parent_ids.intersection(r["unique_id"] for r in selected)
    docs=[{"doc":i,"split":"test","title":r["unique_id"],"id_sha256":base.hash_text(r["unique_id"]),
           "problem_sha256":base.hash_text(r["problem"]),"subject":r["subject"],"level":r["level"],
           "observed_answer":f"{int(r['answer']):02d}"} for i,r in enumerate(selected)]
    with (OUT/"documents.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=docs[0]); w.writeheader(); w.writerows(docs)
    base.json_file(OUT/"panel_lock.json",{"freeze_utc":datetime.now(timezone.utc).isoformat(),
        "protocol_sha256":base.digest(SPEC),"parent_protocol_sha256":base.digest(base.SPEC),
        "source_rows":len(data),"eligible":len(eligible),"rank_interval":[65,128],"selected":len(selected),
        "prior_panel_overlap":0,"subjects":Counter(d["subject"] for d in docs),
        "documents_sha256":base.digest(OUT/"documents.csv")})


def problem_inputs(parent):
    lock=json.loads((OUT/"panel_lock.json").read_text())
    assert lock["protocol_sha256"]==base.digest(SPEC) and lock["documents_sha256"]==base.digest(OUT/"documents.csv")
    docs=list(csv.DictReader((OUT/"documents.csv").read_text().splitlines()))
    rows={r["unique_id"]:r["problem"] for r in base.source(parent)}
    problems=[rows[d["title"]] for d in docs]
    assert all(base.hash_text(p)==d["problem_sha256"] for p,d in zip(problems,docs))
    return docs,problems


def load(meta):
    path=base.MODELS/meta["cache"]
    assert base.digest(path/"model.safetensors")==meta["weight_sha256"]
    assert base.digest(path/"tokenizer.json")==meta["tokenizer_sha256"]
    tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True)
    model,_=load_model(path)
    model.eval()
    return model,tokenizer


def generate(parent,spec):
    docs,problems=problem_inputs(parent)
    for alias,meta in parent["models"].items():
        model,tok=load(meta)
        stops=sorted({tok.eos_token_id,tok.convert_tokens_to_ids("<|im_end|>"),tok.convert_tokens_to_ids("<|endoftext|>")})
        assert all(isinstance(i,int) and i>=0 for i in stops)
        wrap=TokenizerWrapper(tok,eos_token_ids=stops)
        inputs=[]
        for problem in problems:
            user=spec["draft_prompt"].format(problem=problem)
            prompt=tok.apply_chat_template([{"role":"user","content":user}],tokenize=False,
                                           add_generation_prompt=True,enable_thinking=False)
            inputs.append(tok.encode(prompt,add_special_tokens=False))
        cap=spec["max_draft_tokens"]
        n=spec["batch_size"]
        drafts=[]
        batches=[]
        start=time.monotonic()
        for lo in range(0,len(inputs),n):
            tick=time.monotonic()
            resp=batch_generate(model,wrap,inputs[lo:lo+n],max_tokens=cap,return_token_ids=True,
                                completion_batch_size=n,prefill_batch_size=n,verbose=False)
            wall=time.monotonic()-tick
            batch_rows=[]
            for j,ids in enumerate(resp.token_ids):
                ix=lo+j
                assert len(ids)<=cap and not set(stops).intersection(ids)
                truncated=len(ids)==cap
                text=tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
                batch_rows.append({"doc":ix,"unique_id":docs[ix]["title"],"prompt_tokens":len(inputs[ix]),
                    "generated_ids":ids,"draft":text,"draft_sha256":base.hash_text(text),
                    "returned_tokens":len(ids),"charged_generated_tokens":len(ids)+int(not truncated),
                    "termination":"length" if truncated else "eos"})
            charged=sum(r["charged_generated_tokens"] for r in batch_rows)
            assert charged==resp.stats.generation_tokens
            batches.append({"start_doc":lo,"count":len(batch_rows),"wall_seconds":wall,"charged_tokens":charged,
                            "prompt_tokens":sum(r["prompt_tokens"] for r in batch_rows)})
            drafts+=batch_rows
            print("draft",alias,len(drafts),"of",len(inputs),round(wall,1),"s",flush=True)
        path=OUT/f"greedy_drafts_{alias}.jsonl.gz"
        write_gz(path,drafts)
        base.json_file(OUT/f"draft_cost_{alias}.json",{"source":meta,"eos_ids":stops,"cap":cap,
            "batch_size":n,"batches":batches,"generation_wall_seconds":time.monotonic()-start,
            "prompt_tokens":sum(r["prompt_tokens"] for r in drafts),"returned_tokens":sum(r["returned_tokens"] for r in drafts),
            "charged_generated_tokens":sum(r["charged_generated_tokens"] for r in drafts),"termination":Counter(r["termination"] for r in drafts),
            "drafts_sha256":base.digest(path),"peak_mlx_bytes":mx.get_peak_memory()})
        del model
        mx.clear_cache()
        mx.reset_peak_memory()
    base.json_file(OUT/"draft_lock.json",{"freeze_utc":datetime.now(timezone.utc).isoformat(),"protocol_sha256":base.digest(SPEC),
        "documents_sha256":base.digest(OUT/"documents.csv"),"draft_sha256":
        {s:base.digest(OUT/f"greedy_drafts_{s}.jsonl.gz") for s in ("p","q")}})


def enumerate_laws(parent,spec):
    docs,problems=problem_inputs(parent)
    lock=json.loads((OUT/"draft_lock.json").read_text())
    assert lock["protocol_sha256"]==base.digest(SPEC) and lock["documents_sha256"]==base.digest(OUT/"documents.csv")
    results={"draft":{},"direct":{}}
    receipts={}
    digits_by_source={}
    for alias,meta in parent["models"].items():
        file=OUT/f"greedy_drafts_{alias}.jsonl.gz"
        assert base.digest(file)==lock["draft_sha256"][alias]
        drafts=read_gz(file)
        model,tok=load(meta)
        digits=base.digit_ids(tok)
        digits_by_source[alias]=digits
        for arm in ("direct","draft"):
            first=time.monotonic()
            laws=[]; records=[]
            for i,(d,problem) in enumerate(zip(docs,problems)):
                if arm=="draft":
                    dr=drafts[i]
                    assert dr["unique_id"]==d["title"] and base.hash_text(dr["draft"])==dr["draft_sha256"]
                    content=spec["problem_and_draft"].format(problem=problem,draft=dr["draft"])
                    template=spec["final_user_template"]
                else:
                    content=problem
                    template=parent["prompt"]
                l,r=base.enumerate_question(model,tok,digits,content,template)
                laws.append(l); records.append({"doc":i,"unique_id":d["title"],**r})
                if (i+1)%16==0: print("laws",alias,arm,i+1,"of",len(docs),flush=True)
            results[arm][alias]=np.stack(laws)
            file=OUT/f"{arm}_laws_{alias}.jsonl.gz"
            write_gz(file,records)
            receipts[alias+"_"+arm]={"inference_seconds":time.monotonic()-first,"trees_sha256":base.digest(file),
                "max_sum_error":max(r["max_sum_error"] for r in records),
                "minimum_probability":float(results[arm][alias].min()),"shape":list(results[arm][alias].shape),
                "max_causal_prefix_disagreement":max(r["causal_prefix_max_logit_difference"] for r in records),
                "prompt_tokens_range":[min(r["prompt_tokens"] for r in records),max(r["prompt_tokens"] for r in records)]}
        del model
        mx.clear_cache()
        mx.reset_peak_memory()
    assert digits_by_source["p"]==digits_by_source["q"]
    y=np.array([int(d["observed_answer"]) for d in docs],dtype=np.int64)
    for arm in ("direct","draft"):
        filename="distributions.npz" if arm=="draft" else "direct.npz"
        np.savez_compressed(LOCAL/filename,**results[arm],observed=y)
    base.json_file(OUT/"frozen_inputs.json",{"receipts":receipts,"digit_ids":digits_by_source,
        "code_sha256":base.digest(Path(__file__)),"enumeration_code_sha256":base.digest(Path(base.__file__)),
        "device":mx.device_info(),"draft_lock_sha256":base.digest(OUT/"draft_lock.json"),"laws_sha256":
        {f:base.digest(LOCAL/f) for f in ("distributions.npz","direct.npz")}})


def gold_comparisons():
    arrays={}
    for arm,file in (("direct","direct.npz"),("draft","distributions.npz")):
        with np.load(LOCAL/file) as f:
            p,q,y=f["p"],f["q"],f["observed"]
        t=p*q;t/=t.sum(axis=1,keepdims=True)
        arrays[arm]={}
        for name,law in (("p",p),("q",q),("target",t)):
            arrays[arm][name]={"correct":law.argmax(1)==y,"gold":law[np.arange(len(y)),y]}
    rng=np.random.default_rng(720119)
    ix=rng.integers(len(y),size=(10000,len(y)))
    by_source={}
    for m in ("p","q","target"):
        by_source[m]={}
        for arm in ("direct","draft"):
            hit,prob=[arrays[arm][m][k] for k in ("correct","gold")]
            by_source[m][arm]={"correct":int(hit.sum()),"n":len(y),"mean_gold_probability":float(prob.mean()),
                               "mean_nll":float(-np.log(prob).mean())}
        for metric in ("correct","gold"):
            before,after=[arrays[arm][m][metric].astype(float) for arm in ("direct","draft")]
            delta=after-before
            by_source[m][metric+"_difference"]={"mean":float(delta.mean()),
                "paired_question_ci95":np.quantile(delta[ix].mean(1),[.025,.975]).tolist(),
                "increases":int((delta>0).sum()),"decreases":int((delta<0).sum())}
    base.json_file(OUT/"matched_gold_comparisons.json",{"questions":len(y),"by_source":by_source,
        "bootstrap":"10,000 paired question resamples, seed 720119."})


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("phase",choices=["freeze","generate","enumerate","gold","finish"])
    phase=ap.parse_args().phase
    OUT.mkdir(exist_ok=True,parents=True); LOCAL.mkdir(exist_ok=True,parents=True)
    parent=json.loads(base.SPEC.read_text()); spec=json.loads(SPEC.read_text())
    assert base.digest(base.SPEC)==spec["parent_protocol_sha256"]
    if phase=="freeze": freeze(parent,spec)
    if phase=="generate": generate(parent,spec)
    if phase=="enumerate": enumerate_laws(parent,spec)
    if phase=="gold": gold_comparisons()
    if phase=="finish":
        finish.OUT=OUT; finish.LOCAL=LOCAL
        finish.main()
