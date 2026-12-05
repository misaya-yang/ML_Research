#!/usr/bin/env python3
"""Certified simulation error, conditional on archived empirical distributions."""
import argparse,gzip,hashlib,json
from pathlib import Path
import numpy as np
from floor import power
def groups(c):
    # Singleton first 24 labels; increasing deterministic rank bands on tail.
    starts=list(range(24))+[24,32,48,72,112,176,256,448,768,1280,2048,4096,8192,16384]
    starts=np.array(sorted(set(s for s in starts if s<len(c))))
    return starts
def compare(c,M,grid,n,err,rng):
    pp=c.astype(float); p=pp/pp.sum()
    s=groups(c)
    q,x,y=(np.add.reduceat(power(p,i),s) for i in (2.75,2,3))
    ok=q>0; q,x,y=q[ok],x[ok],y[ok]
    d=y-x
    fisher=max(np.dot(d,d/x),np.dot(d,d/y))
    # q powers and projection are fixed. Under Q^M, E[(1-dP/dQ)+] is TV.
    Z=rng.multinomial(M,q,size=n).astype(float)
    ws=np.linspace(0,1,grid)
    r=x[None,:]+ws[:,None]*d[None,:]
    llr=np.log(r/q[None,:])
    # Use BLAS where available. Floating error at these tolerances is negligible.
    val=[]
    with np.errstate(divide='ignore',invalid='ignore',over='ignore'):
        for j in range(0,n,2048):
            prod=Z[j:j+2048] @ llr.T
            assert np.isfinite(prod).all()
            val.append((-np.expm1(np.minimum(prod,0))).sum(axis=0))
    mu=np.sum(val,axis=0)/n
    winner=int(np.argmin(mu))
    # Derivative TV norm ≤ .5 sqrt(M I(w)); I(w) is convex; endpoints bound it.
    # Each continuous weight lies within .5/(grid-1) of an evaluated weight.
    slack=.25*np.sqrt(M*fisher)/(grid-1)
    return dict(estimate=float(mu[winner]),w=float(ws[winner]),bin_count=len(q),
        analytic_interpolation_slack=float(slack),lower=max(0.,float(mu[winner]-err-slack)))
def run(path,n,grid):
    raw=path.read_bytes(); a=json.loads(gzip.decompress(raw)); r=np.random.default_rng(86521)
    M=(32,128); fail=.05
    # Single probability bound over both batch sizes, every half and every grid point.
    err=float(np.sqrt(np.log(2*len(a['contexts'])*len(M)*grid/fail)/(2*n)))
    result=[]
    for c in a['contexts']:
        result.append(dict(id=c['id'],halves=[[compare(np.asarray(c[h]),m,grid,n,err,r) for m in M]
               for h in ('counts_h1','counts_h2')]))
    z=np.array([[[x['lower'] for x in h] for h in v['halves']] for v in result]); e=np.array([[[x['estimate'] for x in h] for h in v['halves']] for v in result])
    return dict(scope='95% simultaneous one-sided MC lower bounds conditional on archive, not model-law confidence; coarsening + exact adjacent TV projection'
         ,sha=hashlib.sha256(raw).hexdigest(),n=n,grid=grid,M=M,hoeffding_slack=err,
         stable_gt_05=((z>.05).all(1)).sum(0).tolist(),stable_gt_10=((z>.10).all(1)).sum(0).tolist(),
         median_lower=np.median(z.mean(1),axis=0).tolist(),median_projected_estimate=np.median(e.mean(1),axis=0).tolist(),rows=result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--n',type=int,default=16384);p.add_argument('--grid',type=int,default=129)
    a=p.parse_args();o=run(a.archive,a.n,a.grid);a.out.write_text(json.dumps(o,indent=2)+'\n');print({k:v for k,v in o.items() if k!='rows'})
