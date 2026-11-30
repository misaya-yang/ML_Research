"""Grade the full known calendar and track unknown references independently."""
import argparse
from collections import Counter
import os
from build_cases import jl
from score_cases import correct
from study import DEV,finished,protocol,read,sha,write


def main(grade,size):
    if os.environ.get('WITNESS_STAGE')!=f'calendar_evidence_score_{grade}_{size}':raise PermissionError("Use the isolated scorer")
    protocol();finished(f'calendar_evidence_decisions_{grade}_{size}');finished("calendar_gold")
    base=DEV/("calendar_"+grade)
    raw=base/"support"/("decisions_"+size+".json")
    cases=read(raw)["arms"]
    gold={v["item_id"]:v for v in jl(DEV/"calendar/calendar_gold.jsonl")}
    fresh={v["item_id"]:v for v in cases["always_fresh"]["decisions"]}
    results={};all_rows={}
    for name,arm in cases.items():
        totals=Counter(arm["operations"]);paired=[]
        for d in arm["decisions"]:
            k=d['item_id'];g=gold[k]
            # Raw calendar gold contains exactly the historical/effective alternatives,
            # assigned independently of whether the policy held a cached answer.
            current=g["new"]
            if current["status"]!="unique":
                totals["unknown_gold"]+=1
                continue
            ok=bool(correct(d['answer'],current));f=bool(correct(fresh[k]['answer'],current))
            prev=correct(d['old'],current) if d['old'] is not None else None
            totals["correct"]+=ok;totals["graded"]+=1
            totals["rescued_vs_fresh"]+=ok and not f;totals["broke_vs_fresh"]+=f and not ok
            totals["introduced_error_vs_previous_cache"]+=prev is True and not ok
            totals["fixed_previous_cache"]+=prev is False and ok
            totals["warm"]+=prev is not None
            totals["wrong_keep"]+=d["move"]=="keep" and not ok
            totals["wrong_patch"]+=d["move"]=="patch" and not ok
            totals["correct_patch"]+=d["move"]=="patch" and ok
            paired.append(dict(item_id=k,component=d["component"],date=d["date"],correct=ok,fresh_correct=f,
                        before_correct=prev,move=d["move"]))
        totals['model_and_extra_search_s']=totals['nli_cpu_memo_s']+totals['generator_batch_allocated_s']+totals['extra_search_s']
        all_rows[name]=paired;results[name]=dict(totals)
    path=base/'support'/('scored_'+size+'.json')
    write(path,all_rows,immutable=True)
    write(base/'support'/('metrics_'+size+'.json'),dict(arms=results,table_sha256=sha(path),decisions_sha256=sha(raw),
            lane="Fixed schedule on entire selected query components. Nonunique/missing references separate. Experiment prices are not complete service wall times."),immutable=True)
    print({n:[results[n]["correct"],results[n]["graded"],round(results[n]['model_and_extra_search_s'],3)] for n in
        ('retain','fingerprint','always_fresh','invert','direct_0.8_fresh','obligation_0.8_fresh','signed_obligation_0.8_fresh')})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--grade',choices=('pilot','all'),default='pilot');ap.add_argument('--size',choices=('small','large'),default='small')
    a=ap.parse_args();main(a.grade,a.size)
