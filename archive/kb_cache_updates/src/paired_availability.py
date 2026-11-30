"""Apply the same cached answer policy after withholding a focal or placebo update."""
import argparse
from collections import Counter,defaultdict
import os
from build_cases import jl
from document_effect import interval
from patch_decisions import clean
from score_cases import correct,norm
from study import DEV,finished,protocol,read,sha,write
from support_actions import pool


def decisions(size):
    finished('intervention_nli_pilot');finished('calendar_document_reader_pilot_'+size)
    root=DEV/'calendar_pilot';src=root/'document_intervention';nli=read(src/'nli/outcomes.json')
    bank={}
    for folder in (root/('reader_'+size),src/('reader_'+size)):
        if read(folder/'SEALED.json')['rows_sha256']!=sha(folder/'rows.jsonl'):raise ValueError('Reader seal')
        bank.update({r['id']:r for r in jl(folder/'rows.jsonl')})
    results=[];scores=nli['scores']
    for row in nli['rows']:
        if not row['old_call']:continue
        old=bank[row['old_call']]['answer'];worlds={}
        for name,arm in row['arms'].items():
            if not arm['applicable']:continue
            f=bank[arm['call']];views=arm['views']
            now=[h['passage_id'] for h in views['current']['hits']]
            before=[h['passage_id'] for h in views['previous']['hits']]
            state=bool(clean(old));same=state and before==now
            policies={'content_free_old':dict(answer=old,source=None,action='frozen reference'),
                'content_free_inversion':dict(answer='No' if norm(old)=='yes' else 'Yes' if norm(old)=='no' else old,source=None,action='frozen reference'),
                'fresh':dict(answer=f['answer'],source=f['cited'],action='fresh'),
                'fingerprint':dict(answer=old if same else f['answer'],source=None if same else f['cited'],action='keep' if same else 'fresh')}
            for control in ('direct','signed','literal_signed'):
                y=old if same else f['answer'];source=None if same else f['cited'];op='keep' if same else 'fresh'
                pair_ids=set()
                if state and not same and row['binary']:
                    reads={}
                    for label in (('direct',) if control=='direct' else ('previous','direct')):
                        hits=views[label]['hits']
                        if control=='literal_signed':hits=[h for h in hits if h['mentions']['assertion_subject']]
                        pair_ids.update(h['pair'] for h in hits)
                        reads[label]=pool(hits,scores,'latest')
                    x=reads['direct'];delta=x['entail']-x['contra']
                    if 'previous' in reads:delta+=.25*(reads['previous']['contra']-reads['previous']['entail'])
                    if x['entail']>=.8 and delta>.1:y,source,op='Yes',x['source_e'],'patch'
                    elif x['contra']>=.8 and delta<-.1:y,source,op='No',x['source_c'],'patch'
                policies[control]=dict(answer=y,source=source,action=op,pair_calls=len(pair_ids),
                    nli_s=sum(scores[k]['model_s']+scores[k]['encode_s'] for k in pair_ids),
                    gen_s=(f['batch_model_s']+f['batch_encode_s'])/f['batch_n'] if op=='fresh' else 0.)
            worlds[name]=policies
        results.append(dict(item_id=row['item_id'],qid=row['qid'],date=row['t1'],component=row['component'],
            old_answer=old,was_admitted=state,worlds=worlds))
    dest=src/('policy_'+size);write(dest/'decisions.json',results,immutable=True)
    write(dest/'seal.json',dict(source_bank=sha(src/'nli/outcomes.json'),decisions_sha256=sha(dest/'decisions.json'),used_gold=False),
          immutable=True)
    print(len(results))


def score(size):
    finished('paired_availability_decisions_'+size);finished('calendar_gold')
    src=DEV/'calendar_pilot/document_intervention';dest=src/('policy_'+size)
    g={x['item_id']:x for x in jl(DEV/'calendar/calendar_gold.jsonl')}
    rows=read(dest/'decisions.json');aggregate=defaultdict(Counter);details=defaultdict(list)
    for r in rows:
        worlds=r['worlds'];gt=g[r['item_id']];cur=gt['new']
        if cur['status']!='unique':continue
        for tag,off in worlds.items():
            if tag=='on':continue
            for policy,on in worlds['on'].items():
                yes=correct(on['answer'],cur);no=correct(off[policy]['answer'],cur)
                diff=int(yes)-int(no);k=policy+'_'+tag
                c=aggregate[k];c['n']+=1;c['on_correct']+=yes;c['off_correct']+=no
                c['rescue']+=diff==1;c['harm']+=diff==-1
                details[k].append(dict(item_id=r['item_id'],component=r['component'],date=r['date'],diff=diff,
                    on_action=on['action'],off_action=off[policy]['action'],on_proof=on['source'],off_proof=off[policy]['source']))
        # Both changes are jointly observable on this exact same request. Off-sham
        # versus off-focal estimates the differential effect without denominator drift.
        if 'off_sham' in worlds and 'off_focal' in worlds:
            for policy in worlds['on']:
                sham=worlds['off_sham'][policy];focal=worlds['off_focal'][policy]
                a=correct(sham['answer'],cur);b=correct(focal['answer'],cur);k=policy+'_sham_vs_focal'
                c=aggregate[k];c['n']+=1;c['sham_correct']+=a;c['focal_correct']+=b
                c['rescue']+=a and not b;c['harm']+=b and not a
                details[k].append(dict(item_id=r['item_id'],component=r['component'],date=r['date'],diff=int(a)-int(b)))
    for k,c in aggregate.items():
        if k.startswith('content_free') and c['rescue']+c['harm']!=0:raise ValueError('Content-free control differs between worlds')
        c['paired_accuracy_delta']=(c['rescue']-c['harm'])/c['n']
    metrics={k:{**c,'developer_cluster_interval':interval(details[k])} for k,c in aggregate.items()}
    write(dest/'effects.json',dict(details),immutable=True)
    write(dest/'metrics.json',dict(arms=metrics,reader=size,decisions_sha=sha(dest/'decisions.json'),rows_sha=sha(dest/'effects.json'),
        scope="Same actual date, query, prior cache and truth. A policy can choose to abstain/fallback under missing evidence. This measures information effects, not differences in real publication activity."),immutable=True)
    print({k:[c['n'],c['rescue'],c['harm']] for k,c in aggregate.items() if k.endswith('_sham_vs_focal')})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=('decisions','score'));ap.add_argument('--size',choices=('small','large'),default='small')
    a=ap.parse_args()
    if os.environ.get('WITNESS_STAGE')!=f'paired_availability_{a.action}_{a.size}':raise PermissionError('Registered CPU stage')
    protocol();(decisions if a.action=='decisions' else score)(a.size)
