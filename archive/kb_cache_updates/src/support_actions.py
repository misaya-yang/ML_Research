"""Evidence polarity, temporal disagreement and source sufficiency without outcome labels."""
import argparse
from collections import defaultdict
import os
import numpy as np
from build_cases import jl
from score_cases import norm
from study import DEV, finished, protocol, read, sha, write


MENUS=("current","inserted","neutral","obligation")


def pool(hits,scores,mode):
    chosen=[]
    for h in hits:
        p=scores[h['pair']]['p']
        if mode=="latest" and max(p[:2])<p[2]:
            continue
        chosen.append((h,p))
    if mode=="latest" and chosen:
        last=max(v["date"] for v,p in chosen)
        chosen=[(v,p) for v,p in chosen if v["date"]==last]
    if not chosen:
        return dict(entail=0.,contra=0.,neutral=1.,source_e=None,source_c=None)
    positive=max(chosen,key=lambda v:v[1][0])
    negative=max(chosen,key=lambda v:v[1][1])
    return dict(entail=positive[1][0],contra=negative[1][1],neutral=min(x[1][2] for x in chosen),
                source_e=positive[0]["passage_id"],source_c=negative[0]["passage_id"])


def choose(row,scores,menu,method,threshold):
    binary="claim" in row['statements']
    branches=row["branches"]
    paid=set()
    checks=(menu,"old") if method=="cross_time" else (menu,)
    strength={}
    for clock in checks:
        strength[clock]={}
        for name,hits in branches[clock].items():
            strength[clock][name]=pool(hits,scores,"latest" if method in ("latest","cross_time") else "all")
            paid.update(h["pair"] for h in hits)
    now=strength[menu]
    answer=None
    cited=None
    if binary:
        now=now['claim']
        e,c=now['entail'],now['contra']
        if method=="cross_time":
            past=strength["old"]["claim"]
            # A change of polarity can break a tie between historical and newer
            # passages. It can never convert an NLI-neutral source into a denial.
            e_margin=e-c+0.25*(past["contra"]-past["entail"])
        else:
            e_margin=e-c
        if e>=threshold and e_margin>.05:
            answer="Yes";cited=now["source_e"]
        elif c>=threshold and e_margin<-.05:
            answer="No";cited=now["source_c"]
    else:
        old,new=now["cached"],now["candidate"]
        margin=new["entail"]-max(old["entail"],new["contra"])
        if method=="cross_time":
            before=strength["old"]
            margin+=.25*(before["cached"]["entail"]-before["candidate"]["entail"])
        if new["entail"]>=threshold and margin>.05:
            answer=row["new_candidate"];cited=new["source_e"]
        elif old["entail"]>=threshold and old["entail"]-old["contra"]>.05 and margin<-.05:
            answer=row["old"];cited=old["source_e"]
    return answer,cited,paid


def run(panel,size):
    if os.environ.get("WITNESS_STAGE")!=f"support_actions_{panel}_{size}":
        raise PermissionError("Register the CPU job")
    protocol();finished(f"support_probe_{panel}_{size}")
    folder=DEV/panel/f"support_{size}"
    path=folder/"outcomes.json"
    src=read(path);cases=read(DEV/panel/"cases.json")
    current={r['item_id']:r['fresh_call'] for r in cases}
    output=[];scores=src["scores"]
    for r in src["rows"]:
        actions={}
        for menu in MENUS:
            for method in ("max","latest","cross_time"):
                for th in (.6,.8,.93):
                    answer,cite,paid=choose(r,scores,menu,method,th)
                    actions[f"{menu}_{method}_{th}"]=dict(answer=answer,citation=cite,
                        unique_pair_calls=len(paid),metered_cpu_s=sum(scores[k]['model_s']+scores[k]['encode_s'] for k in paid))
        output.append(dict(item_id=r["item_id"],qid=r["qid"],cached=r["old"],fresh_call=current[r['item_id']],
                    binary="claim" in r["statements"],actions=actions))
    write(folder/"actions.json",dict(rows=output,source_sha256=sha(path),
        scope="An open candidate requires the paid extractive QA branch independently of whether it is eventually accepted."),immutable=True)
    print(len(output))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--panel',choices=('pilot','all'),default='pilot');ap.add_argument('--size',choices=('small','large'),default='small')
    a=ap.parse_args();run(a.panel,a.size)
