#!/usr/bin/env python3
"""Exact-on-success integer batches with independent fallback; archived CALM replay."""
import argparse, gzip, json, hashlib, itertools
from fractions import Fraction
from pathlib import Path
import numpy as np

ALPHA=2.75
B=640
K=384
PLANS=[(448,160,32),(512,96,32),(352,256,32),(576,32,32)]

def choose(x,r):
    if r==2:return x*np.maximum(x-1,0)//2
    return x*np.maximum(x-1,0)*np.maximum(x-2,0)//6

def exact_batch(c,r):
    """Unconditional weights for a single batch, valid categories only."""
    w=choose(c,r)
    h=np.argmax(c,axis=1)
    idx=np.arange(len(c)); m=c[idx,h]
    sec=c.copy(); sec[idx,h]=-1
    m2=sec.max(axis=1)
    restmax=np.broadcast_to(m[:,None],c.shape).copy()
    restmax[idx,h]=np.maximum(m2,m-r)
    D=w.sum(axis=1)[:,None]-w+choose(np.maximum(c-r,0),r)+choose(restmax+r,r)-choose(restmax,r)
    z=np.divide(w,D,dtype=float,where=D>0,out=np.zeros_like(w,float))
    assert np.all(z.sum(axis=1)<=1+1e-12)
    return z

def norm(c):
    v=c.sum(axis=-1,keepdims=True)
    return np.divide(c,v,out=np.zeros_like(c,float),where=v>0)
def aug(z):
    z=np.asarray(z)
    return np.r_[z,np.clip(1-z.sum(),0,1)]
def tv(a,b): return float(.5*np.abs(a-b).sum())

def self_test():
    p=(Fraction(1,2),Fraction(1,3),Fraction(1,6))
    for r in (2,3):
        for n in range(r,7):
            out=np.zeros(2)
            for seq in itertools.product(range(3),repeat=n):
                prob=Fraction(1)
                for j in seq:prob*=p[j]
                c=np.bincount(seq,minlength=3)[:2]  # third label invalid
                out+=float(prob)*exact_batch(c[None,:],r)[0]
            assert out.sum()>0
            assert np.allclose(out/out.sum(),norm(np.array([float(x**r) for x in p[:2]])),atol=1e-13)
    return True

def stable_seed(*x):return int.from_bytes(hashlib.sha256(repr(x).encode()).digest()[:8],"little")
def run(c,rc,ident,fold,stage):
    rng=np.random.default_rng(stable_seed(ident,fold))
    p=norm(c); target=aug(norm(rc[:-1].astype(float)**ALPHA))
    def sample(n):return rng.multinomial(n,p,size=K)[:,:-1]
    c640=sample(B)
    w2=choose(c640,2);w3=choose(c640,3)
    e=norm(c640)
    f=norm(c640*np.maximum(c640-1,0)*np.maximum(c640-.5,0)**(ALPHA-2))
    f=np.where((f.sum(axis=1)>0)[:,None],f,e)
    a2=norm(w2);a2=np.where((a2.sum(axis=1)>0)[:,None],a2,e)
    a3=norm(w3);a3=np.where((a3.sum(axis=1)>0)[:,None],a3,a2)
    methods={}
    methods["factorial"]=(aug(f.mean(axis=0)),B,1.,1.)
    methods["plug_mix23"]=(aug((.25*a2+.75*a3).mean(axis=0)),B,1.,1.)
    b2=exact_batch(c640,2).mean(axis=0);b3=exact_batch(c640,3).mean(axis=0)
    methods["exact_mixed_single_batch"]=(aug(.25*b2+.75*b3),B,float(b3.sum()),float(b2.sum()))
    for n3,n2,n1 in PLANS:
        q3=exact_batch(sample(n3),3).mean(axis=0);q2=exact_batch(sample(n2),2).mean(axis=0)
        q1=norm(sample(n1)).mean(axis=0)
        acc3=np.clip(q3.sum(),0,1);acc2=np.clip(q2.sum(),0,1)
        law=q3+(1-acc3)*q2+(1-acc3)*(1-acc2)*q1
        raw=n3+(1-acc3)*n2+(1-acc3)*(1-acc2)*n1
        methods[f"exact{n3}_{n2}_{n1}"]=(aug(law),float(raw),float(acc3),float(acc2))
    result={}
    for method,(law,used,s3,s2) in methods.items():
        rr=np.random.default_rng(stable_seed(ident,fold,method,"96out"))
        tv96=np.abs(rr.multinomial(96,norm(law),size=256)/96-target).sum(axis=1).mean()/2
        result[method]=dict(tv=tv(law,target),tv96=float(tv96),raw=used,delivery=float(1-law[-1]),
                            acc3=s3,acc2_given_attempt=s2)
    return dict(stage=stage,ctx=ident,fold=fold,metrics=result)

def stats(x):
    y=np.asarray(x,float)
    z=np.random.default_rng(4385).integers(0,len(y),(4999,len(y)))
    return [float(y.mean()),*np.quantile(y[z].mean(axis=1),[.025,.975]).tolist()]

def main():
    arg=argparse.ArgumentParser();arg.add_argument("counts",type=Path);arg.add_argument("out",type=Path)
    args=arg.parse_args(); assert self_test()
    data=args.counts.read_bytes(); rows=[]
    for ident,x in sorted(json.loads(gzip.decompress(data))["pools"].items()):
        keys=sorted((set(x["raw"][0])|set(x["raw"][1]))-{"__INVALID__"})+["__INVALID__"]
        a,b=[np.array([d.get(k,0) for k in keys],dtype="int64") for d in x["raw"]]
        for i,(c,ref) in enumerate(((a,b),(b,a))):rows.append(run(c,ref,ident,i,x["stage"]))
    names=list(rows[0]["metrics"])
    dev=[r for r in rows if r["stage"]=="dev"]
    selected=min((m for m in names if m.startswith("exact") and m!="exact_mixed_single_batch"),
                 key=lambda m:np.mean([r["metrics"][m]["tv"] for r in dev]))
    grouped={}
    for r in rows:
        if r["stage"]=="holdout":grouped.setdefault(r["ctx"],[]).append(r["metrics"])
    def group(m,k):return np.array([np.mean([q[m][k] for q in r]) for r in grouped.values()])
    out=dict(source_sha=hashlib.sha256(data).hexdigest(),budget=B,alpha=ALPHA,batches=K,
         n_dev=len(dev)//2,n_holdout=len(grouped),dev_selected=selected,
         methods={m:{k:stats(group(m,k)) for k in rows[0]["metrics"][m]} for m in names},
         contrasts={m:{k:stats(group(selected,k)-group(m,k)) for k in ["tv","tv96","raw"]}
                    for m in ["factorial","plug_mix23"]},rows=rows)
    args.out.write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k!="rows"},indent=2))
if __name__=="__main__":main()
