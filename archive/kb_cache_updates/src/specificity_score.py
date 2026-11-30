"""Measure specificity veto benefits, regressions and audited source failures."""
import argparse
from collections import Counter
import os
from build_cases import jl
from score_cases import correct
from study import DEV,RUN,finished,protocol,read,sha,write


def score(size):
    if os.environ.get("WITNESS_STAGE")!="calendar_specificity_score_"+size:raise PermissionError("Budgeted separate scoring worker")
    protocol();finished("calendar_specificity_decisions_"+size);finished("calendar_gold")
    base=DEV/'calendar_pilot'
    src=base/'specificity'/('decisions_'+size+'.json')
    data=read(src)["arms"]
    gold={x['item_id']:x for x in jl(DEV/'calendar/calendar_gold.jsonl')}
    original=read(base/'support'/('decisions_'+size+'.json'))['arms']
    reference={r['item_id']:r for r in original['always_fresh']['decisions']}
    annotations=read(RUN/'reviews/auditor/calendar_source_support_addendum.json')
    audited={(r['item_id'],r['passage_id']):r['human_source_category'] for r in annotations['records']}
    metrics={};allrows={}
    for method,arm in data.items():
        records=[];counts=Counter(arm['operations']);baseline=method.split('_')[0]+'_0.8_fresh'
        sameinfo={x['item_id']:x for x in original[baseline]['decisions']}
        for d in arm['decisions']:
            i=d['item_id'];g=gold[i]['new']
            if g['status']!='unique':
                counts['unknown_gold']+=1;continue
            ok=bool(correct(d['answer'],g));f=bool(correct(reference[i]['answer'],g))
            before=bool(correct(sameinfo[i]['answer'],g))
            counts['graded']+=1;counts['correct']+=ok
            counts['rescued_fresh']+=ok and not f;counts['broke_fresh']+=f and not ok
            counts['rescued_sameinfo']+=ok and not before;counts['broke_sameinfo']+=before and not ok
            category=audited.get((i,d['citation']))
            if d['move']=='patch' and category:
                counts['exact_audited_patch_'+category]+=1
            records.append(dict(item_id=i,date=d['date'],component=d['component'],move=d['move'],correct=ok,
                     fresh=f,plain_sameinfo=before,audited_category=category))
        counts['metered_components_s']=counts['generator_batch_allocated_s']+counts['nli_cpu_memo_s']+counts['extra_search_s']
        metrics[method]=dict(counts);allrows[method]=records
    out=base/'specificity'/('score_'+size)
    write(out/'rows.json',allrows,immutable=True)
    write(out/'metrics.json',dict(arms=metrics,decisions_sha256=sha(src),audited_subset_sha256=sha(RUN/'reviews/auditor/calendar_source_support_addendum.json'),
           rows_sha256=sha(out/'rows.json'),scope="The independently read subset was selected from previous successful stale repairs. Its composition cannot estimate support precision among all claims or among newly selected proofs."),
           immutable=True)
    print({k:[v['correct'],v['graded'],round(v['metered_components_s'],2)] for k,v in metrics.items()})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--size',choices=('small','large'),default='small')
    score(ap.parse_args().size)
