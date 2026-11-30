"""A real versioned execution baseline: translate a support request, never execute model code."""
import argparse
import json
import os
import re
import time
from build_cases import jl
from reader import model_dir
from study import DEV,WS,protocol,read,sha,write


SYSTEM="""Translate a natural-language pandas support request to one bounded observation plan. Do not answer the question and do not write code.
Use exactly one JSON object {"operator":string,"version":"auto" or "2.3.3" or "3.0.3","args":object}. Use "auto" unless the question explicitly requires one exact version. Copy the literal input values and all explicit options. Each operator has exactly the fields shown:
select_and_set: {"mode":"read_from_parent"|"view"|"deepcopy"|"direct_loc","index":integer,"value":scalar,"initial":[scalars]}. Use read_from_parent if a selected Series is mutated and the request asks about the original DataFrame, view when asking about the selected Series, deepcopy only for an explicit deep copy, direct_loc when the original frame is mutated directly.
category_counts: {"values":[actual rows including repeats],"categories":[all declared category labels],"observed":"default"|true|false}. With no explicit argument use "default".
column_in_apply: {"include_groups":"default"|true|false,"column":"grouping column name"}. It measures whether a GroupBy.apply callback receives its grouping column or the call raises an error.
series_type_missing: {"values":[scalars],"dtype":"default"|"object"|"string"}. The observation includes the Series dtype and its first missing scalar.
cast_str_is_missing: {"values":[scalars],"index":integer}. The input is an object Series converted to str, observed with isna; encode a missing np.nan as null. In the other operations JSON null represents None.
JSON scalar types are numbers, booleans, null and short strings; indices are zero-based. If the question cannot be represented faithfully respond {"operator":"fallback","version":"auto","args":{}}. Output only JSON."""
EXAMPLES=[
  ("I took a column that starts with 6 and 9. I wrote 21 to the second item in the object returned by the selection. What is the second value in the original table?",
   {"operator":"select_and_set","version":"auto","args":{"mode":"read_from_parent","index":1,"value":21,"initial":[6,9]}}),
  ("On pandas 2.3.3 our tier column has possible values red and blue. Both rows are red. I set observed=True. What counts does groupby return?",
   {"operator":"category_counts","version":"2.3.3","args":{"values":["red","red"],"categories":["red","blue"],"observed":True}})
]


def parse(text):
    for m in re.finditer(r"\{",text):
        try:
            x,_=json.JSONDecoder().raw_decode(text[m.start():])
        except ValueError:
            continue
        if isinstance(x,dict) and "operator" in x:
            return x
    return {"operator":"fallback","version":"auto","args":{}}


def main(size):
    if os.environ.get("WITNESS_STAGE")!="pandas_compile_safeplans_"+size or os.environ.get("KB_JOB_KIND")!="gpu":raise PermissionError("GPU supervisor only")
    protocol()
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx
    loc=model_dir(size);model,tok=load(str(loc));root=DEV/'software_questions';source=root/'requests.jsonl'
    if sha(source)!=read(root/'inputs.json')['requests_sha256']:raise ValueError("Question-only inputs changed")
    qs=jl(source);messages=[dict(role="system",content=SYSTEM)]
    for q,a in EXAMPLES:messages.extend([dict(role="user",content=q),dict(role="assistant",content=json.dumps(a))])
    measured=[];rows=[]
    for idx in range(0,len(qs),4):
        group=qs[idx:idx+4];start=time.perf_counter()
        ids=[tok.apply_chat_template([*messages,dict(role="user",content=q["question"])],tokenize=True,add_generation_prompt=True,enable_thinking=False) for q in group]
        encode_s=time.perf_counter()-start;start=time.perf_counter()
        result=batch_generate(model,tok,ids,max_tokens=150,sampler=make_sampler(temp=0.),return_token_ids=True,
                  verbose=False,prefill_batch_size=4,completion_batch_size=4,prefill_step_size=1024)
        mx.synchronize();wall=time.perf_counter()-start
        for q,p,txt,emitted in zip(group,ids,result.texts,result.token_ids,strict=True):
            rows.append(dict(qid=q['qid'],plan=parse(txt)));measured.append(dict(qid=q["qid"],raw=txt,
                      input_tokens=len(p),output_tokens=len(emitted),encode_s=encode_s/len(group),model_s=wall/len(group)))
    out=DEV/('software_safeplans_'+size)
    out.mkdir(exist_ok=True)
    with (out/'plans.jsonl').open('x') as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False)+"\n")
    write(out/'admission.json',dict(rows=measured,model_s=sum(v["model_s"] for v in measured),encode_s=sum(v['encode_s'] for v in measured),
         plan_sha256=sha(out/'plans.jsonl'),questions_sha256=sha(source),script_sha256=sha(WS/'src/compile_safeplans.py'),
         note="Compiled from the literal request and the public finite operator schema. Failed or invalid plans fall back and are billed."),
         immutable=True)
    print(len(rows),sum(v["model_s"] for v in measured))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--size',choices=('small','large'),default='large')
    main(p.parse_args().size)
