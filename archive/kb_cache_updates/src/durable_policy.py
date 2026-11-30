"""Learn a repair's realized downstream effect under a common continuation policy.

At each decision every learned comparator sees the same dated source checks.
The complete reference future is available only to train on other development
components. Re-use of an NLI result is not credited in this first comparison.
"""
import argparse
from collections import Counter,defaultdict
from dataclasses import dataclass
from functools import lru_cache
import os
import numpy as np
from sklearn.linear_model import Ridge
from build_cases import jl
from patch_policy import fold
from patch_decisions import clean
from score_cases import correct,norm
from study import DEV,WS,finished,protocol,read,sha,write
from support_actions import pool


@dataclass(frozen=True)
class Entry:
    since:int
    answer:str
    citation:str|None


EMPTY=Entry(-1,"",None)


class History:
    def __init__(self,rows,bank,signals,gold,scores):
        self.rows=sorted(rows,key=lambda x:x['t1']);self.bank=bank;self.signals=signals
        self.gold=gold;self.scores=scores;self.cluster=self.rows[0]['component']

    @lru_cache(maxsize=None)
    def inspect(self,t,entry):
        r=self.rows[t];current=self.bank[r['fresh_call']]
        fresh_s=(current['batch_model_s']+current['batch_encode_s'])/current['batch_n']
        fresh_entry=Entry(t,current['answer'],current['cited']) if clean(current['answer']) else EMPTY
        actions={'fresh':(current['answer'],fresh_entry,fresh_s)}
        if entry==EMPTY:return dict(menu=actions,reference='fresh',feature=None,weight=1.,common=0.,billed=0)
        actions['keep']=(entry.answer,entry,0.)
        previous=self.rows[entry.since]
        if r['top']==previous['top']:
            return dict(menu={'keep':actions['keep']},reference='keep',feature=None,weight=1.,common=0.,billed=0)
        rec=self.signals[r['item_id']]['by_previous_admission'].get(previous['t1'])
        nli=[0.,0.,0.,0.];common=0.;billed=0;reference='fresh'
        if rec:
            past,new=(pool(rec[k]['hits'],self.scores,'latest') for k in ('previous','direct'))
            pe,pc=past['entail'],past['contra'];ne,nc=new['entail'],new['contra']
            nli=[pe,pc,ne,nc];margin=ne-nc+.25*(pc-pe)
            pairs={hit['pair'] for k in ('previous','direct') for hit in rec[k]['hits']}
            common=sum(self.scores[k]['model_s']+self.scores[k]['encode_s'] for k in pairs);billed=len(pairs)
            decision=None
            if ne>=.8 and margin>.1:decision=('Yes',new['source_e'])
            elif nc>=.8 and margin<-.1:decision=('No',new['source_c'])
            if decision:
                a,s=decision;actions['patch']=(a,Entry(t,a,s),0.);reference='patch'
        same=sum(self.rows[i]['top']==self.rows[i-1]['top'] for i in range(1,t))
        survive=(1.+same)/(2.+max(0,t-1))
        planned=len(self.rows)-t
        lifetime=sum(survive**k for k in range(planned))
        feature=[*nli,nli[2]-nli[0],nli[3]-nli[1],float(rec is not None),float(reference=='patch'),
                 float(norm(entry.answer)=='yes'),float(norm(entry.answer)=='no'),(t-entry.since)/len(self.rows),
                 t/len(self.rows),survive,lifetime, len(set(r['top'])&set(previous['top']))/max(1,len(set(r['top'])|set(previous['top'])))]
        return dict(menu=actions,reference=reference,feature=feature,weight=lifetime,common=common,billed=billed)

    def follow(self,t,entry,first=None,policy=None):
        result=[]
        for i in range(t,len(self.rows)):
            view=self.inspect(i,entry)
            op=first if i==t and first is not None else policy(view) if policy else view['reference']
            a,entry,extra=view['menu'][op];ref=self.gold[self.rows[i]['item_id']]['new']
            ok=correct(a,ref) if ref['status']=='unique' else None
            result.append(dict(step=i,item_id=self.rows[i]['item_id'],component=self.cluster,date=self.rows[i]['t1'],action=op,answer=a,
                correct=ok,state=(entry.since,entry.answer,entry.citation),seconds=view['common']+extra,nli_pairs=view['billed']))
        return result

    def forks(self):
        state=EMPTY;records=[]
        for t,r in enumerate(self.rows):
            info=self.inspect(t,state)
            if info['feature'] is not None:
                keep=self.follow(t,state,'keep')
                for action in ('fresh','patch'):
                    if action not in info['menu']:continue
                    other=self.follow(t,state,action)
                    diffs=[]
                    for on,off in zip(other,keep,strict=True):
                        if on['correct'] is None or off['correct'] is None:
                            advantage=0 if norm(on['answer'])==norm(off['answer']) else None
                        else:advantage=int(on['correct'])-int(off['correct'])
                        diffs.append((advantage,on['seconds']-off['seconds']))
                        if on['state']==off['state']:break
                    if diffs[0][0] is None:continue
                    known=all(y is not None for y,c in diffs)
                    records.append(dict(id=r['item_id'],cluster=self.cluster,action=action,x=info['feature'],life=info['weight'],
                       immediate=diffs[0][0],instant_cost=diffs[0][1],durable=sum(y for y,c in diffs) if known else None,
                       lifetime_cost=sum(c for y,c in diffs),terms=len(diffs)))
            _,state,_=info['menu'][info['reference']]
        return records


def train(rows,family,price):
    plans={}
    for choice in ('fresh','patch'):
        rr=[x for x in rows if x['action']==choice and x['durable'] is not None]
        if not rr:continue
        # Keep the actual same training support across the three comparisons.
        y=[]
        for x in rr:
            if family=='durable':
                y.append(x['durable']-price*x['lifetime_cost'])
            elif family=='frequency':
                y.append(x['life']*x['immediate']-price*x['instant_cost'])
            else:y.append(x['immediate']-price*x['instant_cost'])
        model=Ridge(alpha=12.).fit([x['x'] for x in rr],y)
        plans[choice]=(model.coef_,float(model.intercept_))
    def choose(view):
        if view['feature'] is None:return view['reference']
        scores={'keep':0.}
        for a in plans:
            if a in view['menu']:
                coef,intercept=plans[a];scores[a]=float(np.dot(coef,view['feature'])+intercept)
        return max(scores,key=scores.get)
    return choose


def run(grade,size):
    if os.environ.get('WITNESS_STAGE')!=f'durable_policy_{grade}_{size}':raise PermissionError('Supervised developer job only')
    protocol();finished('calendar_support_'+grade);finished('calendar_gold')
    root=DEV/('calendar_'+grade);src=root/'support/outcomes.json';checks=read(src)
    gen=root/('reader_'+size)
    if read(gen/'SEALED.json')['rows_sha256']!=sha(gen/'rows.jsonl'):raise ValueError('Reader seal')
    output={x['id']:x for x in jl(gen/'rows.jsonl')};signals={x['item_id']:x for x in checks['rows']}
    gold={x['item_id']:x for x in jl(DEV/'calendar/calendar_gold.jsonl')}
    groups=defaultdict(list)
    for c in read(root/'cases.json'):groups[c['qid']].append(c)
    history={q:History(rs,output,signals,gold,checks['scores']) for q,rs in groups.items()}
    forks=[x for h in history.values() for x in h.forks()]
    details=defaultdict(list)
    for tr in range(5):
        training=[x for x in forks if fold(x['cluster'],'durable-policy-evaluation')!=tr]
        testing=[h for h in history.values() if fold(h.cluster,'durable-policy-evaluation')==tr]
        for h in testing:details['fixed_signed'].extend(h.follow(0,EMPTY))
        for price in (0.,.08,.20):
            for method in ('instant','frequency','durable'):
                policy=train(training,method,price)
                for h in testing:details[f'{method}_{price}'].extend(h.follow(0,EMPTY,policy=policy))
    summary={}
    for k,rs in details.items():
        counts=Counter()
        for row in rs:
            counts['requests']+=1;counts[row['action']]+=1;counts['metered_model_s']+=row['seconds'];counts['nli_pairs_no_memo']+=row['nli_pairs']
            if row['correct'] is not None:counts['graded']+=1;counts['correct']+=bool(row['correct'])
        summary[k]=dict(counts)
    out=root/('durable_'+size)
    write(out/'forks.json',forks,immutable=True);write(out/'decisions.json',dict(details),immutable=True)
    write(out/'metrics.json',dict(policies=summary,source_check_bank_sha256=sha(src),reader_sha256=sha(gen/'SEALED.json'),
        known_forks=sum(x['durable'] is not None for x in forks),all_forks=len(forks),decisions_sha256=sha(out/'decisions.json'),forks_sha256=sha(out/'forks.json'),
        estimand="Developer component cross-fit. Same subsequent policy in both counterfactuals until complete per-entry state equality or end of the fixed FAQ schedule. Unknown diverging labels have no point label. No cross-request NLI memo or end-to-end cost claim. Ground truth is used only for training other components and separately scoring evaluation."),
        immutable=True)
    print({k:(v['correct'],round(v['metered_model_s'],2)) for k,v in summary.items()})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--grade',choices=('pilot','all'),default='pilot');ap.add_argument('--size',choices=('small','large'),default='small')
    a=ap.parse_args();run(a.grade,a.size)
