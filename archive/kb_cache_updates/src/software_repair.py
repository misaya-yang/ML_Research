"""Compare direct use of a documentation change with a once-read shared scope rule."""
import argparse
import hashlib
import importlib.util
import json
import os
from build_cases import jl
from retrieval import SnapshotIndex
from study import DEV, RUN, WS, finished, protocol, read, sha, write


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def request(question,clock,passages,prior=None):
    row=dict(question=question,asof=clock[:10],passages=passages)
    if prior is not None:row["prior_answer"]=prior
    return dict(id=digest(row),**row)


def dump(path,rows):
    with path.open("x") as f:
        for _,v in sorted(rows.items()):f.write(json.dumps(v,ensure_ascii=False)+"\n")


def dossier(size):
    main=DEV/"pandas_docs";out=main/("repair_"+size);out.mkdir(exist_ok=True)
    finished("pandas_docs_build");finished("pandas_reader_"+size)
    modfile=RUN/"reviews/data/pandas_docs.py"
    spec=importlib.util.spec_from_file_location("pandas_source",modfile);ds=importlib.util.module_from_spec(spec);spec.loader.exec_module(ds)
    cert=ds.verify_archive(read(ds.PLAN));docs=ds.make_documents(cert)
    notes=[d for d in docs if d["source_name"].startswith("whatsnew/") and d["version"] in ("3.0.0","3.0.3")]
    index=SnapshotIndex(notes)
    natural={r['qid']:r['question'] for r in jl(DEV/'software_questions/requests.jsonl')}
    old_inputs={r['id']:r for r in jl(main/'requests.jsonl')}
    gen=main/("reader_"+size)
    if read(gen/'SEALED.json')['rows_sha256']!=sha(gen/'rows.jsonl'):raise ValueError("Reader outcome seal")
    past_ids={r['controls']['old_version_aware']['call'] for r in read(main/'cases.json')}
    past={r['id']:r for r in jl(gen/'rows.jsonl') if r['id'] in past_ids}
    cases=[];compiles={}
    for c in read(main/'cases.json'):
        i=c['qid'];q=natural[i];current=c['controls']['current_version_aware'];asof=current['asof_utc']
        oldid=c['controls']['old_version_aware']['call'];old=past[oldid]
        # Pinning is visible in the user's own request. It is a common strong baseline.
        pinned=bool(c['explicit_version_cues'] and current['eligible_versions']==['2.3.3'])
        current_passages=old_inputs[current['call']]['passages']
        hits=index.rank(q,asof,k=6)
        chosen=[];seen=set()
        for n,s in hits:
            item=index.items[n];h=digest(item['text'])
            if h in seen:continue
            seen.add(h);doc=index.documents[item['event']]
            chosen.append(dict(key=h,version=doc['version'],section=doc['section'],source_name=doc['source_name'],
                passage=dict(id="R"+h[:10],date=item['date'][:10],text="Official pandas "+doc['version']+" release note. "+item['text'])))
            if len(chosen)==2:break
        for evidence in chosen:
            p=evidence['passage']
            ruleq=("Which behavior changed in this release note, for which exact inputs, flags and versions? "
                   "State the old and new behavior, and list explicit exceptions. If the paragraph contains no such rule, answer UNKNOWN. "
                   "Keep the named API and conditions; do not guess beyond the text.")
            x=request(ruleq,asof,[p]);compiles[x['id']]=x
            evidence['compile_call']=x['id']
        cases.append(dict(qid=i,question=q,asof=asof,old_call=oldid,old_answer=old['answer'],
                          old_available=old_inputs[oldid]['passages'][:1],current=current_passages,notes=chosen,
                          pinned=pinned,context=old_inputs[current['call']]['question']))
    dump(out/'compilations.jsonl',compiles)
    write(out/'dossier.json',cases,immutable=True)
    write(out/'dossier_receipt.json',dict(cases=len(cases),unique_rule_reads=len(compiles),source_corpus_receipt=sha(main/'receipt.json'),
         questions_sha256=sha(DEV/'software_questions/requests.jsonl'),source_sha256=sha(modfile),bank_sha256=sha(gen/'SEALED.json'),
         compiler_inputs=sha(out/'compilations.jsonl'),dossier=sha(out/'dossier.json'),
         note="Only historical generated answers were read for decision making. Rule compilation is independent of the pending question; the candidate documents are retrieved by question."),immutable=True)


def repairs(size):
    main=DEV/'pandas_docs';out=main/("repair_"+size)
    finished("pandas_compile_"+size)
    src=out/'compiled'
    if read(src/'SEALED.json')['rows_sha256']!=sha(src/'rows.jsonl'):raise ValueError("Shared rule bank has no valid seal")
    comp={r['id']:r for r in jl(src/'rows.jsonl')}
    requests={};cases=[]
    for r in read(out/'dossier.json'):
        rules=[];new_notes=[]
        for item in r['notes']:
            model=comp[item['compile_call']];raw=item['passage'];new_notes.append(raw)
            if model['explicit_source_valid'] and model['cited']==raw['id'] and model['answer'].strip().upper()!="UNKNOWN":
                rules.append(dict(id=raw['id'],date=raw['date'],text="Summary of official release note for pandas "+item['version']
                      +" in "+item['section']+". "+model['answer']))
        cur=[{**p,"id":"C"+p['id']} for p in r['current'][:2]]
        before=[{**p,"id":"O"+p['id']} for p in r['old_available']]
        instruction=(" Apply only changes whose version, flags and input conditions fit this question. "
             "An explicit version or parameter can preserve the old behavior; a removed explicit parameter can also become an error. "
             "Work out the requested return value on the provided input. Give only the final short answer and supporting source.")
        q=r['context']+instruction;date=r['asof'];old=r['old_answer']
        controls={}
        menus=(('raw_changes_no_cache',new_notes+cur,None),('raw_changes_with_cache',new_notes+cur,old),
               ('raw_changes_paired',new_notes+cur[:1]+before,old),('compiled_changes',rules+cur,old))
        for name,docs,prior in menus:
            x=request(q,date,docs,prior);requests[x['id']]=x;controls[name]=x['id']
        controls['compiled_with_version_pinning']=r['old_call'] if r['pinned'] else controls['compiled_changes']
        cases.append(dict(qid=r['qid'],controls=controls,pinned=r['pinned'],rule_ids=[x['compile_call'] for x in r['notes']]))
    dump(out/'requests.jsonl',requests)
    write(out/'cases.json',cases,immutable=True)
    write(out/'input_receipt.json',dict(cases=len(cases),new_answer_calls=len(requests),requests=sha(out/'requests.jsonl'),cases_sha256=sha(out/'cases.json'),
        compiler_sha=sha(src/'SEALED.json'),script_sha=sha(WS/'src/software_repair.py'),
        applicability="Mechanism development on one documented release; compilation and fallbacks must be fully charged."),immutable=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=('dossier','repairs'));ap.add_argument('--size',choices=('large','small'),default='large')
    a=ap.parse_args()
    if os.environ.get('WITNESS_STAGE')!=f'pandas_{a.action}_{a.size}':raise PermissionError("Register CPU stage")
    protocol();(dossier if a.action=='dossier' else repairs)(a.size)
