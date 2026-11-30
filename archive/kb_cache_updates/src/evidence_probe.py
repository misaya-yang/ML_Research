"""One-forward local verification of candidate answers across old and newly added sources.

The new answer generator is never read for choosing candidates. Closed questions
use their intrinsic Yes/No alternatives; open questions may use a paid neutral
slot read. Every probe and admission check has an explicit cost.
"""
import argparse
import hashlib
import json
import os
import re
import time
import numpy as np
from build_cases import jl
from reader import model_dir
from score_cases import norm
from study import DEV,WS,protocol,read,relative,sha,write

SYSTEM=("Choose the best-supported answer to the question for the stated date. "
        "A historical mention, a future plan, or a different role does not establish the current role. "
        "Distinguish explicit retirement or replacement from joining another group while still eligible for both. "
        "If the evidence cannot decide between the answers, choose the uncertainty option. Return one option letter.")
EX_USER=("As of 2021-03-01. Report: The Harbor Library moved from Hill Street to Garden Lane last month. "
         "Question: Is the Harbor Library currently located on Hill Street?\nA = Yes\nB = No\nC = Insufficient evidence.")
EX_ASSISTANT="B"


def snippets(recs,cap):
    return "\n".join("["+p["id"]+" "+p["date"]+"] "+p["text"][:cap] for p in recs)


def redact(raw):
    return re.sub(r"\s+"," ",raw).strip()


def prepare(panel,plan,reader):
    root=DEV/panel;sr=root/("slot_"+plan);record_paths=[root/("reader_"+reader),sr/("reader_"+reader)]
    ans={};prompts={}
    for p in record_paths:
        z=read(p/"SEALED.json")
        if z['rows_sha256']!=sha(p/"rows.jsonl"):raise ValueError("Unsealed reader")
        ans.update({row['id']:row for row in jl(p/"rows.jsonl")})
    for p in (root,sr):prompts.update({row['id']:row for row in jl(p/"requests.jsonl")})
    cases=read(root/"cases.json");ms={r["item_id"]:r for r in read(sr/"mapping.json")};req={};maps=[]
    for z in cases:
        q=z["question"];old=ans[z["old_call"]];m=ms[z["item_id"]]
        binary=bool(re.match(r'^(is|are|does|did|do|was|were|has|have|can|could|will|should)\b',q,re.I))
        s_new=m["modes"]["schema"]["neutral_with_update"]
        if binary:values=["Yes","No","UNKNOWN"]
        else:
            values=[old["answer"],ans[s_new]["answer"],"UNKNOWN"]
            if norm(values[0])==norm(values[1]) or any(not norm(v) or norm(v)=="unknown" for v in values[:2]):
                maps.append(dict(item_id=z["item_id"],eligible=False,binary=False,values=values,requests={}));continue
        versions={}
        pold=prompts[z["old_call"]]["passages"];pnew=prompts[z["fresh_call"]]["passages"]
        pdelta=[x for x in prompts[z["delta_call"]]["passages"] if x["date"]>z["old_at"][:10]]
        n_new=prompts[s_new]["passages"];ndelta=[x for x in n_new if x["date"]>z["old_at"][:10]]
        old_text="Earlier evidence:\n"+snippets(pold[:2],750)
        # The intervention explicitly separates the prior state from subsequent reports.
        contexts={"without_evidence":(z["new_at"],"No source is supplied."),
                  "old":(z["old_at"],"Available evidence:\n"+snippets(pold,830)),
                  "new":(z["new_at"],"Available evidence:\n"+snippets(pnew,830)),
                  "new_only":(z["new_at"],"Intervening articles:\n"+snippets(pdelta[:3],830)),
                  "version_pair":(z["new_at"],old_text+"\nSubsequent articles:\n"+snippets(pdelta[:2],750)),
                  "neutral_pair":(z["new_at"],old_text+"\nSubsequent articles:\n"+snippets(ndelta[:2],750))}
        for variant,(date,ev) in contexts.items():
            if not pdelta and variant in ("new_only","version_pair"):ev+="\nNo matching new article."
            if not ndelta and variant=="neutral_pair":ev+="\nNo matching new article."
            inp=dict(question=q,date=date[:10],evidence=ev,values=values)
            key=hashlib.sha256(json.dumps(inp,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            req[key]=inp;versions[variant]=key
        maps.append(dict(item_id=z["item_id"],eligible=True,binary=binary,qid=z["qid"],values=values,
                         paid_open_candidate=s_new if not binary else None,requests=versions))
    return req,maps


def calculate(requests,size,batch):
    from mlx_lm import load
    import mlx.core as mx
    loc=model_dir(size);model,tok=load(str(loc))
    tokens=[]
    for x in "ABC":
        ids=tok.encode(x,add_special_tokens=False)
        if len(ids)!=1:raise ValueError("Use a tokenizer with single-token option letters")
        tokens.append(ids[0])
    jobs=[]
    for key,v in requests.items():
        for rot in (0,1):
            order=[(j+rot)%3 for j in range(3)]
            choices="\n".join(f"{letter} = "+("Insufficient evidence" if j==2 else str(v["values"][j])) for letter,j in zip("ABC",order))
            q=f"As of {v['date']}.\n{v['evidence']}\nQuestion: {v['question']}\n{choices}\nOption letter:"
            ids=tok.apply_chat_template([dict(role="system",content=SYSTEM),dict(role="user",content=EX_USER),
                    dict(role="assistant",content=EX_ASSISTANT),dict(role="user",content=q)],tokenize=True,add_generation_prompt=True,enable_thinking=False)
            jobs.append((len(ids),key,rot,ids,order))
    jobs.sort(key=lambda z:(z[0],z[1],z[2]))
    result={};verified=False;elapsed=0;prompt_tokens=0
    for length,key,rot,ids,order in jobs:
        # The scored distribution comes directly from the reader's ordinary, unpadded
        # forward. This avoids numerical differences from separately projecting a
        # batched last hidden state through quantized matrices.
        sequence=mx.array([ids],dtype=mx.int32)
        tick=time.perf_counter()
        score=model(sequence)[0,-1,:][mx.array(tokens)].astype(mx.float32)
        mx.eval(score)
        wall=time.perf_counter()-tick;elapsed+=wall;prompt_tokens+=length
        vals=np.asarray(score)
        if vals.shape!=(3,) or not np.all(np.isfinite(vals)):
            raise ValueError("Invalid standard model choice logits")
        verified=True
        aligned=np.zeros(3)
        for j,candidate in enumerate(order):aligned[candidate]=vals[j]
        row=result.setdefault(key,dict(logits=[],cost_s=0.,tokens=0))
        row["logits"].append(aligned.tolist());row["cost_s"]+=wall;row["tokens"]+=length
    for r in result.values():
        v=np.array(r["logits"]);a=v.mean(0);p=np.exp(a-a.max());p/=p.sum()
        r["probability"]=p.tolist();r["options_agree"]=int(np.argmax(v[0])==np.argmax(v[1]));r["label"]=int(np.argmax(p))
    return dict(choices=result,model=relative(loc),actual_forward_wall_s=elapsed,prompt_tokens=prompt_tokens,
                standard_full_forward_finite=verified,backend="unpadded ordinary model call",rotated_choices=2)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--panel",choices=("pilot","all"),default="pilot");p.add_argument("--plan",default="small");p.add_argument("--reader",default="small");p.add_argument("--judge",default="small")
    a=p.parse_args();expected="evidence_"+a.panel+"_"+a.plan+"_"+a.reader+"_"+a.judge
    if os.environ.get("WITNESS_STAGE")!=expected or os.environ.get("KB_JOB_KIND")!="gpu":raise PermissionError("Use the GPU supervisor")
    protocol();req,maps=prepare(a.panel,a.plan,a.reader)
    result=calculate(req,a.judge,4);result["items"]=maps;result["no_gold"]=True;result["script_sha256"]=sha(WS/"src/evidence_probe.py")
    dst=DEV/a.panel/("slot_"+a.plan)/("evidence_"+a.reader+"_"+a.judge+".json")
    write(dst,result,immutable=True)
    print(len(req),result['actual_forward_wall_s'])
