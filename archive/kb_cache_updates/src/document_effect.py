"""Effect of delaying an actual incoming document on a current-date answer."""
import argparse
from collections import Counter,defaultdict
import os
import numpy as np
from build_cases import jl
from score_cases import correct,norm
from study import DESIGN,DEV,finished,protocol,read,sha,write


def interval(rows):
    by=defaultdict(list)
    for row in rows:by[row['component']].append(row['diff'])
    groups=sorted(by);v=np.array([[sum(by[g]),len(by[g])] for g in groups])
    if len(v)<2:return None
    rng=np.random.default_rng(20261130)
    ids=rng.integers(0,len(v),size=(5000,len(v)))
    total=v[ids].sum(axis=1)
    return np.quantile(total[:,0]/total[:,1],[.025,.975]).tolist()


def run(size):
    stage='calendar_document_effect_pilot_'+size
    if os.environ.get('WITNESS_STAGE')!=stage:raise PermissionError('Use the separate scoring stage')
    protocol();finished('calendar_document_intervention_pilot');finished('calendar_document_reader_pilot_'+size)
    root=DEV/'calendar_pilot';path=root/'document_intervention'
    gold={x['item_id']:x for x in jl(DEV/'calendar/calendar_gold.jsonl')}
    bank={}
    for p in (root/('reader_'+size),path/('reader_'+size)):
        if sha(p/'rows.jsonl')!=read(p/'SEALED.json')['rows_sha256']:raise ValueError('No valid reader seal')
        bank.update({x['id']:x for x in jl(p/'rows.jsonl')})
    rows=[];summary=defaultdict(Counter)
    for c in read(path/'cases.json'):
        if not c['old_call']:continue
        g=gold[c['item_id']]
        cached=bank[c['old_call']];on=bank[c['arms']['on']['call']]
        for arm in ('off_focal','off_sham','off_all'):
            controls=c['arms'][arm];cnt=summary[arm];cnt['warm_requests']+=1
            if not controls['applicable']:
                cnt['no_available_intervention']+=1;continue
            off=bank[controls['call']];cnt['eligible_requests']+=1
            if g['new']['status']!='unique':
                cnt['unknown_current_reference']+=1;continue
            a=bool(correct(on['answer'],g['new']));b=bool(correct(off['answer'],g['new']))
            prior=correct(cached['answer'],g['old']) if g['old']['status']=='unique' else None
            retained=bool(correct(cached['answer'],g['new']))
            d=int(a)-int(b);cnt['scored']+=1;cnt['correct_on']+=a;cnt['correct_off']+=b
            cnt['on_only_correct']+=d==1;cnt['off_only_correct']+=d==-1
            cnt['answer_changed']+=norm(on['answer'])!=norm(off['answer'])
            cnt['exact_input_changed']+=c['arms']['on']['call']!=controls['call']
            cnt['old_answer_previously_correct_then_stale']+=prior is True and not retained
            cnt['document_rescued_old_stale']+=prior is True and not retained and d==1
            cnt['document_harmed_still_right_old']+=retained and d==-1
            rows.append(dict(item_id=c['item_id'],component=c['component'],date=c['t1'],old_answer=cached['answer'],arm=arm,
                on=on['answer'],off=off['answer'],on_correct=a,off_correct=b,diff=d,actual_cited_on=on['cited'],actual_cited_off=off['cited'],
                compare_same_current_reference=True,old_before_correct=prior,old_now_correct=retained,
                focal_removed=controls.get('removed_event_id'),bits_of_context_changed=bool(controls.get('chunks_added') or controls.get('chunks_removed')),
                sources=dict(on=c['arms']['on']['call'],off=controls['call'])))
    metrics={}
    for arm,cnt in summary.items():
        current=[r for r in rows if r['arm']==arm];wins=Counter()
        for r in current:wins[r['date']]+=r['diff']
        metrics[arm]=dict(**dict(cnt),paired_accuracy_effect=(cnt['correct_on']-cnt['correct_off'])/cnt['scored'],
           developer_cluster_95_interval=interval(current),paired_correctness_delta_by_date=dict(wins))
    out=path/('score_'+size);write(out/'rows.json',rows,immutable=True)
    write(out/'metrics.json',dict(arms=metrics,reader=size,intervention_prereg=sha(DESIGN/'causal_developer_intervention.json'),
          cases_sha256=sha(path/'cases.json'),reader_receipt=sha(path/('reader_'+size)/'SEALED.json'),rows_sha256=sha(out/'rows.json'),
          interpretation="Causal effect of document visibility in this deterministic local answering system at fixed world truth, query and clock. The selected high-relevance source is chosen without gold. The calendar is a scheduled FAQ replay."),
          immutable=True)
    print({k:[v['scored'],v['correct_on'],v['correct_off'],v['on_only_correct'],v['off_only_correct']] for k,v in metrics.items()})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--size',choices=('small','large'),default='large')
    run(ap.parse_args().size)
