"""Sequential calendar replay with actual generated cache state and real published-date gold."""
import argparse
from collections import Counter,defaultdict
import json
import os
import numpy as np
from build_cases import jl
from score_cases import correct,norm
from study import DEV,finished,protocol,read,relative,sha,write


def usable(ans):
    return bool(norm(ans)) and norm(ans) not in ("unknown","no answer","not enough information")


def main(grade,size):
    if os.environ.get("WITNESS_STAGE")!="calendar_score_"+grade+"_"+size:raise PermissionError("CPU stage")
    protocol();finished("calendar_gold")
    base=DEV/("calendar_"+grade);reader=base/("reader_"+size);receipt=read(reader/"SEALED.json")
    if sha(reader/"rows.jsonl")!=receipt["rows_sha256"]:raise ValueError("Missing model seal")
    samples={x["id"]:x for x in jl(reader/"rows.jsonl")}
    gold={x["item_id"]:x for x in jl(DEV/"calendar/calendar_gold.jsonl")}
    cases=sorted(read(base/"cases.json"),key=lambda q:(q["t1"],q["qid"]))
    catalog=read(base/"catalog.json")
    utility={}
    for policy in ("retain","whole_version","cited_version","current_fingerprint","grounded_lexical","event_everytime","event_conditional"):
        cache={};count=Counter();scores=[]
        for q in cases:
            now_g=gold[q["item_id"]]["new"];prev_g=gold[q["item_id"]]["old"]
            curr=dict(status=now_g["status"],accepted_answers=now_g.get("accepted_answers",[]))
            truth_usable=curr["status"]=="unique"
            aq=q["qid"];old=cache.get(aq);fresh=samples[q["fresh_call"]];patch=samples[q["delta_call"]];roles=q["top"]
            why="miss";action="fresh" if old is None else "keep"
            if old:
                versions=catalog['versions'][q['t1']]
                if policy=="whole_version":action="fresh";why="new version"
                elif policy=="cited_version":
                    if old['versions'] and any(versions.get(u)!=h for u,h in old['versions']):action="fresh";why="old source changed"
                elif policy=="current_fingerprint":
                    if roles!=old['top']:action="fresh";why="current retrieved set/order differs"
                elif policy=="grounded_lexical":
                    overlap=len(set(roles)&set(old['top']))/max(1,len(set(roles)|set(old['top'])))
                    cite_current=all(versions.get(u)==h for u,h in old['versions'])
                    if overlap<.75 or not cite_current:action="fresh";why="fresh evidence gate"
                elif policy=="event_everytime":action="event";why="new evidence"
                elif policy=="event_conditional":
                    if q['delta_scores'] and q['scores'] and q['delta_scores'][0]>=.75*q['scores'][0]:action="event";why="event score"
            if action=="keep":record=old["response"]
            else:
                record=patch if action=="event" else fresh
                count["model_calls"]+=1;count["model_time_batch_allocated"]+=record['batch_model_s']/record['batch_n']
                count["input_tokens"]+=record["input_tokens"];count["output_tokens"]+=record["output_tokens"]
                if usable(record['answer']):
                    # Track the sources of the actual submitted prompt, conservatively
                    # including all evidence; this cache baseline tolerates amendments via source checks.
                    cache[aq]=dict(response=record,top=list(q["top"]),versions=list(zip(q["sources"],q["source_hashes"],strict=True)))
                else: cache.pop(aq,None)
            old_ok=correct(old['response']['answer'],curr) if old and truth_usable else None
            ok=correct(record['answer'],curr) if truth_usable else None
            f_ok=correct(fresh['answer'],curr) if truth_usable else None
            count["requests"]+=1;count["cold_miss"]+=int(old is None);count["kept"]+=int(action=="keep")
            count["unknown_gold"]+=int(not truth_usable)
            if truth_usable:
                count["graded"]+=1;count["correct"]+=int(ok);count["fresh_correct"]+=int(f_ok)
                count["abstain_known"]+=int(not usable(record['answer']))
                count["cache_induced_error"]+=int(action=="keep" and not ok and f_ok)
                count["unnecessary_regression"]+=int(old_ok is True and not ok)
                count["fixed_cached_error"]+=int(old_ok is False and ok)
                if old and prev_g['status']=="unique":
                    previous=correct(old['response']['answer'],dict(status="unique",accepted_answers=prev_g.get("accepted_answers",[])))
                    count["served_previously_correct_stale"]+=int(action=="keep" and previous and not ok)
            scores.append(dict(item_id=q["item_id"],qid=aq,t=q["t1"],component=q["component"],known=truth_usable,
                               action=action,reason=why,correct=ok,fresh_correct=f_ok,answer=record['answer']))
        count['accuracy']=count['correct']/max(1,count['graded'])
        utility[policy]=dict(aggregate=dict(count),outcomes=scores)
    out=base/("score_"+size);out.mkdir(exist_ok=True)
    write(out/"outcomes.json",utility,immutable=True)
    result={k:v['aggregate'] for k,v in utility.items()}
    write(out/"metrics.json",dict(grade=grade,reader=size,policies=result,input_receipt=sha(base/"inputs.json"),
            reader_receipt=sha(reader/"SEALED.json"),output_sha256=sha(out/"outcomes.json"),
            scope="Scheduled FAQ replay. Model seconds allocated within measured batches; no claim of production end-to-end savings."),immutable=True)
    print({k:(v['correct'],v['graded'],v['model_calls'],v.get('cache_induced_error',0)) for k,v in result.items()})


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--grade",choices=("pilot","all"),default="pilot");p.add_argument("--size",choices=("small","large"),default="small")
    a=p.parse_args();main(a.grade,a.size)
