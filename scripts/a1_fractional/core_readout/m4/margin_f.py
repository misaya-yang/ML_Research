#!/usr/bin/env python3
"""Prospective fixed-α comparison: first-half cost margin vs independent half."""
import argparse,json,math,fcntl
from pathlib import Path
from collections import defaultdict
from replay42 import answer_law,features,load_file,cftp_components,ANCHOR,seeded,interval,boot,dump

def score(p,kfit):
    a=float(ANCHOR); k=int(a); z=lambda t:math.fsum(x**t for x in p)
    s=(k/kfit['mu'])**(a-k)
    H=2+sum(z(j) for j in range(2,k))
    thresh=(k-1)*z(a-1)
    U=z(k)*kfit['K']
    return min(U*(1-s),H-U*s)-thresh, H*(1-s)-thresh

def evaluate(rows,x,y):
    valid=[r for r in rows if r[x] is not None and r[y] is not None]
    pairs=[(r[x],r[y]) for r in valid]
    count=lambda p,q:sum(i==p and j==q for i,j in pairs)
    tp,fp,tn,fn=count(True,True),count(True,False),count(False,False),count(False,True)
    n=len(pairs)
    def metric(a,b):
        return {'point':a/b if b else None,'wilson95':interval(a,b)}
    return {'n':n,'TP':tp,'FP':fp,'TN':tn,'FN':fn,'accuracy':metric(tp+tn,n),
            'precision':metric(tp,tp+fp),'recall':metric(tp,tp+fn),'specificity':metric(tn,tn+fp),
            'majority_accuracy':max(tp+fn,tn+fp)/n if n else None}

def main(a):
    q=defaultdict(dict)
    for pid,i,l in load_file(a.source):
        if i in q[pid]:raise ValueError('duplicated answer row')
        q[pid][i]=l
    result=[]
    for pid,by in sorted(q.items()):
        ids=sorted(by); assert len(ids)==64 and ids==list(range(64))
        halves=[answer_law([by[i] for i in ix]) for ix in (range(32),range(32,64))]
        if not all(halves):continue
        fs=[features(p,ANCHOR) for p in halves]
        cs=[cftp_components(p,{2},seeded('mechanistic_margin_f',pid,h),a.reps)[2] for h,p in enumerate(halves)]
        sc=[score(p,k) for p,k in zip(halves,cs)]
        win=[s[0]>0 if not k['capped'] else None for s,k in zip(sc,cs)]
        result.append(dict(pid=pid,train_rule=win[0],test_win=win[1],test_gate=fs[1]['gate'],
                           excluded_train=sc[0][1]<=0,excluded_test=sc[1][1]<=0,score=sc))
    data=dict(alpha=str(ANCHOR),reps_per_half=a.reps,cohort=a.cohort,conditions='Fixed formula, 32 vs independent 32 draws; first-half labels only for prediction',
              win=evaluate(result,'train_rule','test_win'),gate=evaluate(result,'train_rule','test_gate'),
              excluded=sum(r['excluded_train'] for r in result),
              excluded_same_half_false_negative=sum(r['excluded_train'] and r['train_rule'] is True for r in result),
              excluded_next_half_wins=sum(r['excluded_train'] and r['test_win'] is True for r in result),
              rows=result)
    dump(a.out,data); print(json.dumps({k:v for k,v in data.items() if k!='rows'}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--reps',type=int,default=512);p.add_argument('--cohort',default='Qwen7B AIME60 archive');a=p.parse_args()
    # Replay priority: pause only explicitly managed extreme jobs for this CPU work.
    with (Path.home()/'a1_runs/extreme/replay_priority.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX);main(a)
