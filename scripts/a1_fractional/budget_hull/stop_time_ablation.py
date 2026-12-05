#!/usr/bin/env python3
"""Separate the value of keeping Wald's label from the value of its stopping time."""
import argparse,importlib.util,random,json
from collections import Counter
from pathlib import Path
import numpy as np
from pro_bounded_replay import data
def score(counts,exact):
    n=sum(counts.values())
    return sum(v*(v-1) for v in counts.values())/(n*(n-1))-2*sum((v/n)*exact[k] for k,v in counts.items())+float(np.dot(exact,exact))
def run(prior,rows,reps,seed,alphas):
    output=[]
    for i,(ident,p) in enumerate(rows):
        q=p**2.75;q/=q.sum()
        seqs=np.random.default_rng(seed+i).choice(len(p),size=(reps,640),p=p)
        counts={arm:Counter() for arm in ['wald','jk',*map(str,alphas)]}
        cost={arm:[] for arm in counts}
        for j,seq in enumerate(seqs):
            y,U,f=prior.candidate(seq,random.Random(seed+100005*i+j),'wald35_fallback')
            k,B,_=prior.candidate(seq,random.Random(seed+200001+100005*i+j),'adaptive_jk',1.0)
            counts['wald'][y]+=1;counts['jk'][k]+=1
            cost['wald'].append((U+31)//32*32);cost['jk'].append((B+31)//32*32)
            for a in alphas:
                z=y if f and a==3.5 else prior.choose(random.Random(seed+300007+100005*i+j),prior.powered_weights(Counter(map(int,seq[:U])),3.5 if f else a))
                counts[str(a)][z]+=1;cost[str(a)].append(cost['wald'][-1])
        output.append(dict(id=ident,l2={k:score(c,q) for k,c in counts.items()},physical={k:float(np.mean(v)) for k,v in cost.items()}))
    return output
def main():
    p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('out',type=Path);p.add_argument('--npz',type=Path,help='archived spectra directory; defaults to prior-adjacent outputs_r989aa7');a=p.parse_args()
    proj=importlib.util.spec_from_file_location('pq',a.prior);prior=importlib.util.module_from_spec(proj);proj.loader.exec_module(prior)
    D=data(a.npz or a.prior.parent/'outputs_r989aa7')
    dev=run(prior,D['dev'],256,106889,(2.75,3.0,3.5,4.0))
    avg={k:float(np.mean([x['l2'][k] for x in dev])) for k in ('2.75','3.0','3.5','4.0')}
    pick=min(avg,key=avg.get)
    (a.out.parent/'stop_time_devlock.json').write_text(json.dumps(dict(dev=avg,pick=pick)))
    hold=run(prior,D['holdout'],2048,553101,(float(pick),))
    boot=np.random.default_rng(51923).integers(0,len(hold),size=(20000,len(hold)))
    G={}
    for k in ('wald',pick,'jk'):
        v=np.asarray([x['l2'][k] for x in hold]); ref=np.asarray([x['l2']['wald'] for x in hold]); d=v-ref
        G[k]=dict(l2=float(v.mean()),delta_vs_wald=float(d.mean()),ci_delta_vs_wald=np.quantile(d[boot].mean(1),[.025,.975]).tolist(),cost=float(np.mean([x['physical'][k] for x in hold])))
    a.out.write_text(json.dumps(dict(pick=pick,summary=G,holdout=hold),indent=2));print(json.dumps(dict(pick=pick,summary=G),indent=2))
if __name__=='__main__':main()
