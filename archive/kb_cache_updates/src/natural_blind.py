"""Blind full-task assessment. Researchers' reference answers never enter generation."""
import hashlib
import json
import os
from build_cases import jl
from study import DESIGN,DEV,RUN,finished,protocol,read,relative,sha,write


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def main():
    if os.environ.get('WITNESS_STAGE')!='natural_full_blind':raise PermissionError('Budgeted CPU job')
    protocol();finished('natural_full_support_large')
    root=DEV/'natural_pandas';reader=root/'full_large';cert=read(reader/'SEALED.json')
    if sha(reader/'responses.jsonl')!=cert['responses_sha256']:raise ValueError('Missing complete natural replies')
    prereg=DESIGN/'natural_full_blind_review.json';rr=read(prereg)
    rubric_file=RUN/'reviews/theory/natural_pandas_case_rubrics.json'
    if sha(rubric_file)!=rr['original_rubrics'] or sha(root/'questions.jsonl')!=rr['input']:raise ValueError('Frozen review inputs differ')
    rubrics=read(rubric_file);rub={str(x['id']):x for x in rubrics['cases']}
    current={x['qid']:x for x in jl(root/'questions.jsonl')}
    results=jl(reader/'responses.jsonl')
    extra=[]
    for r in results:
        if r['when']=='old' and r['arm'] in ('fresh','with_observation'):
            extra.append({**r,'when':'new','arm':'retain_'+r['arm']})
    qs={i:{} for i in current};mapping=[];editions={'old':'2.3.3','new':'3.0.3'}
    for r in results+extra:
        i=r['qid'];edition=editions[r['when']]
        item=dict(question_id=i,target=edition,answer=r['answer'])
        opaque=digest(['complete-public-question-grading-v1',item])[:20]
        qs[i][opaque]=dict(id=opaque,target=edition,answer=r['answer'])
        mapping.append(dict(id=opaque,qid=i,arm=r['arm'],when=r['when']))
    out=root/'blinded';out.mkdir(exist_ok=True)
    files={}
    for i,items in qs.items():
        rr=rub[i]
        # A rater may consult the pre-registered authority locators. The answer
        # generator did not have access to these per-question reference rubrics.
        case=dict(original_question=current[i]['question'],source=current[i]['public_source'],
            intended_task=rr['intent'],historical_context=rr['historical_context'],required=rr['must_include'],
            critical_errors=rr['critical_errors'],unresolved=rr['unresolved'],source_locators=rr['sources'],
            official_sources={k:rubrics['official_sources'][k] for k in rr['sources'] if k in rubrics['official_sources']} if isinstance(rubrics['official_sources'],dict) else {},
            note='This is a replay for an explicitly specified target release. Distinguish actual support for the whole practical request, a component-only observation, wrong advice and an unverified component. Do not rate an answer more highly for claiming an experiment.',
            replies=[items[k] for k in sorted(items)])
        path=out/(i+'.json');write(path,case,immutable=True);files[path.name]=sha(path)
    write(out/'scoring_map.json',mapping,immutable=True)
    write(out/'receipt.json',dict(files=files,release_by_phase=editions,independent_review=sha(prereg),rubric_sha256=sha(rubric_file),
        generated_sha256=sha(reader/'responses.jsonl'),unlabelled_replies=sum(len(v) for v in qs.values()),
        map_sha256=sha(out/'scoring_map.json'),methods_hidden=True),immutable=True)
    print(len(qs),len(mapping),sum(len(v) for v in qs.values()))


if __name__=='__main__':main()
