#!/usr/bin/env python3
"""Matched integer and fractional architecture sweep; CPU, no GPU runtime claims."""
import argparse,json,random,hashlib
from pathlib import Path
from fractions import Fraction
import numpy as np
from scipy.special import logsumexp
from cbr_pool_cpu import pooled,Stream,Budget
from fractional_power import cftp,power_coin
from collision_power import stopped_coin
CAP=4096
def balanced(o,k):
    if k==1:return o.draw_one()
    while True:
        x=balanced(o,k//2)
        if balanced(o,k-k//2)==x:return x
def direct(o,k):
    while True:
        x=o.draw_one()
        if all(o.draw_one()==x for _ in range(k-1)):return x
def sampler(o,r,k,beta,prop,gate):
    def pick():
        if prop=='pool':return pooled(o,r,k)
        if prop=='cftp':return cftp(o,k)
        if prop=='recursive':return balanced(o,k)
        return direct(o,k)
    if not beta:return pick()
    while True:
        x=pick()
        if power_coin(r,beta,lambda: stopped_coin(o,r,x,r=gate)):return x
def run(rows,sweeps,reps,seed):
    out={}
    for j,(name,p) in enumerate(rows):
        tape=np.random.default_rng(j+seed).choice(len(p),size=(reps,CAP),p=p)
        for g,(k,b) in enumerate(sweeps):
            a=str(Fraction(k)+b)
            if a not in out:out[a]=[]
            arms=[('pool',1),('cftp',1),('recursive',1),('direct',1)] if not b else [
              ('cftp',1),('cftp',2),('cftp',k),('recursive',2),('recursive',k),('pool',1),('pool',2),('pool',k)]
            terms={}
            for h,(prop,r) in enumerate(dict.fromkeys(arms)):
                v=[]
                for i,ls in enumerate(tape):
                    o=Stream(ls)
                    try:sampler(o,random.Random(4099231+23497*j+5771*i+911*h+701*g),k,b,prop,r);v.append(o.n)
                    except Budget:v.append(CAP+1)
                x=np.asarray(v);terms[prop+str(r)]=[float(np.minimum(x,CAP).mean()),float((x<=512).mean()),float((x<=CAP).mean())]
            out[a].append(dict(id=name,terms=terms))
    return out
def holdout_paths(directory):
    for path in directory.glob('*.npz'):
        with np.load(path,allow_pickle=False) as z:
            if str(z['split'])=='holdout': yield path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('npz',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--n',type=int,default=96);ap.add_argument('--reps',type=int,default=64);v=ap.parse_args()
    hashes=lambda p:hashlib.sha256(('a1-high-k-frozen-v1|'+p.stem).encode()).hexdigest()
    paths=sorted(holdout_paths(v.npz),key=hashes)[:v.n]; cases=[]
    if len(paths)!=v.n:raise ValueError('requested panel too small')
    for p in paths:
        with np.load(p,allow_pickle=False) as z:
            x=z['logp'].astype(float)
        f=np.exp(x-logsumexp(x));f/=f.sum();cases.append((p.stem,f))
    synth=[(f'uniform{n}',np.ones(n)/n) for n in (3,16,64)]
    I=[(k,Fraction(0)) for k in (2,3,4,5,8)]
    F=[(k,Fraction(3,4)) for k in (1,2,3,4,5)]
    configs=[('real_integer',cases,I,v.reps),('real_fractional',cases,F,v.reps),('uniform_integer',synth,I,max(192,v.reps))]
    bundles={}
    for j,(name,p,s,reps) in enumerate(configs):
       rows=run(p,s,reps,605321+20471*j)
       summaries={f:{arm:np.mean([r['terms'][arm] for r in ls],axis=0).tolist() for arm in ls[0]['terms']} for f,ls in rows.items()}
       bundles[name]=dict(rows=rows,summary=summaries)
       print(name,json.dumps(summaries),flush=True)
       temp=v.out.with_suffix('.part');temp.write_text(json.dumps(bundles,indent=2));temp.replace(v.out)
if __name__=='__main__':main()
