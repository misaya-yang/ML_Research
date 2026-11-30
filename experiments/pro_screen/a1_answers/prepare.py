"""Freeze the official MATH-500 panel and enumerate both answer distributions offline."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import csv
import gzip
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import time

for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
    os.environ[name] = "1"
for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[name] = "1"

import mlx.core as mx
import numpy as np
from mlx_lm.utils import load_model
from transformers import AutoTokenizer


ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/pro_screen/a1_answers"
LOCAL = ROOT / "results/local_runs/pro-a1-answers"
MODELS = ROOT / "results/local_runs/ancestry-budget-20261125/models"
SPEC = Path(__file__).with_name("protocol.json")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def hash_text(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def json_file(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def source(spec):
    hub = Path.home()/".cache/huggingface/hub"
    path = hub/("datasets--"+spec["dataset"].replace("/","--"))/"snapshots"/spec["dataset_revision"]/spec["dataset_file"]
    if digest(path) != spec["dataset_sha256"]:
        raise ValueError("Dataset hash differs from the frozen protocol")
    data = [json.loads(line) for line in path.read_text().splitlines()]
    if len(data) != 500 or len({r["unique_id"] for r in data}) != len(data):
        raise ValueError("Incomplete or duplicated MATH-500 source file")
    return data


def freeze(spec):
    data = source(spec)
    eligible = [r for r in data if re.fullmatch(r"(?:0|[1-9][0-9]?)", r["answer"], flags=re.ASCII)]
    selected = sorted(eligible, key=lambda r: hash_text(r["unique_id"]))[:spec["n"]]
    docs=[]
    for i,r in enumerate(selected):
        docs.append({"doc":i,"split":"test","title":r["unique_id"],"id_sha256":hash_text(r["unique_id"]),
                     "problem_sha256":hash_text(r["problem"]),"subject":r["subject"],"level":r["level"],
                     "observed_answer": f"{int(r['answer']):02d}"})
    with (OUT/"documents.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=docs[0])
        w.writeheader()
        w.writerows(docs)
    json_file(OUT/"panel_lock.json",{"protocol_sha256":digest(SPEC),"documents_sha256":digest(OUT/"documents.csv"),
              "freeze_utc":datetime.now(timezone.utc).isoformat(),"source_rows":len(data),"eligible":len(eligible),
              "selected":len(docs),"eligible_subjects":Counter(r["subject"] for r in eligible),
              "selected_subjects":Counter(r["subject"] for r in docs)})


def softmax(logits):
    x=logits.astype(np.float64)
    e=np.exp(x-x.max(axis=-1,keepdims=True))
    return e/e.sum(axis=-1,keepdims=True)


def digit_ids(tok):
    ids=[]
    for s in "0123456789":
        encoding=tok.encode(s,add_special_tokens=False)
        if len(encoding)!=1 or tok.decode(encoding,clean_up_tokenization_spaces=False)!=s:
            raise ValueError(f"Digit {s} is not represented by one exact native token")
        ids.append(encoding[0])
    for x in range(100):
        s=f"{x:02d}"
        assert tok.encode(s,add_special_tokens=False)==[ids[int(c)] for c in s]
        assert tok.decode([ids[int(c)] for c in s],clean_up_tokenization_spaces=False)==s
    return ids


def enumerate_question(model, tokenizer, digits, problem, template):
    user=template.format(problem=problem)
    prompt=tokenizer.apply_chat_template([{"role":"user","content":user}],tokenize=False,
                                         add_generation_prompt=True,enable_thinking=False)
    prefix=tokenizer.encode(prompt,add_special_tokens=False)
    # All possible tens prefixes are included, regardless of the data label.
    branches=np.array([prefix+[d] for d in digits], dtype=np.int32)
    hidden=model.model(mx.array(branches))[:,-2:,:]
    # Both pinned LMs have a tied embedding. Project the last two retained positions.
    logits=model.model.embed_tokens.as_linear(hidden)[:,:,mx.array(digits)]
    raw=np.array(logits.astype(mx.float32))
    if raw.shape!=(10,2,10) or not np.isfinite(raw).all():
        raise ValueError("Raw digit tree has invalid shape or values")
    # The first distribution cannot depend on which later digit is present.
    across_branches=float(np.max(np.abs(raw[:,0,:]-raw[0,0,:])))
    if across_branches!=0:
        raise ValueError(f"Causal prefix disagrees across the ten branches: {across_branches}")
    first=raw[0,0,:]
    second=raw[:,1,:]
    p1=softmax(first)
    p2=softmax(second)
    joint=(p1[:,None]*p2).reshape(100)
    assert np.all(joint>0) and np.isfinite(joint).all()
    error=float(max(abs(p1.sum()-1.), abs(p2.sum(axis=1)-1.).max(),abs(joint.sum()-1.)))
    if error>2e-14:
        raise ArithmeticError(f"Mass error {error}")
    row={"prompt_sha256":hash_text(prompt),"prompt_tokens":len(prefix),
         "prompt_ids_sha256":hashlib.sha256(np.array(prefix,dtype="<i4").tobytes()).hexdigest(),
         "tens_logits":first.tolist(),"units_logits_by_tens":second.tolist(),
         "complete_answer_weights":joint.tolist(),"minimum_probability":float(joint.min()),
         "max_sum_error":error,"causal_prefix_max_logit_difference":across_branches}
    return joint,row


def enumerate_panel(spec):
    lock=json.loads((OUT/"panel_lock.json").read_text())
    if lock["protocol_sha256"]!=digest(SPEC) or lock["documents_sha256"]!=digest(OUT/"documents.csv"):
        raise ValueError("Prospective panel or protocol changed")
    rows={r["unique_id"]:r for r in source(spec)}
    with (OUT/"documents.csv").open() as f:
        docs=list(csv.DictReader(f))
    receipt={"models":{},"panel_sha256":digest(OUT/"documents.csv"),"protocol_sha256":digest(SPEC),
             "code_sha256":digest(Path(__file__)),"device":mx.device_info(),"platform":platform.platform(),
             "software":{n:importlib.metadata.version(n) for n in ("mlx","mlx-lm","numpy","transformers","tokenizers")},
             "dtype":"4-bit group-size 64 weights, native MLX logits, float64 digit softmax and multiplication",
             "backend":"10 causal branches per question in one padded-free MLX batch. Both digit positions use the original tied projection."}
    joint_laws={}
    trees={}
    common_ids=None
    for alias,meta in spec["models"].items():
        p=MODELS/meta["cache"]
        weight_sha,token_sha=digest(p/"model.safetensors"),digest(p/"tokenizer.json")
        if weight_sha!=meta["weight_sha256"] or token_sha!=meta["tokenizer_sha256"]:
            raise ValueError(f"Model or tokenizer fingerprint mismatch: {p}")
        config=json.loads((p/"config.json").read_text())
        assert config["tie_word_embeddings"] and config["quantization"]["bits"]==4
        tok=AutoTokenizer.from_pretrained(p,local_files_only=True)
        digits=digit_ids(tok)
        if common_ids is not None and digits!=common_ids:
            raise ValueError("Pinned checkpoints changed their common digit-token IDs")
        common_ids=digits
        start=time.monotonic()
        model,_=load_model(p)
        model.eval()
        loaded=time.monotonic()
        laws=[]
        details=[]
        for i,doc in enumerate(docs):
            problem=rows[doc["title"]]["problem"]
            assert hash_text(problem)==doc["problem_sha256"]
            prob,tree=enumerate_question(model,tok,digits,problem,spec["prompt"])
            laws.append(prob)
            details.append(tree)
            if (i+1)%16==0:
                print(alias,i+1,"of",len(docs),flush=True)
        joint_laws[alias]=np.stack(laws)
        trees[alias]=details
        receipt["models"][alias]={**meta,"digit_ids":digits,"load_seconds":loaded-start,
            "inference_seconds":time.monotonic()-loaded,"min_probability":float(joint_laws[alias].min()),
            "max_sum_error":max(t["max_sum_error"] for t in details),
            "max_causal_prefix_disagreement":max(t["causal_prefix_max_logit_difference"] for t in details),
            "tokens_range":[min(t["prompt_tokens"] for t in details),max(t["prompt_tokens"] for t in details)],
            "complete_answer_shape":list(joint_laws[alias].shape),"chat_template_sha256":hash_text(tok.chat_template),
            "peak_mlx_bytes":mx.get_peak_memory()}
        del model
        mx.clear_cache()
        mx.reset_peak_memory()
    observed=np.array([int(d["observed_answer"]) for d in docs],dtype=np.int64)
    np.savez_compressed(LOCAL/"distributions.npz",**joint_laws,observed=observed)
    with (OUT/"full_answer_laws.jsonl.gz").open("wb") as handle:
        with gzip.GzipFile(fileobj=handle,mode="wb",mtime=0) as z:
            for i,d in enumerate(docs):
                obj={"doc":i,"unique_id":d["title"],"gold":d["observed_answer"],
                     "p":trees["p"][i],"q":trees["q"][i]}
                z.write((json.dumps(obj,separators=(",",":"),allow_nan=False)+"\n").encode())
    receipt["binary_laws_sha256"]=digest(LOCAL/"distributions.npz")
    receipt["enumeration_gzip_sha256"]=digest(OUT/"full_answer_laws.jsonl.gz")
    json_file(OUT/"frozen_inputs.json",receipt)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("phase",choices=["freeze","enumerate"])
    arg=ap.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    LOCAL.mkdir(exist_ok=True,parents=True)
    settings=json.loads(SPEC.read_text())
    freeze(settings) if arg.phase=="freeze" else enumerate_panel(settings)
