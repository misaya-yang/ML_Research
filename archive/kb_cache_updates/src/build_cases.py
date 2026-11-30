"""Prepare development reader inputs without opening QA answer columns or annotated supports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time
from retrieval import SnapshotIndex,add_first
from study import DESIGN, DEV, finished, log, protocol, read, relative, sha, write


def jl(p):
    with p.open() as f:return [json.loads(l) for l in f if l.strip()]


def engine(out_name,queries,docs):
    root=DEV/out_name
    root.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter();idx=SnapshotIndex(docs);index_s=time.perf_counter()-start
    calls={};cases=[];clock=time.perf_counter()
    def request(q,asof,hits):
        pp=idx.passages(hits)
        ident=hashlib.sha256(json.dumps([q,asof,pp],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        calls[ident]=dict(id=ident,question=q,asof=asof[:10],passages=pp)
        return ident
    for x in queries:
        old_date=x['old_at'];new_date=x['new_at'];question=x['q']
        before=time.perf_counter(); old=idx.rank(question,old_date);mid=time.perf_counter()
        new=idx.rank(question,new_date);after=time.perf_counter()
        delta=idx.rank(question,new_date,after=old_date);end=time.perf_counter()
        repaired=add_first(delta,new)
        old_ids,new_ids,delta_ids=idx.ids(old),idx.ids(new),idx.ids(delta)
        _,_,_,visible=idx.view(new_date)
        unchanged=all(visible.get(idx.items[i]['url'],('',None))[1]==idx.items[i]['event'] for i,_ in old)
        overlap=len(set(old_ids)&set(new_ids))/max(1,len(set(old_ids)|set(new_ids)))
        cases.append(dict(item_id=x['item_id'],qid=x['qid'],question=question,old_at=old_date,new_at=new_date,
              old_call=request(question,old_date,old),fresh_call=request(question,new_date,new),delta_call=request(question,new_date,repaired),
              old_chunk_ids=old_ids,new_chunk_ids=new_ids,delta_chunk_ids=delta_ids,
              old_source_versions_still_current=unchanged,index_fingerprint_identical=old_ids==new_ids,
              overlap=overlap,max_new_bm25=delta[0][1] if delta else 0,max_fresh_bm25=new[0][1] if new else 0,
              old_retrieval_s=mid-before,fresh_retrieval_s=after-mid,delta_retrieval_s=end-after))
    path=root/"requests.jsonl"
    with path.open('x') as f:
        for row in sorted(calls.values(),key=lambda z:z['id']):
            f.write(json.dumps(row,ensure_ascii=False)+'\n')
    write(root/"cases.json",cases,immutable=True)
    write(root/"inputs.json",dict(cases=len(cases),unique_prompts=len(calls),public_articles=len(docs),chunks=len(idx.items),
          retrieval_build_s=index_s,query_preparation_wall_s=time.perf_counter()-clock,
          requests_sha256=sha(path),cases_sha256=sha(root/"cases.json"),gold_opened=False,
          supplied_to_router="question, date, historical text, all currently available dev articles; no paired gold event link or labels",
          lane="development; in-memory replay and batching are not end-to-end service timings"),immutable=True)
    print(len(cases),len(calls))


def main():
    ap=argparse.ArgumentParser();ap.add_argument("--panel",required=True,choices=["pilot","all"]);a=ap.parse_args()
    if os.environ.get("WITNESS_STAGE")!="build_"+a.panel:raise PermissionError("Use authorized stage")
    protocol();finished("clark_dev_inputs")
    root=DESIGN/"clark";questions=jl(root/"dev_questions.jsonl");docs=jl(root/"dev_documents.jsonl")
    qs=[{k:r[k] for k in ("item_id","qid","q","old_at","new_at")} for r in questions]
    # Sorting on the public question/time key prevents use of linked gold sources
    # or of the item_id (which is only retained to score the already frozen output).
    salt="rag-repair-dev-reader-v1|"
    order=lambda r:hashlib.sha256((salt+r["qid"]+"|"+r["old_at"]+"|"+r["new_at"]).encode()).digest()
    chosen=sorted(qs,key=order)
    if a.panel=="pilot":chosen=chosen[:120]
    engine(a.panel,chosen,docs)


if __name__=="__main__":main()
