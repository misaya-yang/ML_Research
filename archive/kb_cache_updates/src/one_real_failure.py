"""Check a conventional fix for one documented failure before proposing a new method."""
import json
import os
import time
from build_cases import jl
from natural_support_reader import generate
from reader import model_dir
from study import DEV,DESIGN,WS,finished,protocol,read,sha,write


def main():
    if os.environ.get('WITNESS_STAGE')!='one_real_failure' or os.environ.get('KB_JOB_KIND')!='gpu':raise PermissionError('Registered local job')
    protocol();finished('natural_full_score');finished('natural_migration_witness')
    contract=read(DESIGN/'simple_feedback_case.json')
    qid=contract['qid'];root=DEV/'natural_pandas';trial=root/'ordinary_feedback_case';trial.mkdir(exist_ok=True)
    q=next(x['question'] for x in jl(root/'questions.jsonl') if x['qid']==qid)
    previous=next(x['answer'] for x in jl(root/'full_large/responses.jsonl') if x['qid']==qid and x['when']=='new' and x['arm']=='fresh')
    c=read(root/'contexts.json')['rows'][qid]['new'];docs=c['passages']
    # Only the failing call from the user's original code and the observable schema
    # of its implicit callback are visible. The validated replacement is excluded.
    witness=DEV/'natural_migration_witness';evidence={}
    for version in ('2.3.3','3.0.3'):
        src=witness/f'pandas_{version}.json';table=read(src)['probe_results']['original_requests']['value'][qid]
        evidence[version]={k:table[k] for k in ('misplaced_include_groups','implicit_callback_default','implicit_callback_false')}
    official='\n\n'.join(f"[{d['id']}] {d['section']}\n{d['text']}" for d in docs)
    generic=("Write one concise answer that a user can run, including one complete code block. Correct any error in the previous reply. "
             "Preserve the request's original output, including its columns and sampling behavior. Distinguish the original environment from the target." )
    inputs=[]
    for arm in ('plain_review','runtime_feedback'):
        pieces=["Target release: pandas 3.0.3.\nPublic question:\n"+q,"Official documents:\n"+official,"Previous generated reply:\n"+previous]
        if arm=='runtime_feedback':pieces.append("Observed diagnostic from local versions (no proposed solution):\n"+json.dumps(evidence,ensure_ascii=False))
        pieces.append(generic)
        inputs.append(dict(qid=qid,when='new',arm=arm,prompt='\n\n'.join(pieces),evidence_ids=[d['id'] for d in docs]))
    from mlx_lm import load
    start=time.perf_counter();model,tok=load(str(model_dir('large')));load_s=time.perf_counter()-start
    out=generate(model,tok,inputs)
    write(trial/'answers.json',out,immutable=True)
    write(trial/'inputs.json',inputs,immutable=True)
    write(trial/'SEALED.json',dict(contract_sha256=sha(DESIGN/'simple_feedback_case.json'),inputs_sha=sha(trial/'inputs.json'),
        answers_sha=sha(trial/'answers.json'),code_sha=sha(WS/'src/one_real_failure.py'),load_s=load_s,arms=len(out),
        scope="Two ordinary baselines after an observed developer failure, same model, same maximum output length and documentation. The supervised reference repair or grader is never used as a recovery answer. This is a single-case engineering check."),
        immutable=True)
    print(len(out))


if __name__=='__main__':main()
