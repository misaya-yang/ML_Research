"""Use a pinned MiniLM encoder for exact dense snapshot retrieval and event-to-cache screening."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np
from build_cases import jl
from retrieval import SnapshotIndex, add_first
from study import DESIGN, DEV, INPUT, finished, protocol, read, relative, sha, write


def encode(texts,model,tok,batch=32):
    import torch
    arr=[];tokens=0;t0=time.perf_counter()
    with torch.inference_mode():
        for start in range(0,len(texts),batch):
            enc=tok(texts[start:start+batch],padding=True,truncation=True,max_length=256,return_tensors="pt")
            hidden=model(**enc).last_hidden_state
            mask=enc["attention_mask"][:,:,None].to(hidden.dtype)
            means=(hidden*mask).sum(1)/mask.sum(1).clamp(min=1)
            arr.append(torch.nn.functional.normalize(means,dim=1).cpu().numpy().astype(np.float32))
            tokens+=int(enc['attention_mask'].sum())
    return np.vstack(arr),dict(wall_s=time.perf_counter()-t0,tokens=tokens,items=len(texts),batch=batch)


def load_corpus(lane):
    if lane=="events":
        docs=jl(DESIGN/"clark/dev_documents.jsonl");questions=jl(DESIGN/"clark/dev_questions.jsonl")
        qs={r["qid"]:r["q"] for r in questions}
    else:
        src=DEV/"calendar";docs=jl(src/"calendar_documents.jsonl");raw=jl(src/"calendar_requests.jsonl")
        qs={r["qid"]:r["question"] for r in raw};urls=set();hashes=set()
        for role in ("internal_holdout","temporal_reservoir"):
            m=read(DESIGN/"clark"/(role+".manifest.json"))
            for x in m["documents"].values():urls.add(x["canonical_url"]);hashes.add(x["text_sha256"])
        docs=[x for x in docs if x["canonical_url"] not in urls and x["text_sha256"] not in hashes]
    return docs,qs


def embed(lane):
    if os.environ.get("WITNESS_STAGE")!="dense_index_"+lane:raise PermissionError("Registered CPU stage only")
    protocol();import torch
    from transformers import AutoModel,AutoTokenizer
    torch.set_num_threads(3)
    enc_dir=INPUT/"encoders/minilm";cert=read(enc_dir/"READY.json")
    for name,meta in cert["files"].items():
        if sha(enc_dir/name)!=meta["sha256"]:raise ValueError("Pinned encoder mismatch")
    model=AutoModel.from_pretrained(str(enc_dir),local_files_only=True).eval()
    tok=AutoTokenizer.from_pretrained(str(enc_dir),local_files_only=True)
    docs,qs=load_corpus(lane);basis=SnapshotIndex(docs)
    doc_order=sorted(docs,key=lambda x:x['event_id']);qid_order=sorted(qs)
    xx,xcost=encode([x["text"] for x in basis.items],model,tok)
    dd,dcost=encode([x["text"] for x in doc_order],model,tok)
    qq,qcost=encode([qs[q] for q in qid_order],model,tok)
    target=DEV/("dense_"+lane);target.mkdir(exist_ok=True)
    v=target/"vectors.npz"
    with v.open('xb') as f:np.savez_compressed(f,chunks=xx,documents=dd,queries=qq)
    write(target/"index.json",dict(chunk_ids=[x["id"] for x in basis.items],document_ids=[d["event_id"] for d in doc_order],
        query_ids=qid_order,cost=dict(chunks=xcost,documents=dcost,queries=qcost),encoder=cert['repo'],
        revision=cert['revision'],weights=cert['files']['model.safetensors']['sha256'],vectors_sha256=sha(v),
        note="Exact normalized mean-pooled MiniLM; active/previous document masks are applied at each historical date. Encoder is fixed; no corpus statistics estimated from later text."),
        immutable=True)
    print(len(xx),len(dd),len(qq),flush=True)


def retrieval(lane,grade):
    if os.environ.get("WITNESS_STAGE")!="dense_build_"+lane+"_"+grade:raise PermissionError("Registered CPU stage")
    protocol();finished("dense_index_"+lane);src=DEV/("dense_"+lane);d=read(src/"index.json")
    if d['vectors_sha256']!=sha(src/"vectors.npz"):raise ValueError("Missing dense bank")
    with np.load(src/"vectors.npz",allow_pickle=False) as pack:X=pack['chunks'];D=pack['documents'];Q=pack['queries']
    docs,qs=load_corpus(lane);basis=SnapshotIndex(docs)
    if d["chunk_ids"]!=[x['id'] for x in basis.items]:raise ValueError("Dense source axis")
    jx={q:i for i,q in enumerate(d['query_ids'])};dx={s:i for i,s in enumerate(d['document_ids'])};ties=np.array(d['chunk_ids'])
    norm_s=0.;n_calls=0;cache={}
    def query(q,date,old,limit=4):
        nonlocal norm_s,n_calls
        key=(q,date,old)
        if key in cache:return cache[key]
        tick=time.perf_counter();ix,_,_,latest=basis.view(date)
        if old:ix=ix[basis.all_dates[ix]>old]
        if len(ix):
            scores=X[ix]@Q[jx[q]]
            ranked=np.lexsort((ties[ix],-scores));count=defaultdict(int);hits=[]
            for pos in ranked:
                i=int(ix[pos]);ev=basis.items[i]['event']
                if count[ev]>=2:continue
                hits.append((i,float(scores[pos])));count[ev]+=1
                if len(hits)==limit:break
            events=[e for _,e in latest.values() if old is None or basis.documents[e]['observed_at']>old]
            max_d=float(np.max(D[[dx[e] for e in events]]@Q[jx[q]])) if events else None
        else:hits=[];max_d=None
        norm_s+=time.perf_counter()-tick;n_calls+=1;cache[key]=(hits,max_d);return hits,max_d
    base=DEV/(grade if lane=='events' else "calendar_"+grade);orig=read(base/"cases.json");out=base/"dense";out.mkdir(exist_ok=True)
    calls={};rows=[]
    def req(q,date,hits):
        pieces=basis.passages(hits);id0=hashlib.sha256(json.dumps([q,date,pieces],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        calls[id0]=dict(id=id0,question=q,asof=date[:10],passages=pieces);return id0
    for row in orig:
        i=row['qid'];q=qs[i];t1=row.get('new_at',row.get('t1'));t0=row.get('old_at',row.get('t0'))
        top,_=query(i,t1,None)
        delta,edoc=query(i,t1,t0) if t0 else (top,None)
        current=add_first(delta,top)
        before=query(i,t0,None)[0] if t0 else []
        rows.append(dict(item_id=row['item_id'],qid=i,old_at=t0,new_at=t1,question=q,old_call=req(q,t0,before) if t0 else None,
              fresh_call=req(q,t1,top),delta_call=req(q,t1,current),event_to_query_cosine=edoc,old_chunks=basis.ids(before),
              new_chunks=basis.ids(top),delta_chunks=basis.ids(delta),old_docids=[basis.items[n]['event'] for n,_ in before],
              new_docids=[basis.items[n]['event'] for n,_ in top],old_urls=[basis.items[n]['url'] for n,_ in before],
              new_urls=[basis.items[n]['url'] for n,_ in top],fresh_scores=[s for _,s in top],delta_scores=[s for _,s in delta],
              new_versions_still_match_old=all(basis.view(t1)[3].get(basis.items[n]['url'],('',None))[1]==basis.items[n]['event'] for n,_ in before)))
    with (out/"requests.jsonl").open('x') as f:
        for _,v in sorted(calls.items()):f.write(json.dumps(v,ensure_ascii=False)+"\n")
    write(out/"cases.json",rows,immutable=True);write(out/"inputs.json",dict(prompts=len(calls),cases=len(rows),index_sha256=sha(src/"index.json"),
       exact_dot_and_ranking_s=norm_s,distinct_snapshot_searches=n_calls,request_sha256=sha(out/"requests.jsonl"),case_sha256=sha(out/"cases.json")),immutable=True)
    print(len(calls),len(rows),flush=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("action",choices=("embed","build"));ap.add_argument("--lane",choices=("events","calendar"),required=True);ap.add_argument("--grade",choices=("pilot","all"),default="pilot")
    a=ap.parse_args();embed(a.lane) if a.action=="embed" else retrieval(a.lane,a.grade)
