"""Possible evidence checks for the scheduled FAQ stream, indexed by actual cache age.

Evidence and the claim come from the question, article archive and observation
clocks. The bank enumerates counterfactual checks. A deployed policy is billed only
for checks it uses, with an explicit choice about memoizing identical results.
"""
import argparse
import os
import time
from collections import defaultdict

from build_cases import jl
from retrieval import SnapshotIndex
from slot_probe import grammar
from study import DEV, WS, finished, protocol, read, sha, write
from support_probe import assertion, key, model_run, operation_search


def main(grade):
    if os.environ.get('WITNESS_STAGE')!='calendar_support_'+grade:
        raise PermissionError("Supervised calendar CPU stage only")
    protocol();finished("dense_index_calendar");finished("build_calendar_"+grade)
    if not (DEV/"pilot/support_small/synthetic.json").is_file() or not read(DEV/"pilot/support_small/synthetic.json")["correct"]:
        raise ValueError("Only the direction-checked NLI verifier can be used")
    base=DEV/("calendar_"+grade)
    items=read(base/"cases.json")
    ids=set(read(DEV/'dense_calendar/index.json')['document_ids'])
    docs=[d for d in jl(DEV/'calendar/calendar_documents.jsonl') if d['event_id'] in ids]
    tic=time.perf_counter();idx=SnapshotIndex(docs);index_s=time.perf_counter()-tic
    req={};uses=[];searches={};when=sorted({v['t1'] for v in items})
    def rank(q,t,after):
        k=key([q,t,after])
        if k not in searches:
            tic=time.perf_counter();res=idx.rank(q,t,after=after)
            searches[k]=dict(hits=res,cost_s=time.perf_counter()-tic)
        return k,searches[k]['hits']
    for row in items:
        q=row['question'];t=row['t1'];plan=grammar(q)
        hyp=assertion(q,plan,None)
        pasts=[p for p in when if p<t]
        arms={}
        if hyp and plan.get("tested"):
            for past in pasts:
                views={}
                definitions=(("previous",q,past,None),("current",q,t,None),("direct",q,t,past),
                             ("neutral",plan["lookup"],t,past),("obligation",operation_search(q,plan),t,past))
                for name,lookup,asof,after in definitions:
                    searchid,hits=rank(lookup,asof,after)
                    data=[]
                    for i,s in hits:
                        d=idx.items[i];pair=(d['text'],hyp);pk=key(pair);req[pk]=pair
                        data.append(dict(pair=pk,passage_id=d["id"],version=d['event'],date=d['date'],score=s))
                    views[name]=dict(hits=data,search=searchid)
                arms[past]=views
        uses.append(dict(item_id=row["item_id"],qid=row["qid"],date=t,plan=plan,assertion=hyp,
                         by_previous_admission=arms))
    scores,cost=model_run(req)
    out=base/'support'
    write(out/"outcomes.json",dict(rows=uses,scores=scores,cost=cost,
        searches={k:v['cost_s'] for k,v in searches.items()},index_s=index_s,source_cases=sha(base/"cases.json"),
        source_sha=sha(WS/'src/calendar_support_bank.py'),
        note="Date-conditioned source checks for binary membership/role QA. Other requests and misses remain in the evaluation and use identical baseline actions."),immutable=True)
    print(len(req),len(items),cost["model_s"])


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--grade',choices=('pilot','all'),default='pilot')
    main(ap.parse_args().grade)
