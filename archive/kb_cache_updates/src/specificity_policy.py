"""Veto evidence when the same passage supports an unmentioned substitute just as strongly."""
import argparse
import os
from build_cases import jl
from calendar_decisions import replay
from study import DEV,WS,finished,protocol,read,sha,write
from support_actions import pool


def evaluator(fields,scores,design):
    source={r['item_id']:r for r in fields['rows']}
    def calculate(i,since,name,hits):
        xs=source[i]['by_previous_admission'][since]['views'][name]['hits']
        if len(xs)!=len(hits):raise ValueError('Evidence row axis changed')
        buys=set();retained=[];table={}
        for actual,h in zip(xs,hits,strict=True):
            orig=actual['pairs']['original']
            if orig!=h['pair']:raise ValueError('Original NLI pair changed')
            literal=actual['mentions']['assertion_subject']
            if design=='literal' and not literal:continue
            p=list(scores[orig]['p']);buys.add(orig)
            if design in ('subject','tested','both','lex_or_subject'):
                axes=('subject','tested') if design=='both' else ('subject',) if design=='lex_or_subject' else (design,)
                for axis in axes:
                    foil=actual['pairs'][axis]
                    if design=='lex_or_subject' and literal:continue
                    if not foil:
                        if not literal:p[:2]=[0.,0.]
                        continue
                    buys.add(foil);fake=scores[foil]['p']
                    for j in (0,1):
                        # A foil is an unmentioned alternative, never a labelled false
                        # statement. An ambiguous check sends the request to fallback.
                        if p[j]-fake[j]<.25:p[j]=0.
            p[2]=max(p[2],1.-p[0]-p[1]);table[orig]={'p':p};retained.append(h)
        return pool(retained,table,'latest'),buys
    return calculate


def main(size):
    if os.environ.get('WITNESS_STAGE')!='calendar_specificity_decisions_'+size:raise PermissionError('Budgeted CPU job only')
    protocol();finished('calendar_specificity_pilot')
    root=DEV/'calendar_pilot';base=root/'specificity'
    seal=read(base/'SEALED.json')
    if sha(base/'sources.json')!=seal['sources_sha256'] or sha(base/'outcomes.json')!=seal['outcomes_sha256']:raise ValueError('Specificity seal')
    spec=read(base/'sources.json');s=read(base/'outcomes.json');raw=read(root/'support/outcomes.json')
    bank=root/('reader_'+size)
    if sha(bank/'rows.jsonl')!=read(bank/'SEALED.json')['rows_sha256']:raise ValueError('Reader seal')
    ads={r['id']:r for r in jl(bank/'rows.jsonl')};maps={r['item_id']:r for r in raw['rows']}
    cases=sorted(read(root/'cases.json'),key=lambda x:(x['t1'],x['qid']))
    scores=s['scores'];policies={}
    for design in ('original','literal','subject','tested','both','lex_or_subject'):
        for alg in ('direct','signed'):
            f=evaluator(spec,scores,design)
            policies[alg+'_'+design]=replay(cases,maps,scores,raw['searches'],ads,alg,.8,'fresh',f)
    write(base/('decisions_'+size+'.json'),dict(arms=policies,source_seal=sha(base/'SEALED.json'),
         recipe_sha=sha(WS/'src/specificity_policy.py'),reader_sha=sha(bank/'SEALED.json'),
         eligibility="Foils refer to previously admitted dev FAQ entities in the reference small-reader stream. For a different reader this is an external historically available directory only, not that reader's own admission history."),
         immutable=True)
    print(len(policies),len(cases))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--size',choices=('small','large'),default='small')
    main(ap.parse_args().size)
