"""Retrieve a change by what would alter the cached result on the actual input.

Admission records see only the question, previous response and previously available
evidence. The sensitivity check has an equally priced ordinary expansion control.
All arms share the question, current corpus, retrieval and downstream reader.
"""
import argparse
import importlib.util
import json
import os
import time
from build_cases import jl
from software_repair import digest, dump, request
from study import DEV, RUN, WS, finished, protocol, read, sha, write


PROMPTS={
    "topic":("Write a short technical search query that retrieves documentation needed to answer this support question. "
             "Name the underlying behavior, function, object and relevant arguments. Include useful API synonyms. "
             "Use a single English phrase with at most 35 words."),
    "topic_alternative":("Write a second search query in the language a documentation maintainer would use when explaining this behavior. "
             "Focus on API behavior and exceptions. Return at most 35 English words."),
    "affect":("Imagine two versions of a library, preserving the user's exact input, explicit options, code and pinned version. "
             "What single documented behavioral change would switch the answer for this exact request? Give a concrete search query "
             "naming the hidden behavioral assumption, a possible replacement and the condition under which it matters. "
             "If a change of the default cannot alter this request, name what would have to change instead. At most 35 words."),
    "inert":("Give a nearby documentation change that would leave this particular cached answer correct because of a fixed argument, "
             "input property, version, or object the caller actually modifies. Make it a short search query specifying the guard. "
             "If you cannot identify one, return UNKNOWN. At most 35 words.")
}


def admiss(size):
    finished("pandas_reader_"+size)
    base=DEV/"pandas_docs";out=base/("admission_"+size);out.mkdir(exist_ok=True)
    qs={v['qid']:v['question'] for v in jl(DEV/'software_questions/requests.jsonl')}
    prompts={v['id']:v for v in jl(base/'requests.jsonl')}
    reader=base/("reader_"+size)
    if read(reader/'SEALED.json')['rows_sha256']!=sha(reader/'rows.jsonl'):raise ValueError("Old reader rows changed")
    rows=read(base/'cases.json');old_ids={r['controls']['old_version_aware']['call'] for r in rows}
    answers={v['id']:v for v in jl(reader/'rows.jsonl') if v['id'] in old_ids}
    outputs={};maps=[]
    for row in rows:
        qid=row['qid'];key=row['controls']['old_version_aware']['call'];old=prompts[key];ids={}
        for method,ask in PROMPTS.items():
            prompt=(ask+"\nThe following is an existing user request. Do not solve it or assume any later release.\n"
                    +qs[qid]+"\nCurrent recorded answer at cache admission: "+answers[key]['answer'])
            p=request(prompt,old['asof'],old['passages'][:2])
            outputs[p['id']]=p;ids[method]=p['id']
        maps.append(dict(qid=qid,old_call=key,queries=ids))
    dump(out/'admission.jsonl',outputs)
    write(out/'admission_cases.json',maps,immutable=True)
    write(out/'admission_receipt.json',dict(old_reader_sha=sha(reader/'SEALED.json'),inputs_sha=sha(out/'admission.jsonl'),
        map_sha=sha(out/'admission_cases.json'),phrase_prompt_sha=digest(PROMPTS),
        new_documents_or_answers_used=False),immutable=True)


def extra_terms(s):
    # Ignore the model's UNKNOWN response. Other content is retained, including bad
    # expansions; the downstream retrieval is responsible for its actual performance.
    return "" if s.strip().casefold() in ("","unknown","none") else " ".join(s.split()[:48])


def rank(size):
    finished("pandas_admission_reader_"+size)
    base=DEV/"pandas_docs";out=base/("admission_"+size)
    mod=RUN/"reviews/data/pandas_docs.py"
    spec=importlib.util.spec_from_file_location("pandas_docs_policy",mod);ds=importlib.util.module_from_spec(spec);spec.loader.exec_module(ds)
    plan=read(ds.PLAN);certificate=ds.verify_archive(plan);docs=ds.make_documents(certificate)
    tic=time.perf_counter();search=ds.Search(docs,plan);setup=time.perf_counter()-tic
    queries={v['qid']:v['question'] for v in jl(DEV/'software_questions/requests.jsonl')}
    baseline={v['qid']:v for v in read(base/'cases.json')}
    raw_prompts={v['id']:v for v in jl(base/'requests.jsonl')}
    reader=out/'plans'
    if read(reader/'SEALED.json')['rows_sha256']!=sha(reader/'rows.jsonl'):raise ValueError("Admission rows changed")
    phr={v['id']:v for v in jl(reader/'rows.jsonl')}
    current_clock=search.clock[plan['current_version']];rows=[];calls={};total_s=0.
    for case in read(out/'admission_cases.json'):
        qid=case['qid'];q=queries[qid];common=baseline[qid]['controls']['current_version_aware']
        editions=tuple(common['eligible_versions'])
        result={}
        lookups={k:extra_terms(phr[z]['answer']) for k,z in case['queries'].items()}
        query_variants={"raw":q,"expanded":lookups['topic'] or q,"affect":lookups['affect'] or q,
                        "topic_alternative":lookups['topic_alternative'] or q,"inert":lookups['inert'] or q}
        ranks={}
        clock=time.perf_counter()
        for name,query in query_variants.items():
            ranked,_=search.rank(query,current_clock,editions)
            ranks[name]=search.dedupe(ranked,limit=16)
        def combine(names,contrast=None):
            scores={};row_by={}
            for name in names:
                for j,v in enumerate(ranks[name]):
                    k=v['passage_id'];scores[k]=scores.get(k,0.)+1./(12+j);row_by[k]=v
            if contrast:
                for j,v in enumerate(ranks[contrast]):
                    k=v['passage_id']
                    if k in scores:scores[k]-=.5/(12+j)
            return search.dedupe([row_by[k] for k in sorted(scores,key=lambda z:(-scores[z],z))],limit=4)
        menus={"ordinary_expansion":combine(["raw","expanded"]),"two_expansions":combine(["expanded","topic_alternative"]),
               "single_counterfactual":combine(["raw","affect"]),"dual_counterfactual":combine(["raw","affect"],"inert")}
        total_s+=time.perf_counter()-clock
        for name,hits in menus.items():
            source=[]
            for j,h in enumerate(hits):
                d=search.passages[h['passage_id']]
                source.append(dict(id="D"+str(j+1),date=d['at'][:10],text="Official pandas documentation edition "+d['version']+" | "+d['source_name']+". "+d['text']))
            # Preserve the same final answer prompt as the version-aware control.
            x=request(raw_prompts[common['call']]['question'],current_clock,source)
            calls[x['id']]=x;result[name]=dict(call=x['id'],passages=[search.passages[v['passage_id']]['id'] for v in hits])
        rows.append(dict(qid=qid,controls=result,lookups=lookups,old_call=case['old_call']))
    dump(out/'requests.jsonl',calls);write(out/'cases.json',rows,immutable=True)
    write(out/'receipt.json',dict(cases=len(rows),calls=len(calls),requests_sha256=sha(out/'requests.jsonl'),case_sha256=sha(out/'cases.json'),
        code_sha256=sha(WS/'src/admission_repair.py'),index_setup_wall_s=setup,rank_wall_s=total_s,
        plan_receipt_sha256=sha(reader/'SEALED.json'),pricing="Admission generated the recorded ordinary or counterfactual queries; count each used plan, retrieval and selected read."),immutable=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=('build','rank'));ap.add_argument('--size',choices=('large','small'),default='large')
    a=ap.parse_args()
    if os.environ.get('WITNESS_STAGE')!=f'pandas_admission_{a.action}_{a.size}':raise PermissionError("Use the registered CPU job")
    protocol();(admiss if a.action=='build' else rank)(a.size)
