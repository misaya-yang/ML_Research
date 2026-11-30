"""At admission, separate the fact to verify from the value a closed question tests."""
import argparse
import hashlib
import json
import os
import re
import time

from reader import model_dir
from study import DEV,WS,protocol,read,relative,sha,write

SYSTEM=("Make a maintenance plan for a cached question, solely from its wording. Identify the present fact that would settle it. "
        "For a yes/no question that tests a named value, replace that value with an open slot in a short value-neutral lookup. Keep the subject, relation, applicable role, jurisdiction, plan and dates. "
        "For set membership ask for all current values; do not assume that knowing one member rules out others. For an open question keep its meaning. "
        "If no such faithful projection exists, use fallback. Give JSON with keys mode (value, equal, member, fallback), lookup, tested and subject. No answers or commentary.")
EXAMPLES=[
("Is Ren the director of Polder Studio in its Canadian division?",{"mode":"equal","lookup":"Who currently directs the Canadian division of Polder Studio?","tested":"Ren","subject":"Polder Studio"}),
("Does the Harbor family pass include the night ferry on Sundays?",{"mode":"member","lookup":"Which services does the Harbor family pass cover on Sundays?","tested":"night ferry","subject":"Harbor family pass"}),
("Where is the Baden research office located?",{"mode":"value","lookup":"Where is the Baden research office located?","tested":"","subject":"Baden research office"})]


def parse(raw,q):
    for m in re.finditer(r"\{",raw):
        try:x,_=json.JSONDecoder().raw_decode(raw[m.start():])
        except ValueError:continue
        if not isinstance(x,dict):continue
        mode=x.get("mode");lookup=x.get("lookup");tested=x.get("tested","");subject=x.get("subject","")
        if mode not in ("value","equal","member","fallback") or not all(isinstance(v,str) for v in (lookup,tested,subject)):continue
        if mode=="value":
            return dict(mode=mode,lookup=q,tested="",subject=subject.strip(),valid=True)
        if mode in ("equal","member") and len(lookup.strip())>=8 and tested.strip() and tested.strip().casefold() in q.casefold():
            if tested.strip().casefold() not in lookup.casefold():
                return dict(mode=mode,lookup=lookup.strip(),tested=tested.strip(),subject=subject.strip(),valid=True)
    return dict(mode="fallback",lookup=q,tested="",subject="",valid=False)


def main():
    ap=argparse.ArgumentParser();ap.add_argument("--panel",choices=("pilot","all"),required=True);ap.add_argument("--size",choices=("small","large"),default="small")
    a=ap.parse_args()
    st="queryplan_"+a.panel+"_"+a.size
    if os.environ.get("WITNESS_STAGE")!=st or os.environ.get("KB_JOB_KIND")!="gpu":raise PermissionError("Use the registered GPU stage")
    protocol();from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx
    root=DEV/a.panel;inputs=read(root/"cases.json");qs={r["qid"]:r["question"] for r in inputs}
    loc=model_dir(a.size);model,tok=load(str(loc));n=6
    messages=[{"role":"system","content":SYSTEM}]
    for q,x in EXAMPLES:messages.extend([{"role":"user","content":q},{"role":"assistant","content":json.dumps(x,ensure_ascii=False)}])
    examples=sorted(qs);result={};cost=0.;nt=0;no=0
    for i in range(0,len(examples),n):
        ids=examples[i:i+n];tick=time.perf_counter()
        prompts=[tok.apply_chat_template([*messages,{"role":"user","content":qs[k]}],tokenize=True,add_generation_prompt=True,enable_thinking=False) for k in ids]
        out=batch_generate(model,tok,prompts,max_tokens=100,sampler=make_sampler(temp=0.),return_token_ids=True,verbose=False,completion_batch_size=n,prefill_batch_size=n)
        mx.synchronize();wall=time.perf_counter()-tick;cost+=wall
        for k,p,raw,t in zip(ids,prompts,out.texts,out.token_ids,strict=True):
            nt+=len(p);no+=len(t);result[k]=dict(q=qs[k],plan=parse(raw,qs[k]),raw=raw,input_tokens=len(p),output_tokens=len(t),batch_s=wall,batch_size=len(ids))
    path=root/("plans_"+a.size+".json")
    write(path,dict(plans=result,model=relative(loc),input_sha=sha(root/"cases.json"),script_sha=sha(WS/"src/compile_queries.py"),
          training=False,used_gold=False,used_future_articles=False,admission_model_s=cost,input_tokens=nt,output_tokens=no),immutable=True)
    print(json.dumps(dict(plans=len(result),modes={m:sum(r['plan']['mode']==m for r in result.values()) for m in ('value','equal','member','fallback')},wall_s=cost)))


if __name__=="__main__":main()
