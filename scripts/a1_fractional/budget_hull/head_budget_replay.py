#!/usr/bin/env python3
"""Only keep head labels learned from a paid pilot; exact powering on accepted label stream."""
import argparse,json,random
from collections import Counter
from pathlib import Path
import numpy as np
from pro_bounded_replay import data
from collision_power import sample_collision
from deadline_empirical_bound import upper
class Cutoff(Exception):pass
class Oracle:
    def __init__(self,ls,head=None):self.ls=ls;self.head=head;self.i=0
    def draw_one(self):
        while self.i<len(self.ls):
            y=int(self.ls[self.i]); self.i+=1
            if self.head is None or y in self.head:return y
        raise Cutoff
def eval_panel(panel,specs,reps,seed):
    all_rows={str(s):[] for s in specs}
    for j,(ident,p) in enumerate(panel):
        q=p**2.75;q/=q.sum()
        labels=np.random.default_rng(seed+j).choice(len(p),size=(reps,640),p=p)
        for s in specs:
            n,k=s; raw=[]; errors=[]; misses=[]
            for i,r in enumerate(labels):
                head=set(x for x,_ in Counter(map(int,r[:n])).most_common(k)) if n else None
                tail=1-sum(q[x] for x in head) if n else 0.
                o=Oracle(r[n:],head); rng=random.Random((seed+j)*100000+i); timeout=False
                try:sample_collision(o,rng,'2.75')
                except Cutoff:timeout=True
                raw.append(((n+o.i+31)//32)*32)
                # Exact head/full coupling plus timeout; all paths retained.
                errors.append(1. if timeout else max(0.,tail))
                misses.append(timeout)
            all_rows[str(s)].append(dict(id=ident,raw=float(np.mean(raw)),upper_score=float(np.mean(errors)),timeouts=int(sum(misses)),p95=int(np.quantile(raw,.95,method='higher'))))
    return all_rows
def summary(rows,reps):
    er=float(np.mean([r['upper_score'] for r in rows]))
    return dict(cost=float(np.mean([r['raw'] for r in rows])),score=er,cert=float(upper(er*len(rows)*reps,len(rows)*reps,.025)),timeout=sum(r['timeouts'] for r in rows)/(len(rows)*reps))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('input',type=Path);ap.add_argument('out',type=Path);a=ap.parse_args()
    D=data(a.input); configs=[(0,0)]+[(n,k) for n in (8,16,32,64) for k in (2,4,8,16,32) if k<n]
    dev=eval_panel(D['dev'],configs,96,414242)
    rank={s:summary(rows,96) for s,rows in dev.items()}
    ok=[s for s in configs[1:] if rank[str(s)]['score']<=.03]
    chosen=min(ok,key=lambda x:rank[str(x)]['cost']) if ok else min(configs[1:],key=lambda x:rank[str(x)]['score'])
    (a.out.parent/'head_devlock.json').write_text(json.dumps(dict(chosen=chosen,rank=rank,threshold=.03),indent=2))
    val=eval_panel(D['holdout'],[(0,0),chosen],512,771405)
    out=dict(chosen=chosen,dev_overall=rank,holdout={s:summary(rows,512) for s,rows in val.items()},holdout_rows=val)
    a.out.write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k in ('chosen','holdout')},indent=2))
if __name__=='__main__':main()
