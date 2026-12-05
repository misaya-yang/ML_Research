#!/usr/bin/env python3
"""Shared-label-stream comparison against a hidden exact next-token target.

Candidate funcs see only a chronological token stream and their seed. The full
logit law is used only after each candidate returns. At 48 outputs/context,
empirical full TV is an upward-noisy diagnostic; head16+tail and score terms
are reported separately.
"""
from collections import Counter
from hashlib import sha256
import argparse,json,random,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"Claude_worksapce/A_STAR_Long/calm_quality"))
from collision_power import sample_collision

BUDGET=640
REPS=48
ALPHA=2.75
ARMS=("factorial","mix23","wald_fallback")
class Cutoff(Exception):pass
class Oracle:
    def __init__(self,seq):self.seq=seq;self.used=0
    def draw_one(self):
        if self.used>=len(self.seq):raise Cutoff
        x=int(self.seq[self.used]);self.used+=1
        return x
    def draw_batch(self,n):return [self.draw_one() for _ in range(n)]
def dist(c,k):
    if k==2:z={i:n*(n-1)/2 for i,n in c.items() if n>=2}
    elif k==3:z={i:n*(n-1)*(n-2)/6 for i,n in c.items() if n>=3}
    else:z={i:n*(n-1)*(n-.5)**(ALPHA-2) for i,n in c.items() if n>=2}
    if not z:return dist(c,k-1) if k==3 else dict(c)
    return z
def weighted(rng,z):
    u=rng.random()*sum(z.values())
    for k,v in z.items():
        u-=v
        if u<=0:return k
    return next(reversed(z))
def candidate(seq,rng,arm):
    if arm=="wald_fallback":
        o=Oracle(seq)
        try:return sample_collision(o,rng,str(ALPHA),r=2),o.used,False
        except Cutoff:return weighted(rng,dist(Counter(map(int,seq)),0)),len(seq),True
    c=Counter(map(int,seq))
    k=(3 if rng.random()<.75 else 2) if arm=="mix23" else 0
    return weighted(rng,dist(c,k)),len(seq),False
def context(p):
    with np.load(p,allow_pickle=False) as d:
        ident=str(d["context_id"]); split=str(d["split"])
        samples=d["sample"]; lp=d["logp"]
    assert len(samples)>=BUDGET*REPS
    assert np.isclose(np.exp(lp).sum(),1,rtol=1e-7)
    block=samples[:BUDGET*REPS].reshape(REPS,BUDGET)
    runs={a:[] for a in ARMS}
    for i,seq in enumerate(block):
        for arm in ARMS:
            seed=int(sha256((ident+":"+str(i)+":"+arm).encode()).hexdigest()[:16],16)
            runs[arm].append(candidate(seq,random.Random(seed),arm))
    q=np.exp(ALPHA*(lp-lp.max()));q/=q.sum()
    head=np.argsort(-q,kind="stable")[:16]
    res={}
    for arm,rs in runs.items():
        z,used,fb=map(np.array,zip(*rs))
        c=np.bincount(z,minlength=len(q));ph=c/REPS
        v=ph-q
        # Unbiased collision estimator of squared L2 discrepancy; may be negative.
        l2=float((c*(c-1)).sum()/(REPS*(REPS-1))-2*q[z].mean()+sum(q*q))
        res[arm]=dict(tv_full_empirical=float(np.abs(v).sum()/2),
            tv_head16_tail_empirical=float((np.abs(v[head]).sum()+abs(v[head].sum()))/2),
            l2_unbiased=l2,top16_excess=float(v[head].sum()),mean_draws=float(used.mean()),
            p95_draws=int(np.quantile(used,.95,method="higher")),fallback=float(fb.mean()))
    return dict(id=ident,split=split,methods=res)
def main():
    a=argparse.ArgumentParser();a.add_argument("inp",type=Path);a.add_argument("out",type=Path);a.add_argument("--split",default="holdout");x=a.parse_args()
    rows=[]
    for p in sorted(x.inp.glob("*.npz")):
        with np.load(p,allow_pickle=False) as z:
            if str(z["split"])!=x.split:continue
        rows.append(context(p))
    if not rows:raise RuntimeError("no requested split")
    rng=np.random.default_rng(12109);ix=rng.integers(0,len(rows),(4999,len(rows)))
    def vec(a,k):return np.array([r["methods"][a][k] for r in rows])
    def summ(v):return [float(v.mean()),*np.quantile(v[ix].mean(axis=1),[.025,.975]).tolist()]
    keys=rows[0]["methods"]["factorial"]
    out=dict(n=len(rows),physical_cap=BUDGET,reps=REPS,alpha=ALPHA,split=x.split,
        methods={a:{k:summ(vec(a,k)) for k in keys} for a in ARMS},
        contrasts={a:{k:summ(vec("wald_fallback",k)-vec(a,k)) for k in keys} for a in ARMS[:2]},rows=rows)
    x.out.write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k!="rows"},indent=2))
if __name__=="__main__":main()
