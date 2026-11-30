"""Forecast strict task-reweighting reversals, drawing both margins from the same item panel."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

import numpy as np
from study import OLD_SRC, module

original=module(OLD_SRC/"forecast.py")


def interaction_signal(A,B):
    def interactions(roles):
        y=np.stack([x.mean(0) for x in roles])
        return y-y.mean(0,keepdims=True)-y.mean(1,keepdims=True)+y.mean()
    ia=interactions(A)
    ib=interactions(B)
    na=np.array([len(x) for x in A],dtype=float)
    nb=np.array([len(x) for x in B],dtype=float)
    signal=max(0.,float(np.mean(ia*ib)))
    noise=float(np.mean((ia-ib)**2*(na*nb/(na+nb)**2)[:,None]))
    rho=signal/(signal+noise) if signal+noise>0 else 0.
    return dict(reliability=rho,interaction_signal=signal,interaction_noise=noise)


class Directions:
    def __init__(self,frozen):
        rows=frozen["rows"]
        self.K=frozen["alert_budget"]
        self.model_names=frozen["models"]
        self.tasks=frozen["tasks"]
        self.left=np.array([r["left"] for r in rows[::2]],dtype=int)
        self.right=np.array([r["right"] for r in rows[::2]],dtype=int)
        self.hi=np.array([[float(Fraction(w)) for w in r["weights"]] for r in rows[::2]])
        self.neutral=np.array([all(Fraction(w)==Fraction(1,len(self.tasks)) for w in r["weights"]) for r in rows[::2]])
        if len(rows)%2 or not all(a["direction"]==1 and b["direction"]==-1 and
            (a["left"],a["right"])==(b["left"],b["right"]) for a,b in zip(rows[::2],rows[1::2],strict=True)):
            raise ValueError("Expected both ordered endpoints for each unordered model pair")

    def flags(self,means,include_possible=False):
        n=means[0].shape[0]
        uniform=np.zeros((n,len(self.left)))
        weighted=np.zeros_like(uniform)
        for ti,task in enumerate(means):
            d=task[:,self.left]-task[:,self.right]
            uniform+=d
            weighted+=d*self.hi[:,ti]
        uniform/=len(means)
        mirror=2*uniform-weighted
        flags=np.zeros((n,2*len(self.left)),dtype=bool)
        flags[:,::2]=(uniform < -1.e-12)&(weighted > 1.e-12)
        flags[:,1::2]=(uniform > 1.e-12)&(mirror < -1.e-12)
        if include_possible:
            possible=np.zeros_like(flags)
            possible[:,::2]=(uniform < 1.e-12)&(weighted > -1.e-12)&~self.neutral
            possible[:,1::2]=(uniform > -1.e-12)&(mirror < 1.e-12)&~self.neutral
            return flags,possible
        return flags

    def choose(self,probabilities):
        p=np.asarray(probabilities)
        if p.shape!=(2*len(self.left),) or not np.all(np.isfinite(p)):raise ValueError("Invalid probability axis")
        ix=[2*i+int(p[2*i+1]>p[2*i]) for i in range(len(self.left))]
        return sorted(ix,key=lambda i:(-float(p[i]),i))[:self.K]


def sample_batches(roles,sizes,draws,batch,seed,*,bayesian=False,reliability=1):
    rng=np.random.default_rng(seed)
    if not 0<=reliability<=1:raise ValueError("Invalid shrinkage weight")
    if len(roles)!=len(sizes) or any(not isinstance(n,(int,np.integer)) or n<=0 for n in sizes):
        raise ValueError("Expected a positive simulated target size for every task")
    pool=np.vstack(roles) if reliability<1 else None
    task_count=len(roles)
    for start in range(0,draws,batch):
        b=min(batch,draws-start)
        probs=[]
        for mat in roles:
            if bayesian:
                tmp=rng.standard_exponential((b,len(mat)))
                probs.append(tmp/tmp.sum(axis=1,keepdims=True))
            else:probs.append(np.full(len(mat),1/len(mat)))
        means=[]
        for t,(h,mat) in enumerate(zip(sizes,roles,strict=True)):
            if reliability==1:
                weights=probs[t];scores=mat
            else:
                weights=np.concatenate([q*((reliability if k==t else 0)+(1-reliability)/task_count)
                                        for k,q in enumerate(probs)],axis=-1)
                weights=weights/weights.sum(axis=-1,keepdims=True)
                scores=pool
            counts=rng.multinomial(int(h),weights,size=None if bayesian else b)
            means.append(counts@scores/h)
        yield means


def simulate(geom,bank,sizes,draws,batch,seed,*,bayesian=False,reliability=1,alerts=None,protect_bounds=False):
    n=2*len(geom.left)
    event_counts=np.zeros(n,dtype=np.int64)
    possible_counts=np.zeros(n,dtype=np.int64) if protect_bounds else None
    totals=[]
    recorded={k:[] for k in (alerts or {})}
    for panel in sample_batches(bank,sizes,draws,batch,seed,bayesian=bayesian,reliability=reliability):
        if protect_bounds:
            flag,possible=geom.flags(panel,True)
            possible_counts+=possible.sum(0)
        else:
            flag=geom.flags(panel)
        event_counts+=flag.sum(0)
        if alerts:
            totals.extend(flag.sum(1).tolist())
            for name,indices in alerts.items():recorded[name].extend(flag[:,indices].sum(1).tolist())
    return (event_counts,totals,recorded,possible_counts) if protect_bounds else (event_counts,totals,recorded)


def make_forecast(A,B,h_sizes,names,tasks,K=17,seed=261129,draws=16384,batch=128):
    if tuple(names)!=tuple(sorted(names)) or K>len(names)*(len(names)-1)//2:
        raise ValueError("Invalid alert budget or model axis")
    f=original.forecasts(A,B,h_sizes,names,tasks,0.,K)
    geom=Directions(f);shrink=interaction_signal(A,B);bank=[np.vstack([a,b]) for a,b in zip(A,B,strict=True)]
    regs=(("paired_predictive",True,shrink["reliability"]),("joint_empirical",False,1.),("joint_bayes_unshrunk",True,1.))
    for name,bayesian,rho in regs:
        # Shared random stream for tied model variants makes equivalent laws give identical calls.
        counts,_,_=simulate(geom,bank,h_sizes,draws,batch,seed,bayesian=bayesian,reliability=rho)
        f["selected"][name]=geom.choose(counts)
        for row,k in zip(f["rows"],counts,strict=True):row["scores"][name]=float(k)/draws
    f.update(primary="paired_predictive",estimation=shrink,draws=draws,seed=seed,
             probability_scope="Task-mixture posterior-predictive model; prospective actual precision is tested separately.")
    return f


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,help="JSON with models, tasks, A and B arrays indexed by task/item/model, future_sizes and K")
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--draws",type=int,default=16384)
    args=parser.parse_args();d=json.loads(args.input.read_text())
    if args.draws<128:raise ValueError("Choose at least 128 simulation draws")
    A=[np.array(y,dtype=float) for y in d["A"]];B=[np.array(y,dtype=float) for y in d["B"]]
    f=make_forecast(A,B,d["future_sizes"],d["models"],d["tasks"],d["K"],draws=args.draws)
    with args.output.open("x") as out:json.dump(f,out,allow_nan=False,separators=(",",":"))


if __name__=="__main__":main()
