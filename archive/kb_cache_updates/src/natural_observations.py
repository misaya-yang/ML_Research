"""Compile a bounded, explicitly partial observation from a public support request."""
import argparse
import json
import os
import re
import time
from build_cases import jl
from compile_safeplans import SYSTEM,parse
from explicit_bindings import conserve
from reader import model_dir
from study import DEV,RUN,WS,finished,protocol,read,sha,write


ADDITIONAL="""The full request may ask for advice, an explanation or a migration. You may check ONE genuinely relevant subquestion with the registered operators.
Give JSON with keys plan, observable, limitation, input_basis and quote. plan uses exactly the operator schema above. observable says what the result measures. limitation states what part of the actual request remains outside it.
input_basis is literal when the input and operation match the question, reduced when using a smaller or substitute example, and unavailable when there is no faithful check. quote is a short exact substring of the user's question that identifies the operation; do not invent the quote.
If a version number refers to the historic report or a prospective version, the repeat experiment sets the active library at deployment; use auto unless the user makes the installed runtime a binding condition. Do not return a claimed answer."""


def unpack(text,q,fields):
    fallback=dict(operator='fallback',version='auto',args={})
    for m in re.finditer(r'\{',text):
        try:d,_=json.JSONDecoder().raw_decode(text[m.start():])
        except ValueError:continue
        if not isinstance(d,dict) or not isinstance(d.get('plan'),dict):continue
        if not all(isinstance(d.get(f),str) for f in ('observable','limitation','input_basis','quote')):continue
        quote=d['quote'].strip();basis=d['input_basis'].casefold().strip()
        if basis not in ('literal','reduced') or not quote or quote not in q:
            return fallback,dict(status='fallback',reason='unverifiable quotation or unsupported input basis')
        plan,corrections=conserve(q,d['plan'],fields)
        return plan,dict(status='candidate',observable=d['observable'],limitation=d['limitation'],input_basis=basis,quote=quote,corrections=corrections)
    return fallback,dict(status='fallback',reason='invalid structured response')


def run(size):
    if os.environ.get('WITNESS_STAGE')!='natural_observation_plans_'+size or os.environ.get('KB_JOB_KIND')!='gpu':
        raise PermissionError('Supervised GPU stage only')
    protocol();finished('natural_pandas_intake')
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx
    b=DEV/'natural_pandas';qpath=b/'questions.jsonl'
    if sha(qpath)!=read(b/'source_receipt.json')['output_sha256']:raise ValueError('Natural input changed')
    fields=read(RUN/'reviews/code/spec.json')['operator_args']
    loc=model_dir(size);load_at=time.perf_counter();model,tok=load(str(loc));load_s=time.perf_counter()-load_at
    qs=jl(qpath);rows=[];plans=[]
    for start in range(0,len(qs),2):
        pack=qs[start:start+2];tick=time.perf_counter()
        prompts=[tok.apply_chat_template([dict(role='system',content=SYSTEM+'\n'+ADDITIONAL),
                 dict(role='user',content=x['question'])],tokenize=True,add_generation_prompt=True,enable_thinking=False) for x in pack]
        if max(map(len,prompts))>7100:raise ValueError('Natural request requires a longer validated context')
        enc=time.perf_counter()-tick;tick=time.perf_counter()
        ans=batch_generate(model,tok,prompts,max_tokens=320,sampler=make_sampler(temp=0.),return_token_ids=True,verbose=False,
            completion_batch_size=2,prefill_batch_size=2,prefill_step_size=1024)
        mx.synchronize();wall=time.perf_counter()-tick
        for x,ids,txt,emitted in zip(pack,prompts,ans.texts,ans.token_ids,strict=True):
            plan,note=unpack(txt,x['question'],fields)
            plans.append(dict(qid=x['qid'],plan=plan));rows.append(dict(qid=x['qid'],support=note,raw=txt,
                cost_s=wall/len(pack),encode_s=enc/len(pack),input_tokens=len(ids),output_tokens=len(emitted)))
    out=b/('observations_'+size);out.mkdir(exist_ok=True);fp=out/'plans.jsonl'
    with fp.open('x') as f:
        for v in plans:f.write(json.dumps(v,ensure_ascii=False)+'\n')
    write(out/'admission.json',dict(rows=rows,plan_sha256=sha(fp),questions_sha256=sha(qpath),
        code_sha256=sha(WS/'src/natural_observations.py'),model_load_s=load_s,
        note='Model-generated observation plans, no evaluated answer, annotated rubric or published recommended fix is an input. A reduced observation alone is never a full answer.'),immutable=True)
    print(len(qs),sum(p['plan']['operator']!='fallback' for p in plans))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--size',choices=('small','large'),default='large')
    run(p.parse_args().size)
