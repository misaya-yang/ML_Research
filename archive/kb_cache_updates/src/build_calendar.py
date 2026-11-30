"""Prepare a scheduled replay independently of whether any query's answer changed."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
import time
from build_cases import jl
from retrieval import SnapshotIndex,add_first
from study import DESIGN,DEV,finished,protocol,read,sha,write,relative


def run(grade):
    if os.environ.get("WITNESS_STAGE")!="build_calendar_"+grade:raise PermissionError("CPU job only")
    protocol();finished("calendar_inputs")
    root=DEV/"calendar";manifest=read(DESIGN/"clark/dev.manifest.json");calendar=read(root/"calendar.json")
    allq=jl(root/"calendar_requests.jsonl");documents=jl(root/"calendar_documents.jsonl")
    bycomp=defaultdict(set)
    for e in manifest["episodes"]:bycomp[e["component_id"]].add(e["qid"])
    comp_hash=lambda key:hashlib.sha256(("cache-active-faq-calendar-dev-v1|"+key).encode()).digest()
    chosen=set();ncomp=0
    for comp in sorted(bycomp,key=comp_hash):
        chosen.update(bycomp[comp]);ncomp+=1
        if grade=="pilot" and len(chosen)>=96:break
    selected=[r for r in allq if r["qid"] in chosen]
    excluded_urls=set();excluded_text=set()
    for role in ("internal_holdout","temporal_reservoir"):
        metas=read(DESIGN/"clark"/(role+".manifest.json"))["documents"]
        for d in metas.values():
            excluded_urls.add(d["canonical_url"]);excluded_text.add(d["text_sha256"])
    clean=[v for v in documents if v["canonical_url"] not in excluded_urls and v["text_sha256"] not in excluded_text]
    tick=time.perf_counter();idx=SnapshotIndex(clean);build_s=time.perf_counter()-tick
    out=DEV/("calendar_"+grade);out.mkdir(exist_ok=True)
    calls={};state_rows=[]
    def request(q,date,hits):
        pieces=idx.passages(hits)
        rid=hashlib.sha256(json.dumps([q,date,pieces],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        calls[rid]=dict(id=rid,question=q,asof=date[:10],passages=pieces);return rid
    qs={}
    for r in selected:
        q=r["question"];d=r["t1"];t0=r["t0"];clock=time.perf_counter()
        top=idx.rank(q,d);t1=time.perf_counter()
        delta=idx.rank(q,d,after=t0) if t0 else top;t2=time.perf_counter()
        reg=request(q,d,top);aug=request(q,d,add_first(delta,top))
        qs[r["qid"]]=q
        state_rows.append(dict(item_id=r["item_id"],qid=r["qid"],question=q,t0=t0,t1=d,
                   component=next(k for k,v in bycomp.items() if r["qid"] in v),fresh_call=reg,delta_call=aug,
                   top=idx.ids(top),deltas=idx.ids(delta),scores=[v for i,v in top],delta_scores=[v for i,v in delta],
                   sources=[idx.items[i]["url"] for i,_ in top],source_hashes=[idx.items[i]['event'] for i,_ in top],
                   retrieval_s=t1-clock,delta_retrieval_s=t2-t1))
    dates=sorted({r["t1"] for r in selected})
    versions={d:{url:eid for url,(_,eid) in idx.view(d)[3].items()} for d in dates}
    write(out/"catalog.json",dict(versions=versions,tasks=qs,dates=dates,
        eligibility="Removed reserved source URLs and exact duplicate text hashes before constructing any development index."),immutable=True)
    write(out/"cases.json",state_rows,immutable=True)
    with (out/"requests.jsonl").open("x") as f:
        for key,v in sorted(calls.items()):f.write(json.dumps(v,ensure_ascii=False)+"\n")
    write(out/"inputs.json",dict(questions=len(qs),requests=len(selected),components=ncomp,distinct_lm_inputs=len(calls),total_public_articles=len(documents),
              development_visible_articles=len(clean),reserved_articles_excluded=len(documents)-len(clean),chunks=len(idx.items),index_build_s=build_s,
              requests_sha256=sha(out/"requests.jsonl"),cases_sha256=sha(out/"cases.json"),calendar_sha256=sha(root/"calendar.json"),
              scope="Scheduled repeated FAQs on fixed dates; no answer labels or linked source hints available to routing."),immutable=True)
    print(len(selected),len(calls),len(clean))


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--grade",choices=("pilot","all"),required=True)
    run(ap.parse_args().grade)
