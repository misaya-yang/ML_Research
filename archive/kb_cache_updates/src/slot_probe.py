"""Developer intervention on value-anchored questions; the explicit grammar is a strong schema-aware baseline."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
from build_cases import jl
from retrieval import SnapshotIndex,add_first
from study import DESIGN,DEV,protocol,read,sha,write


def grammar(q):
    z=q.strip().rstrip(" ?.")
    # This hand-authored control is appropriate for the public CLARK question grammar.
    # A general system needs to infer these relations without the publisher templates.
    def plan(subj,relation,value,question,mode):
        return dict(subject=subj,relation=relation,tested=value,lookup=question,mode=mode)
    m=re.fullmatch(r'Is (.+?) the (CEO|chairperson|head of state) of (.+)',z,re.I)
    if m:
        person,rel,org=m.groups()
        return plan(org,rel.casefold(),person,f"Who currently serves as {rel} of {org}?","equal")
    m=re.fullmatch(r'Is (.+?) (?:an |a )?(employee|member) of (.+)',z,re.I)
    if m:
        who,kind,org=m.groups()
        lookup=f"Which organization currently employs {who}?" if kind.casefold()=="employee" else f"What is {who}'s current organization, team or party affiliation?"
        return plan(who,kind.casefold(),org,lookup,"member")
    m=re.fullmatch(r'Does (.+?) hold (?:the )?government position (.+)',z,re.I)
    if m:
        who,role=m.groups()
        return plan(who,"public office",role,f"What public office or government positions does {who} currently hold?","member")
    m=re.fullmatch(r'Does (.+?) reside in (.+)',z,re.I)
    if m:
        who,place=m.groups()
        return plan(who,"residence",place,f"Where does {who} currently reside?","equal")
    m=re.fullmatch(r'Is (.+?) (?:the )?(spouse|unmarried partner) of (.+)',z,re.I)
    if m:
        subject,kind,value=m.groups()
        return plan(subject,kind.casefold(),value,f"Who is the current {kind} of {subject}?","equal")
    return plan("","", "",q,"value" if not re.match(r'^(?:is|does|do|are|has|can|will)\b',z,re.I) else "fallback")


def build(root,docs,records,out,source_plans):
    idx=SnapshotIndex(docs);calls={};mapping=[]
    def add(question,asof,hits):
        passages=idx.passages(hits);blob=json.dumps([question,asof,passages],sort_keys=True,ensure_ascii=False).encode()
        key=hashlib.sha256(blob).hexdigest()
        calls[key]=dict(id=key,question=question,asof=asof[:10],passages=passages);return key
    for x in records:
        q=x["question"];p=grammar(q);ll=source_plans.get(x["qid"],{}).get("plan",{})
        item={"item_id":x["item_id"],"qid":x["qid"],"schema":p,"model_plan":ll,"modes":{}}
        for name,plan in (("schema",p),("learned",ll)):
            neutral=plan.get("lookup",q)
            if plan.get("mode") in ("value","fallback",None):neutral=q
            old_time=x["old_at"];new_time=x["new_at"]
            base_old=idx.rank(q,old_time);base_new=idx.rank(q,new_time)
            o=idx.rank(neutral,old_time);n=idx.rank(neutral,new_time)
            newonly=idx.rank(neutral,new_time,after=old_time);aug=add_first(newonly,n)
            same_as_base=set(i for i,_ in n)==set(i for i,_ in base_new)
            item["modes"][name]=dict(neutral_question=neutral,original_with_neutral_retrieval=add(q,new_time,n),
               neutral_with_original_retrieval=add(neutral,new_time,base_new),neutral_old=add(neutral,old_time,o),
               neutral_fresh=add(neutral,new_time,n),neutral_with_update=add(neutral,new_time,aug),
               neutral_new_chunks=idx.ids(n),neutral_new_only=idx.ids(newonly),equal_retrieval_set=same_as_base)
        mapping.append(item)
    out.mkdir(exist_ok=True,parents=True)
    prior={r["id"] for r in jl(root/"requests.jsonl")}
    needed=[v for k,v in sorted(calls.items()) if k not in prior]
    with (out/"requests.jsonl").open("x") as f:
        for v in needed:f.write(json.dumps(v,ensure_ascii=False)+"\n")
    write(out/"mapping.json",mapping,immutable=True)
    write(out/"receipt.json",dict(unique_input_prompts=len(calls),already_measured_identical_prompts=len(calls)-len(needed),
          new_prompts=len(needed),source_input_sha256=sha(root/"requests.jsonl"),mapping_sha256=sha(out/"mapping.json"),
          requests_sha256=sha(out/"requests.jsonl"),admission_methods=["public task grammar control","frozen learned plan"],
          no_gold_or_annotated_retrieval_links=True),immutable=True)
    print(len(needed),len(calls))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--panel",choices=("pilot","all"),required=True);p.add_argument("--plan",choices=("small","large"),default="small")
    a=p.parse_args()
    if os.environ.get("WITNESS_STAGE")!="slotbuild_"+a.panel+"_"+a.plan:raise PermissionError("Budgeted CPU job")
    protocol();base=DEV/a.panel;plans=read(base/("plans_"+a.plan+".json"))["plans"]
    build(base,jl(DESIGN/"clark/dev_documents.jsonl"),read(base/"cases.json"),base/("slot_"+a.plan),plans)
