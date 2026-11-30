"""Check the cached assertion and a proposed replacement against dated source passages.

Only the old generated answer is available at entry. An original positive claim is
tested for contradiction directly, including on a search for an explicit termination
or exception. An unrelated positive fact never supplies a negative premise.
"""
import argparse
import hashlib
import json
import os
import re
import time
from collections import defaultdict

import numpy as np
from build_cases import jl
from retrieval import SnapshotIndex
from score_cases import norm
from slot_probe import grammar
from study import DESIGN, DEV, INPUT, WS, finished, protocol, read, sha, write


def assertion(q,plan,value):
    subject=plan.get("subject","")
    tested=plan.get("tested","")
    relation=plan.get("relation","")
    if relation=="member":
        return f"{subject} is a member of {tested}."
    if relation=="employee":
        return f"{subject} works for {tested}."
    if relation=="public office":
        return f"{subject} holds the government position {tested}."
    if relation=="residence":
        return f"{subject} lives in {tested}."
    if relation in ("spouse","unmarried partner"):
        return f"{subject} is the {relation} of {tested}."
    if tested and relation:
        return f"{tested} is the {relation} of {subject}."
    q=q.rstrip(" ?.")
    if not value or norm(value) in ("unknown","no answer"):
        return None
    shapes=(
        (r"Who is the (.+?) of (.+)",lambda m:f"{value} is the {m[1]} of {m[2]}."),
        (r"What (?:sports team|political party) is (.+?) a member of",lambda m:f"{m[1]} is a member of {value}."),
        (r"What government position does (.+?) hold",lambda m:f"{m[1]} holds the government position {value}."),
        (r"Where does (.+?) reside",lambda m:f"{m[1]} lives in {value}."),
        (r"What (?:company|organization) is (.+?) the (.+?) of",lambda m:f"{m[1]} is the {m[2]} of {value}."),
        (r"Where is the headquarters location of (.+)",lambda m:f"{m[1]} is headquartered in {value}."))
    for pattern,render in shapes:
        m=re.fullmatch(pattern,q,re.I)
        if m:return render(m)
    return None


def operation_search(q,plan):
    if plan.get("tested"):
        rel=plan.get("relation","")
        verbs={"member":"left joined transferred parted former currently remains",
               "employee":"left appointed resigned works former still",
               "public office":"resigned succeeds replaced confirmed remains former"}
        return " ".join((plan.get("subject",""),plan["tested"],rel,verbs.get(rel,"replaced ended remains new former")))
    return q+" replaced formerly currently succeeds"


def key(pair):
    return hashlib.sha256(json.dumps(pair,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()


def build(panel,size):
    finished("extractive_events_"+panel)
    root=DEV/panel
    responses=root/("reader_"+size)
    if read(responses/"SEALED.json")["rows_sha256"]!=sha(responses/"rows.jsonl"):
        raise ValueError("Old cache reader has no valid seal")
    rows={x["id"]:x for x in jl(responses/"rows.jsonl")}
    xa={x["item_id"]:x for x in jl(root/"extractive/rows.jsonl")}
    idx=SnapshotIndex(jl(DESIGN/"clark/dev_documents.jsonl"))
    pairs={}
    uses=[]
    tick=time.perf_counter()
    def ent(ids,stmt):
        result=[]
        if stmt:
            for i,s in ids:
                item=idx.items[i]
                pair=(item["text"],stmt)
                k=key(pair)
                pairs[k]=pair
                result.append(dict(pair=k,passage_id=item['id'],version=item['event'],date=item['date'],score=s))
        return result
    for case in read(root/"cases.json"):
        q=case['question'];plan=grammar(q)
        cached=rows[case['old_call']]['answer']
        excerpt=xa[case['item_id']]['branches']['schema']['current']['naive_always_project'].get('evidence')
        alternative=excerpt['span']['text'] if excerpt else ''
        if plan.get('tested'):
            statements={'claim':assertion(q,plan,None)}
        else:
            statements={'cached':assertion(q,plan,cached),'candidate':assertion(q,plan,alternative)}
        t0,t=case['old_at'],case['new_at']
        lookup=plan.get('lookup') or q
        streams={'old':idx.rank(q,t0),'current':idx.rank(q,t),'inserted':idx.rank(q,t,after=t0),
                 'neutral':idx.rank(lookup,t,after=t0),'obligation':idx.rank(operation_search(q,plan),t,after=t0)}
        uses.append(dict(item_id=case['item_id'],qid=case['qid'],question=q,old=cached,new_candidate=alternative,
                statements=statements,plan=plan,date=t,old_at=t0,
                branches={name:{s:ent(hits,claim) for s,claim in statements.items()} for name,hits in streams.items()}))
    return pairs,uses,time.perf_counter()-tick


def model_run(pairs):
    import torch
    from transformers import AutoModelForSequenceClassification,AutoTokenizer
    torch.set_num_threads(3)
    loc=INPUT/'encoders/nli'
    cert=read(loc/'READY.json')
    for name,m in cert['files'].items():
        if sha(loc/name)!=m['sha256']:
            raise ValueError("NLI weights/tokenizer changed")
    clock=time.perf_counter()
    tok=AutoTokenizer.from_pretrained(str(loc),local_files_only=True)
    model=AutoModelForSequenceClassification.from_pretrained(str(loc),local_files_only=True).eval()
    order=[model.config.label2id[k] for k in ('entailment','contradiction','neutral')]
    load_s=time.perf_counter()-clock
    scores={}
    sorted_keys=sorted(pairs,key=lambda k:(len(pairs[k][0]),k))
    diagnostics={}
    with torch.inference_mode():
        for offset in range(0,len(sorted_keys),16):
            ids=sorted_keys[offset:offset+16]
            tick=time.perf_counter()
            x=tok([pairs[i][0] for i in ids],[pairs[i][1] for i in ids],return_tensors='pt',
                  truncation='only_first',max_length=320,padding=True)
            enc_s=time.perf_counter()-tick
            tick=time.perf_counter()
            logits=model(**x).logits[:,order]
            probs=logits.softmax(-1).cpu().numpy()
            elapsed=time.perf_counter()-tick
            valid=x['attention_mask'].sum(dim=1).tolist()
            for k,p,n in zip(ids,probs,valid,strict=True):
                scores[k]=dict(p=p.tolist(),tokens=n,model_s=elapsed/len(ids),encode_s=enc_s/len(ids))
    return scores,dict(load_s=load_s,order=['entailment','contradiction','neutral'],certificate=sha(loc/'READY.json'),
        model_s=sum(v['model_s'] for v in scores.values()),encode_s=sum(v['encode_s'] for v in scores.values()))


def main(panel,size):
    if os.environ.get('WITNESS_STAGE')!=f'support_probe_{panel}_{size}':
        raise PermissionError('Supervised developer CPU stage only')
    protocol()
    pairs,rows,search_s=build(panel,size)
    # These synthetic controls protect the class order and premise-hypothesis convention.
    controls={'positive':('The library now opens on Friday.','The library opens on Friday.'),
        'opposite':('The office no longer opens on Tuesday.','The office opens on Tuesday.'),
        'unrelated':('The office has a blue roof.','The office opens on Tuesday.')}
    for pair in controls.values():
        pairs[key(pair)]=pair
    scores,cost=model_run(pairs)
    anchors={k:scores[key(pair)]['p'] for k,pair in controls.items()}
    correct=all(int(np.argmax(anchors[name]))==v for v,name in enumerate(('positive','opposite','unrelated')))
    out=DEV/panel/f'support_{size}'
    write(out/'synthetic.json',dict(probabilities=anchors,correct=correct),immutable=True)
    if not correct:
        raise ValueError('Synthetic NLI polarity control failed; inspect configuration and interpretation')
    write(out/'outcomes.json',dict(rows=rows,scores=scores,checks=anchors,search_s=search_s,cost=cost,
         source_sha=sha(WS/'src/support_probe.py'),ground_truth_access=False),immutable=True)
    print(len(rows),len(scores),cost['model_s'],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--panel',choices=('pilot','all'),default='pilot')
    ap.add_argument('--size',choices=('small','large'),default='small')
    a=ap.parse_args();main(a.panel,a.size)
