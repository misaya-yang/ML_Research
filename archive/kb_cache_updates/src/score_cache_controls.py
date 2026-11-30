"""Replay source-aligned natural-update gating rules on the exact dense baseline."""
import argparse
from collections import Counter,defaultdict
import importlib.util
import json
import os
import sys
import time
from build_cases import jl
from calendar_score import usable
from retrieval import SnapshotIndex
from score_cases import correct
from study import DESIGN,DEV,RUN,protocol,read,relative,sha,write

spec=importlib.util.spec_from_file_location("reviewed_cache_controls",RUN/"reviews/code/cache_baselines.py")
ctrl=importlib.util.module_from_spec(spec);sys.modules[spec.name]=ctrl;spec.loader.exec_module(ctrl)


def report(panel,reader):
    if os.environ.get("WITNESS_STAGE")!="dense_score_"+panel+"_"+reader:raise PermissionError("Use the scoring job")
    protocol()
    loc=DEV/panel/"dense";rr=loc/("reader_"+reader);s=read(rr/"SEALED.json")
    if sha(rr/"rows.jsonl")!=s["rows_sha256"]:raise ValueError("Unsealed reader")
    responses={r["id"]:r for r in jl(rr/"rows.jsonl")};prompts={r["id"]:r for r in jl(loc/"requests.jsonl")}
    gold={x["item_id"]:x for x in jl(DESIGN/"clark/dev_gold.jsonl")}
    docs=jl(DESIGN/"clark/dev_documents.jsonl");index=SnapshotIndex(docs);cases=read(loc/"cases.json")
    armkind={"retain":"keep","fresh":"fresh","event_evidence":"event",
             "cache_sense_warning":"cache_sense","cache_sense_checked":"cache_sense","grounded_cache":"grounded_cache",
             "exact_version":"exact_version","fincache_exact":"fincache_exact","requery_ordered_hash":"hash"}
    results=defaultdict(Counter);decisions=[];all_rows=[]
    for c in cases:
        qid=c["item_id"];g=gold[qid];prior=responses[c["old_call"]];fresh=responses[c["fresh_call"]];patch=responses[c["delta_call"]]
        def chunks(prefix,call):
            snippets=prompts[c[call]]["passages"]
            return [dict(chunk_id=u+"#"+k.rsplit(".",1)[1],doc_id=u,version=ev,text=p["text"]) for u,k,ev,p in zip(c[prefix+'_urls'],c[prefix+'_chunks'],c[prefix+'_docids'],snippets,strict=True)]
        old=chunks("old","old_call");cur=chunks("new","fresh_call");versions={url:v for url,(_,v) in index.view(c['new_at'])[3].items()}
        qualified=usable(prior["answer"]) and prior["explicit_source_valid"]
        actions={}
        for name,kind in armkind.items():
            tick=time.perf_counter();why=""
            if kind in ("keep","fresh","event"):
                act=kind
            elif kind=="hash":act="keep" if qualified and c["old_chunks"]==c["new_chunks"] else "fresh"
            elif kind=="cache_sense":
                rc=ctrl.route(kind,prior['answer'],old,cur,1.,c["event_to_query_cosine"],admitted=qualified)
                why=rc.reason;act=rc.action
                if act=="verify":
                    if name=="cache_sense_warning":act="keep"
                    else:act=ctrl.route("grounded_cache",prior['answer'],old,cur,1.,admitted=qualified).action
            elif kind=="grounded_cache":v=ctrl.route(kind,prior['answer'],old,cur,1.,admitted=qualified);why=v.reason;act=v.action
            else:
                v=ctrl.route(kind,prior['answer'],old,cur,1.,admitted=qualified,exact_query_match=True,current_doc_versions=versions)
                why=v.reason;act=v.action
            route_s=time.perf_counter()-tick
            chosen={"keep":prior,"fresh":fresh,"event":patch}[act]
            actions[name]=dict(action=act,reason=why,answer=chosen['answer'])
            out=results[name];out['requests']+=1;out['gen_calls']+=int(act!="keep");out['gate_s']+=route_s
            if act!="keep":out['batch_allocated_gen_s']+=chosen['batch_model_s']/chosen['batch_n']
            if g['old']['status']!='unique' or g['new']['status']!='unique':continue
            oldcheck=correct(prior['answer'],g['old']);keep=correct(prior['answer'],g['new']);fully=correct(fresh['answer'],g['new']);got=correct(chosen['answer'],g['new'])
            out.update(dict(graded=1,correct=int(got),stale_kept=int(act=="keep" and oldcheck and not keep),
                            fixed=int(not keep and got),regressed=int(keep and not got),
                            stale_servable_by_fresh=int(act=="keep" and oldcheck and not keep and fully)))
        decisions.append(dict(item_id=qid,states=actions))
    for k,v in results.items():v["accuracy"]=v["correct"]/v["graded"]
    dst=loc/("score_"+reader);dst.mkdir(exist_ok=True);write(dst/"decisions.json",decisions,immutable=True)
    write(dst/"metrics.json",dict(arms=results,implementation_sha256=sha(RUN/"reviews/code/cache_baselines.py"),
          decisions_sha256=sha(dst/"decisions.json"),counted_cost="gates and measured generation allocated by actual batch. Index/prefill/clock and repeated-query demand are required for a deployment result.",
          important="Same native question both timestamps, similarity=1. CacheSense warning means original old answer still served; checked variant pays fresh-retrieval validation when flagged. Exact FinCache is an adaptation to forecasted retrieval dependence, not the authors' finance trace."),immutable=True)
    print({k:(v['correct'],v['graded'],v['gen_calls'],v['stale_servable_by_fresh']) for k,v in results.items()})


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--panel",choices=("pilot","all"),default="pilot");ap.add_argument("--reader",default="small")
    a=ap.parse_args();report(a.panel,a.reader)
