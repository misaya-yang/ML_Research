"""Conserve explicit argument and deployment bindings when compiling a support question."""
import argparse
import ast
import copy
import json
import os
import re
from build_cases import jl
from study import DEV, RUN, WS, finished, protocol, read, sha, write


VERSION=re.compile(r"(?<![\w.])(?:v)?(\d+\.\d+\.\d+)(?!\w|\.\d)",re.I)
LITERAL=re.compile(r"""(?<!\w)([A-Za-z_]\w*)\s*=\s*(True|False|None|object|string|["'][A-Za-z_0-9.-]+["'])(?!\w)""",re.I)
PIN=re.compile(r"\b(pinned|fixed|stays|stay|running|using|under|on pandas|with pandas|requires)\b",re.I)


def omitted_defaults(question,operator):
    optional={"category_counts":("groupby","observed"),"column_in_apply":("apply","include_groups"),
              "series_type_missing":("Series","dtype")}
    if operator not in optional:return set()
    function,keyword=optional[operator]
    # Parse complete, literal calls without executing them. An example with
    # **options has an unknown argument binding and cannot certify omission.
    matches=[]
    for m in re.finditer(r"\b"+function+r"\s*\(",question,re.I):
        for right in range(m.end(),min(len(question),m.start()+500)):
            if question[right]!=")":continue
            try:call=ast.parse(question[m.start():right+1],mode="eval").body
            except (ValueError,SyntaxError):continue
            if isinstance(call,ast.Call):
                matches.append({kw.arg for kw in call.keywords})
            break
    if matches and all(keyword not in keys and None not in keys for keys in matches):
        return {keyword}
    return set()


def conserve(question,plan,fields):
    fixed=copy.deepcopy(plan);edits=[]
    op=fixed.get("operator")
    if op not in fields or not isinstance(fixed.get("args"),dict):
        return {"operator":"fallback","version":"auto","args":{}},["unrepresentable planned operation"]
    versions={v for v in VERSION.findall(question)}
    if not versions:
        required="auto"
    elif len(versions)==1 and PIN.search(question):
        required=next(iter(versions))
        if required not in ("2.3.3","3.0.3"):
            return {"operator":"fallback","version":"auto","args":{}},["unavailable runtime explicitly requested"]
    else:
        return {"operator":"fallback","version":"auto","args":{}},["version comparison or unclear binding"]
    if fixed.get("version")!=required:
        fixed["version"]=required;edits.append("version")
    literals={}
    for name,raw in LITERAL.findall(question):
        if name not in fields[op]:
            continue
        lo=raw.casefold()
        v=True if lo=="true" else False if lo=="false" else None if lo=="none" else raw.strip("'\x22")
        if name in literals and literals[name]!=v:
            return {"operator":"fallback","version":"auto","args":{}},["conflicting explicit keyword values"]
        literals[name]=v
    for k,v in literals.items():
        if k not in fixed["args"] or fixed["args"][k]!=v:
            fixed["args"][k]=v;edits.append(k)
    for k in omitted_defaults(question,op)-literals.keys():
        if fixed['args'].get(k)!='default':
            fixed['args'][k]='default';edits.append("omitted "+k)
    return fixed,edits


def run(size):
    if os.environ.get("WITNESS_STAGE")!="pandas_preserve_call_bindings_"+size:raise PermissionError("Register CPU job")
    protocol();finished('pandas_compile_safeplans_'+size)
    spec=RUN/"reviews/code/spec.json";fields=read(spec)["operator_args"]
    base=DEV/('software_safeplans_'+size)
    questions={x['qid']:x['question'] for x in jl(DEV/'software_questions/requests.jsonl')}
    raw=jl(base/'plans.jsonl');rows=[];changes=[]
    for x in raw:
        fixed,edits=conserve(questions[x['qid']],x['plan'],fields)
        rows.append(dict(qid=x['qid'],plan=fixed))
        changes.append(dict(qid=x['qid'],changed=edits))
    with (base/'bound_calls.jsonl').open('x') as f:
        for x in rows:f.write(json.dumps(x,ensure_ascii=False)+'\n')
    write(base/'bindings_calls.json',dict(source_sha=sha(base/'plans.jsonl'),bound_sha=sha(base/'bound_calls.jsonl'),
        spec_sha=sha(spec),code_sha=sha(WS/'src/explicit_bindings.py'),changes=changes,
        discovery="The development compiler omitted an explicit flag and added an unrequested version to a real control. This is a developer intervention; generalization has not been evaluated."),
          immutable=True)
    print(len(rows),sum(bool(x['changed']) for x in changes))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument('--size',choices=('small','large'),default='large')
    run(p.parse_args().size)
