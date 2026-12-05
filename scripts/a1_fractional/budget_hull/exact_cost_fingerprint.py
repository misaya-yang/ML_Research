#!/usr/bin/env python3
"""Matched raw-label costs and risk curves for eventual-exact powering methods."""
import argparse,json,random,hashlib
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.special import logsumexp
from scipy.stats import spearmanr
from pro_bounded_replay import data
from head_budget_replay import Cutoff,Oracle
from collision_power import sample_collision
from fractional_power import sample_old,sample_reject,parse_power,power_coin

def balanced_mendo(o,rng,alpha):
    k,b=parse_power(alpha)
    def sample_k(i):
        if i==1:return o.draw_one()
        while True:
            a=sample_k(i//2)
            if sample_k(i-i//2)==a:return a
    while True:
        x=sample_k(k)
        if power_coin(rng,b,lambda:o.draw_one()==x):return x
ALPHAS=('2.25','2.75','3.5')
ARMS={'wald':sample_collision,'cftp_mendo':sample_old,'direct':sample_reject,'balanced_mendo':balanced_mendo}
CUTS=(128,512,2048,4096)
def load(path):
    out=[]
    for file in sorted(path.glob('*.npz')):
        with np.load(file,allow_pickle=False) as d:
            if str(d['split'])!='holdout':continue
            x=d['logp'].astype(float)
        x=x-logsumexp(x)
        out.append((file.stem,x))
    if not out:raise ValueError('empty holdout')
    return out
def digest(b):return hashlib.sha256(b).hexdigest()
def run(directory,reps,checkpoint=None):
    out={a:[] for a in ALPHAS}; panel=load(directory)
    for i,(name,lp) in enumerate(panel):
        job=None if checkpoint is None else checkpoint/(name+'.json')
        identity=dict(index=i,source=digest((directory/(name+'.npz')).read_bytes()),reps=reps,alphas=ALPHAS,script=digest(Path(__file__).read_bytes()))
        identity['alphas']=list(identity['alphas'])
        if job is not None and job.exists():
            saved=json.loads(job.read_text())
            if saved['identity']!=identity:raise ValueError(f'stale checkpoint: {job}')
            for a,row in saved['rows'].items():out[a].append(row)
            continue
        p=np.exp(lp); p/=p.sum()
        draws=np.random.default_rng(573198+i).choice(len(p),size=(reps,4096),p=p)
        for a_idx,a in enumerate(ALPHAS):
            f=float(a); z=logsumexp(f*lp)
            r=float(np.exp(logsumexp((f-1)*lp)-z))
            j=float(np.exp(logsumexp((f-2)*lp)-z))
            q=np.exp(f*lp-z)
            row={'id':name,'R':r,'sqrt_moment_scale':j**.5,'q_top':float(q.max()),'arms':{}}
            for k,(arm,fn) in enumerate(ARMS.items()):
                t=[]
                for s,seq in enumerate(draws):
                    o=Oracle(seq)
                    try:fn(o,random.Random(703185239+i*5909+s*5771+k*91711+a_idx*17043),a); t.append(o.i)
                    except Cutoff:t.append(4097)
                t=np.asarray(t); cost=np.minimum(t,4096)
                row['arms'][arm]={'completed_by':[float(np.mean(t<=b)) for b in CUTS], 'rmst':float(cost.mean()),'truncated_rms':float(np.mean(cost.astype(float)**2)**.5),'draws_hist':sorted(Counter(map(int,t)).items())}
            out[a].append(row)
        if job is not None:
            pending=job.with_suffix('.part')
            pending.write_text(json.dumps(dict(identity=identity,rows={a:out[a][-1] for a in ALPHAS})))
            pending.replace(job)
    return out
def summarized(out):
    out2={}; rng=np.random.default_rng(741267)
    for a,rows in out.items():
        b=rng.integers(0,len(rows),size=(10000,len(rows)))
        out2[a]={}
        for key in ARMS:
            out2[a][key]={'delivery':np.mean([x['arms'][key]['completed_by'] for x in rows],axis=0).tolist(),'rmst':float(np.mean([x['arms'][key]['rmst'] for x in rows]))}
        cost=np.asarray([x['arms']['wald']['rmst'] for x in rows]); R=np.asarray([x['R'] for x in rows])
        out2[a]['rho_log_R_vs_rmst']=float(spearmanr(R,cost).statistic)
        for key in ('cftp_mendo','direct','balanced_mendo'):
            delta=np.array([x['arms']['wald']['completed_by'][2]-x['arms'][key]['completed_by'][2] for x in rows]);out2[a]['delta_2048_vs_'+key]=[float(delta.mean()),*np.quantile(delta[b].mean(1),[.025,.975]).tolist()]
    return out2
def main():
    p=argparse.ArgumentParser();p.add_argument('panel',type=Path);p.add_argument('out',type=Path);p.add_argument('--reps',type=int,default=48);a=p.parse_args()
    cp=a.out.with_suffix('.checkpoints');cp.mkdir(parents=True,exist_ok=True)
    pad=run(a.panel,a.reps,cp); stats=summarized(pad)
    a.out.write_text(json.dumps(dict(reps=a.reps,cuts=CUTS,summary=stats,details=pad),indent=2));print(json.dumps(stats,indent=2))
if __name__=='__main__':main()
