"""Independent answer transcription and executed-plan comparison on the software control."""
from collections import Counter, defaultdict
import hashlib
import os
from build_cases import jl
from software_grade import interpret
from study import DEV, RUN, finished, protocol, read, relative, sha, write


def natural_references():
    author=read(RUN/'reviews/code/software_probe_manifest.json')
    oracle={x['item_id']:x for x in jl(DEV/'software_pandas_oracle/gold.jsonl')}
    return {hashlib.sha256(('pandas-input-v1|'+r['question']).encode()).hexdigest():oracle[r['id']] for r in author['cases']}


def observed(r,when):
    obs=r.get(when) or {}
    if obs.get('exception_category'):
        return obs['exception_category']
    value=obs.get('value');op=(r.get('plan') or {}).get('operator')
    if not isinstance(value,dict):return None
    if op=='select_and_set':return value['value']['value']
    if op=='category_counts':return {str(g['label']['value']):g['count'] for g in value['groups']}
    if op=='column_in_apply':return value['sees_group_column']['value']
    if op=='cast_str_is_missing':return value['is_missing']['value']
    if op=='series_type_missing':
        for v in value['values']:
            if v['type'] in ('missing','null'):
                return {'dtype':value['dtype'],'missing_scalar':v.get('sentinel','None')}
    return None


def score():
    if os.environ.get('WITNESS_STAGE')!='pandas_evidence_consensus':raise PermissionError('Separate CPU scorer')
    protocol();finished('pandas_dev_oracle');finished('pandas_dev_plans');finished('pandas_binding_plans')
    base=DEV/'software_semantic_review'
    packet=base/'blinded.jsonl'
    cert=read(base/'receipt.json')
    if sha(packet)!=cert['sha256']:raise ValueError('Blinded packet changed')
    ids={x['id'] for x in jl(packet)}
    paths=[RUN/'reviews/summaries/software_transcription_a.jsonl',RUN/'reviews/prior_art/software_transcription_b.jsonl']
    raters=[{r['id']:r for r in jl(p)} for p in paths]
    if any(ids!=set(v) for v in raters):raise ValueError('Incomplete rater coverage')
    ref=natural_references()
    details=defaultdict(dict);results=defaultdict(Counter)
    def record(name,q,old,new,answer,consistent=True):
        r=ref[q];c=results[name];past=interpret(r['old']['value']);now=interpret(r['new']['value'])
        keep=old==now;start=old==past;ok=new==now and new is not None
        c['rows']+=1;c['correct']+=ok;c['initially_correct']+=start;c['previously_correct_then_stale']+=start and not keep
        c['initial_stale_repaired']+=start and not keep and ok;c['cached_right_broken']+=keep and not ok
        c['already_wrong_repaired']+=not start and not keep and ok;c['unresolved_output']+=new is None
        c['rater_agreement']+=consistent
        c['changed_case' if r['changed'] else 'stable_case']+=1
        c['changed_correct' if r['changed'] else 'stable_correct']+=ok
        details[q][name]=dict(value=answer,correct=ok,agreement=consistent)
    def extract(i):
        x,y=(z[i] for z in raters)
        v=[interpret(k['value']) if k['status']=='definite' else None for k in (x,y)]
        agree=x['status']==y['status'] and v[0]==v[1]
        return v[0] if agree else None, x['value'] if agree and x['status']=='definite' else None, agree
    mapping=read(base/'mapping_scoring_only.json')
    keyed=defaultdict(dict)
    for v in mapping:keyed[v['qid']][v['arm']]=v['id']
    for q,arms in keyed.items():
        old,_,_=extract(arms['old_version_aware'])
        for method,i in {**arms,'retained':arms['old_version_aware']}.items():
            if method.startswith('old_'):continue
            pred,val,agree=extract(i)
            record(method,q,old,pred,val,agree)
    work=DEV/'software_safeplans_large'
    plans={'compiled_runtime':work/'plan_results.jsonl','bound_runtime':work/'binding_compare/validated.jsonl'}
    for name,file in plans.items():
        for row in jl(file):
            q=row['qid'];old=observed(row,'old');new=observed(row,'new')
            record(name,q,interpret(old),interpret(new),new)
    out=DEV/'software_solution'
    dpaths=[packet,*paths,base/'mapping_scoring_only.json',*plans.values(),DEV/'software_pandas_oracle/SEALED.json']
    write(out/'results.json',dict(details),immutable=True)
    write(out/'metrics.json',dict(policies=results,independent_transcriptions=len(ids),
        rater_disagreements=sum(not extract(i)[2] for i in ids),sources={relative(p):sha(p) for p in dpaths},
        results_sha256=sha(out/'results.json'),
        scope="Single pandas major release, four semantics families and a five-operation development DSL. Typed local execution is a schema-aware strong baseline. Transcription raters are independent AI raters, not humans. Costs and generalization require separate reporting."),immutable=True)
    print({k:(v['correct'],v['rows'],v['initial_stale_repaired'],v['cached_right_broken']) for k,v in results.items()})


if __name__=='__main__':score()
