"""Compute answer-maintenance actions from sealed model outputs and contemporaneous passages."""
import argparse
from collections import Counter
import json
import os
import re
from build_cases import jl
from score_cases import norm
from study import DEV,finished,protocol,read,relative,sha,write


def literal_match(a,b):
    a=norm(a);b=norm(b)
    if not a or not b:return False
    if a==b:return True
    # Scale aliases conservatively. An entity-specific head can be shorter than a
    # grammatical designation; one generic token, a numeral conflict, or overlap alone never suffices.
    x=a.split();y=b.split()
    if re.findall(r'\d+',a)!=re.findall(r'\d+',b):return False
    shorter,longer=(x,y) if len(x)<=len(y) else (y,x)
    return len(shorter)>=2 and len(shorter)/len(longer)>=.45 and any(longer[i:i+len(shorter)]==shorter for i in range(len(longer)-len(shorter)+1))


def projected(plan,row):
    a=row["answer"]
    if plan.get("mode") in ("value","fallback",None):return a
    if not norm(a) or norm(a) in ("unknown","no answer","none"):return "UNKNOWN"
    return "Yes" if literal_match(plan["tested"],a) else "No"


def citation_passage(response,prompt):
    return next((v for v in prompt["passages"] if v["id"]==response["cited"]),None)


def run(panel,planner,reader):
    stage="slotactions_"+panel+"_"+planner+"_"+reader
    if os.environ.get("WITNESS_STAGE")!=stage:raise PermissionError("CPU stage only")
    protocol();root=DEV/panel;slot=root/("slot_"+planner)
    runs=[root/("reader_"+reader),slot/("reader_"+reader)]
    votes={};prompts={}
    for rr in runs:
        sig=read(rr/"SEALED.json")
        if sig["rows_sha256"]!=sha(rr/"rows.jsonl"):raise ValueError("Unsealed generator outcome")
        votes.update({r["id"]:r for r in jl(rr/"rows.jsonl")})
    for ps in (root/"requests.jsonl",slot/"requests.jsonl"):
        prompts.update({r["id"]:r for r in jl(ps)})
    mapping=read(slot/"mapping.json");old={x["item_id"]:x for x in read(root/"cases.json")};out=[]
    for item in mapping:
        c=old[item["item_id"]];actions={}
        for name,plan_name in (("schema","schema"),("learned","model_plan")):
            plan=item[plan_name];rec=item["modes"][name]
            get=lambda label:votes[rec[label]]
            base=votes[c["fresh_call"]];old_answer=votes[c["old_call"]]
            old_slot=get("neutral_old");new_slot=get("neutral_fresh");event_slot=get("neutral_with_update")
            old_projected=projected(plan,old_slot);new_projected=projected(plan,new_slot)
            old_consistent=norm(old_projected)==norm(old_answer["answer"])
            passage=citation_passage(new_slot,prompts[rec["neutral_fresh"]])
            valid=passage is not None and norm(new_slot["answer"]) not in ("","unknown","none")
            def give(key,answer,calls):
                actions[name+"_"+key]=dict(answer=answer,calls=list(dict.fromkeys(calls)))
            give("search_only",get("original_with_neutral_retrieval")["answer"],[rec["original_with_neutral_retrieval"]])
            give("reading_only",projected(plan,get("neutral_with_original_retrieval")),[rec["neutral_with_original_retrieval"]])
            give("search_and_read",new_projected,[rec["neutral_fresh"]])
            give("new_document",projected(plan,event_slot),[rec["neutral_with_update"]])
            if plan.get("mode") in ("equal","member") and valid and old_consistent:
                give("old_agreement",new_projected,[rec["neutral_old"],rec["neutral_fresh"]])
            else:give("old_agreement",base["answer"],[rec["neutral_old"],rec["neutral_fresh"],c["fresh_call"]])
        out.append(dict(item_id=c["item_id"],qid=c["qid"],actions=actions))
    outp=slot/("actions_"+reader+".json")
    write(outp,dict(rows=out,policy_scope="fixed development ablations with no labels at decision time",
                    reader_sources=[dict(file=relative(z/"SEALED.json"),sha256=sha(z/"SEALED.json")) for z in runs]),immutable=True)
    print(len(out))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--panel",default="pilot");p.add_argument("--planner",default="small");p.add_argument("--reader",default="small")
    a=p.parse_args();run(a.panel,a.planner,a.reader)
