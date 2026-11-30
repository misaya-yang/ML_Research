"""Sequential, label-free replay of selective current-claim checks on fixed calendar arrivals."""
import argparse
from collections import Counter
import os
from build_cases import jl
from patch_decisions import clean
from study import DEV, WS, finished, protocol, read, sha, write
from support_actions import pool


def replay(cases,rows,scores,search_cost,answers,algorithm,threshold,uncertain,read_evidence=None):
    cache={};memo=set();ops=Counter();decisions=[]
    for c in cases:
        key=c['qid'];date=c['t1'];before=cache.get(key)
        contract=rows[c['item_id']]
        move='fresh';candidate=None;proof=None;why='miss'
        billed=set();searches=set()
        if before:
            same=before["evidence"]==c["top"]
            old=before['answer'];move='keep';why='unchanged retrieval' if same else 'retained'
            if algorithm=='always_fresh':move='fresh'
            elif algorithm=='fingerprint' and not same:move='fresh'
            elif algorithm in ('invert','hazard') and not same:
                if algorithm=='invert' and old.casefold() in ('yes','no'):
                    candidate='No' if old.casefold()=='yes' else 'Yes';move='patch';why='content-free inversion'
                else:move='fresh';why='context change'
            elif algorithm not in ('always_fresh','fingerprint','retain','invert','hazard') and not same:
                data=contract['by_previous_admission'].get(before['since'])
                if not data:
                    move='fresh';why='no closed claim available'
                else:
                    source_name=algorithm if algorithm in ('current','direct','neutral','obligation') else 'direct'
                    names=[source_name]
                    if algorithm in ('signed','signed_obligation'):names.append('previous')
                    if algorithm=='signed_obligation':names.append('obligation')
                    reads={}
                    for name in names:
                        rec=data[name];searches.add(rec['search'])
                        if read_evidence is None:
                            reads[name]=pool(rec['hits'],scores,'latest')
                            billed.update(h['pair'] for h in rec['hits'])
                        else:
                            strength,purchases=read_evidence(c['item_id'],before['since'],name,rec['hits'])
                            reads[name]=strength;billed.update(purchases)
                    new=reads[source_name];e,contra=new['entail'],new['contra']
                    margin=e-contra
                    if 'previous' in reads:
                        prev=reads['previous']
                        margin+=.25*(prev['contra']-prev['entail'])
                    if 'obligation' in reads:
                        # Real new-source support has to reach the threshold itself.
                        # A supersession-oriented retrieval can add decisive evidence.
                        second=reads['obligation']
                        if abs(second['entail']-second['contra'])>abs(e-contra):
                            new=second;e,contra=new['entail'],new['contra']
                            margin=e-contra+.25*(reads['previous']['contra']-reads['previous']['entail'])
                    if e>=threshold and margin>.10:
                        candidate='Yes';proof=new['source_e']
                    elif contra>=threshold and margin<-.10:
                        candidate='No';proof=new['source_c']
                    if candidate:
                        move='patch';why='current dated evidence settled the claim'
                    else:
                        move=uncertain;why='inconclusive evidence'
        if move=='fresh':
            rec=answers[c['fresh_call']];answer=rec['answer'];proof=rec['cited']
            ops['generate']+=1;ops['generator_batch_allocated_s']+=(rec['batch_model_s']+rec['batch_encode_s'])/rec['batch_n']
        elif move=='patch':
            answer=candidate
        else:
            answer=before['answer'];proof=before['cited']
        if move!='keep':
            if clean(answer):cache[key]=dict(since=date,answer=answer,cited=proof,evidence=c['top'])
            else:cache.pop(key,None)
        reused=billed&memo;novel=billed-memo;memo.update(billed)
        ops['requests']+=1;ops['cold_miss']+=before is None;ops['nli_pairs_without_memo']+=len(billed)
        ops['nli_pairs_reused']+=len(reused);ops['nli_pairs_executed']+=len(novel)
        ops['nli_cpu_memo_s']+=sum(scores[a]['model_s']+scores[a]['encode_s'] for a in novel)
        ops['nli_cpu_no_memo_s']+=sum(scores[a]['model_s']+scores[a]['encode_s'] for a in billed)
        ops['extra_search_s']+=sum(search_cost[a] for a in searches)
        decisions.append(dict(item_id=c['item_id'],qid=key,component=c['component'],date=date,old=before['answer'] if before else None,
            since=before['since'] if before else None,answer=answer,citation=proof,move=move,reason=why,
            measured_new_nli_pairs=len(novel),fresh_id=c['fresh_call']))
    return dict(operations=dict(ops),decisions=decisions)


def run(grade,size):
    if os.environ.get('WITNESS_STAGE')!=f'calendar_evidence_decisions_{grade}_{size}':raise PermissionError('CPU stage')
    protocol();finished('calendar_support_'+grade)
    root=DEV/('calendar_'+grade)
    scores=read(root/'support/outcomes.json');maps={r['item_id']:r for r in scores['rows']}
    bank=root/('reader_'+size)
    if read(bank/'SEALED.json')['rows_sha256']!=sha(bank/'rows.jsonl'):raise ValueError('Reader seal')
    answers={x['id']:x for x in jl(bank/'rows.jsonl')}
    cases=sorted(read(root/'cases.json'),key=lambda x:(x['t1'],x['qid']))
    arms={}
    for algorithm in ('always_fresh','fingerprint','retain','invert','hazard','current','direct','neutral','obligation','signed','signed_obligation'):
        simple=algorithm in ('always_fresh','fingerprint','retain','invert','hazard')
        for threshold in ((.8,) if simple else (.6,.8,.93)):
            for fallback in (('fresh',) if simple else ('keep','fresh')):
                name=algorithm if simple else f"{algorithm}_{threshold}_{fallback}"
                arms[name]=replay(cases,maps,scores['scores'],scores['searches'],answers,algorithm,threshold,fallback)
    out=root/'support'/('decisions_'+size+'.json')
    write(out,dict(arms=arms,case_sha256=sha(root/'cases.json'),reader_sha256=sha(bank/'SEALED.json'),
        checks_sha256=sha(root/'support/outcomes.json'),code_sha256=sha(WS/'src/calendar_decisions.py'),
        cost_bounds="Actual measured MLX batch shares and CPU NLI shares. Memoized identical premise/hypothesis scores are static; temporal eligibility and current cache state are re-evaluated. Index maintenance and queues require separate end-to-end service replay."),
        immutable=True)
    print(len(cases),len(arms))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--grade',choices=('pilot','all'),default='pilot');ap.add_argument('--size',choices=('small','large'),default='small')
    a=ap.parse_args();run(a.grade,a.size)
