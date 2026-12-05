#!/usr/bin/env python3
"""Pro's fixed-attempt E/O/U mechanism, bounded raw-label audit."""
import argparse, json, math, random, sys
from pathlib import Path
import numpy as np
from scipy.stats import beta, binom
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'Claude_worksapce/A_STAR_Long/calm_quality'))
from fractional_power import proposal
class Oracle:
    def __init__(self,labels): self.labels=iter(labels); self.used=0
    def draw_one(self): self.used+=1; return int(next(self.labels))
    def draw_batch(self,n): return [self.draw_one() for _ in range(n)]
def attempt(o,rng,n,L,J):
    yes,x=proposal(o,rng,2,n)
    if not yes: return 1
    for j in range(1,J+1):
        seen=set()
        y=None
        for _ in range(L):
            y=o.draw_one()
            if y in seen: break
            seen.add(y); y=None
        # Uniform position among the stopped block, including second copy.
        hit=(int(x in seen)+int(y==x))
        if hit and rng.randrange(len(seen)+int(y is not None))<hit: return 0
        if rng.randrange(4*j)<3: return 1
    return 2
CONFIG=[(n,L,J) for n,L,J in [(2,4,4),(4,4,4),(4,8,4),(4,8,8),(8,8,4),(8,8,8),(8,12,6),(16,12,6),(24,12,6),(32,8,4),(4,4,16)]]
def run(p,config,reps,seed,delta):
    n,L,J=config; m=3*n+L*J; K=640//m
    rg=np.random.default_rng(seed); py=random.Random(seed); hits=np.zeros(3,int); raw=0
    for row in rg.choice(len(p),size=(reps,m),p=p):
        o=Oracle(row); hits[attempt(o,py,n,L,J)]+=1; raw+=o.used
    a,other,u=map(int,hits); valid=a+u
    al=float(beta.ppf(delta,a,reps-a+1)) if a else 0.
    uh=float(beta.ppf(1-delta,u+1,a)) if a else 1.
    pa=a/reps; ar=raw/reps
    return dict(config=config,a=a,O=other,U=u,K=K,assessment_reps=reps,one_attempt_mean=ar,point_bound=max((1-pa)**K,u/max(1,valid)),certificate=max((1-al)**K,uh),audit_draws=raw,mean_total_draws=ar*sum((1-pa)**k for k in range(K)))
def data(directory):
    out={'dev':[],'holdout':[]}
    for f in sorted(directory.glob('*.npz')):
        with np.load(f,allow_pickle=False) as z:
            s=str(z['split']); v=z['logp'].astype(float); p=np.exp(v-v.max()); p/=p.sum()
        if s in out: out[s].append((f.stem,p))
    assert [len(out[x]) for x in out]==[16,32]
    return out
def pilot_gate(p,r,t):
    q=p**2.75; q/=q.sum()
    # Events of >=t votes are disjoint for t>r/2. After declining, exact arm is independent.
    g=binom.sf(t-1,r,p); w=g.sum()
    return [float(w),float(0.5*abs(g-w*q).sum()),float(np.dot(g,1-q))]
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('input',type=Path); ap.add_argument('out',type=Path); a=ap.parse_args()
    D=data(a.input); train=[]
    for i,c in enumerate(CONFIG):
        rows=[run(p,c,256,100011+j,.025) for j,(_,p) in enumerate(D['dev'])]
        train.append(dict(config=c,avg_point=float(np.mean([r['point_bound'] for r in rows])),dev_under_3pct=sum(r['point_bound']<=.03 for r in rows),mean_draws=float(np.mean([r['mean_total_draws'] for r in rows]))))
    train.sort(key=lambda r:(-r['dev_under_3pct'],r['avg_point'],r['mean_draws']))
    picked=train[0]['config']
    (a.out.parent/'dev_lock.json').write_text(json.dumps({'train':train,'chosen':picked,'simultaneous_delta':.05/64},indent=2))
    val=[dict(id=i,**run(p,picked,2048,200031+j,.05/64)) for j,(i,p) in enumerate(D['holdout'])]
    pilot={}
    for s,rows in D.items():
        pilot[s]={f'{r}/{t}':np.mean([pilot_gate(p,r,t) for _,p in rows],axis=0).tolist() for r,t in [(4,3),(4,4),(8,6),(8,7),(8,8),(16,12),(16,14),(16,16)]}
    res=dict(train=train,holdout=val,analytic_pilot_columns=['gate_probability','exact_single_token_tv_for_independent_uncapped_fallback','coupling_mismatch_upper'],analytic_pilot=pilot,average_audit_draws=float(np.mean([r['audit_draws'] for r in val])),certificate_3pct=sum(r['certificate']<=.03 for r in val),point_3pct=sum(r['point_bound']<=.03 for r in val),mean_draws=float(np.mean([r['mean_total_draws'] for r in val])),mean_certificate=float(np.mean([r['certificate'] for r in val])))
    a.out.write_text(json.dumps(res,indent=2)); print(json.dumps({k:v for k,v in res.items() if k not in ('holdout','train')},indent=2))
if __name__=='__main__': main()
