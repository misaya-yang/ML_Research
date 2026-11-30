"""Bind actual support requests, local cache admissions and official release changes."""
import os
from pathlib import Path
from build_cases import jl
from software_evidence import natural_references, observed
from software_grade import interpret
from study import DESIGN,DEV,INPUT,RUN,WS,finished,protocol,read,relative,sha,write


def anchor(path,start,end):
    meta=read(path.with_name(path.name+'.receipt.json'))
    if sha(path)!=meta['sha256']:raise ValueError('Official text changed')
    excerpt='\n'.join(path.read_text().splitlines()[start-1:end])
    return dict(file=relative(path),url=meta['url'],sha256=meta['sha256'],lines=[start,end],excerpt=excerpt,
                original_retrieved_utc=meta['retrieved_utc'])


def run():
    if os.environ.get('WITNESS_STAGE')!='pandas_g0_witnesses':raise PermissionError("Supervised G0 evidence stage")
    protocol();finished('pandas_dev_oracle');finished('pandas_reader_large');finished('pandas_field_plans_call');finished('pandas_evidence_consensus')
    root=DEV/'pandas_docs';qdir=DEV/'software_safeplans_large'
    reference=natural_references()
    q={r['qid']:r['question'] for r in jl(DEV/'software_questions/requests.jsonl')}
    cases={r['qid']:r for r in read(root/'cases.json')}
    rag={r['id']:r for r in jl(root/'reader_large/rows.jsonl')}
    compiled={r['qid']:r for r in read(qdir/'admission.json')['rows']}
    typed={r['qid']:r for r in jl(qdir/'call_results.jsonl')}
    results=read(DEV/'software_solution/results.json')
    sources=read(root/'receipt.json');clocks=sources['source_release_times_utc']
    official=INPUT/'pandas_docs/raw';major=official/'3.0.0/whatsnew/v3.0.0.rst'
    clauses={
        'copy_on_write': [anchor(official/'2.3.3/user_guide/copy_on_write.rst',28,43),anchor(major,86,95)],
        'categorical_observed':[anchor(official/'2.3.3/user_guide/groupby.rst',1310,1323),anchor(major,1025,1025),
            anchor(official/'3.0.3/user_guide/groupby.rst',1328,1349)]}
    designated={'cow_subset_update':'copy_on_write','observed_unused_default':'categorical_observed',
                'observed_false_pinned_parameter':'categorical_observed','cow_explicit_deep_copy':'copy_on_write'}
    witnesses=[];score=0;nold=0;stale=0;fixed=0;hurt=0
    for i,z in reference.items():
        tr=typed[i];a0,a1=(observed(tr,t) for t in ('old','new'))
        g0,g1=z['old']['value'],z['new']['value']
        old_ok=interpret(a0)==interpret(g0);now_ok=interpret(a1)==interpret(g1)
        keep=interpret(a0)==interpret(g1)
        score+=now_ok;nold+=old_ok;stale+=old_ok and not keep;fixed+=old_ok and not keep and now_ok;hurt+=keep and not now_ok
        if z['item_id'] not in designated:continue
        c=cases[i];raw={}
        for name in ('old_version_aware','current_version_aware'):
            spec=c['controls'][name];model=rag[spec['call']]
            raw[name]=dict(call=spec['call'],asof_utc=spec['asof_utc'],raw=model['raw'],answer=model['answer'],
                citation=model['cited'],input_tokens=model['input_tokens'],output_tokens=model['output_tokens'],
                allocated_model_s=model['batch_model_s']/model['batch_n'],allocated_encode_s=model['batch_encode_s']/model['batch_n'],
                retrieval_search_ids=spec['search_ids'],actual_evidence=[dict(url=p['source_url'],sha256=p['source_sha256'],version=p['version'],reader_source_id=p['reader_source_id']) for p in spec['passages']])
        typemark=designated[z['item_id']]
        witnesses.append(dict(qid=i,developer_case=z['item_id'],question=q[i],historical_cache_admission=tr['old'],
           current_bound_evaluation=tr['new'],compiled_natural_question_plan=tr['plan'],
           compile_input_tokens=compiled[i]['input_tokens'],compile_output_tokens=compiled[i]['output_tokens'],
           compile_model_s=compiled[i]['model_s'],compile_encode_s=compiled[i]['encode_s'],
           old_cache_value=a0,new_value=a1,old_executed_truth=g0,new_executed_truth=g1,old_correct=old_ok,current_correct=now_ok,
           unchanged=interpret(g0)==interpret(g1),literal_authority=clauses[typemark],source_clocks=clocks,
           fresh_rag_inputs_and_outputs=raw,semantic_current_rag=results[i]['current_version_aware'],
           time_interpretation="Queries are a controlled replay at package availability. Original public tagged documents, actual package-version execution and retrieval timestamps are distinct."))
    if set(designated)!={v['developer_case'] for v in witnesses}:raise ValueError("Missing designated positive/negative controls")
    if not all(v['current_correct'] and v['old_correct'] for v in witnesses):raise ValueError("Controls failed at a registered endpoint")
    if sum(not v['unchanged'] for v in witnesses)<2 or not any(v['unchanged'] for v in witnesses):raise ValueError("No same-release stable control")
    out=DEV/'software_solution'
    write(out/'g0_witnesses.json',dict(cases=witnesses,controls_correct_new=score,controls_correct_old=nold,
          controls_total=len(typed),stale_old_correct=stale,repaired_stale=fixed,introduced_regressions=hurt,
          counterfactual_text_comparison=relative(out/'metrics.json'),
          provenance={relative(p):sha(p) for p in (qdir/'call_results.jsonl',qdir/'call_results.jsonl.receipt.json',
            qdir/'admission.json',DEV/'software_pandas_oracle/SEALED.json',root/'receipt.json',
            INPUT/'pandas_docs/receipt.json',root/'reader_large/SEALED.json',out/'results.json',WS/'src/software_witnesses.py')},
          scope="Release control verifies applicability on authored examples and real old/new artifacts. It does not estimate natural coverage. Punctuation and omitted-keyword binding were corrected on these development controls. The first witness attempt and all prior operating points remain archived."),
          immutable=True)
    print(len(witnesses),score,len(typed),fixed,hurt)


if __name__=='__main__':run()
