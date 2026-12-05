#!/usr/bin/env python3
"""Best-case IID integer neighbor mixture: exact product Hellinger on empirical laws."""
import argparse,gzip,hashlib,json
from pathlib import Path
import numpy as np

def power(p,s):
    w=p**s
    return w/w.sum()

def compare(p):
    q=power(p,2.75); lo=power(p,2); hi=power(p,3); d=hi-lo
    # Hellinger affinity is concave in w, so this root or an endpoint is its global maximum.
    def grad(w):return np.sum(np.sqrt(q/(lo+w*d))*d)/2
    if grad(0)<=0: w=0.
    elif grad(1)>=0:w=1.
    else:
        l,r=0.,1.
        for _ in range(48):
            m=(l+r)/2
            if grad(m)>0:l=m
            else:r=m
        w=(l+r)/2
    mix=w*hi+(1-w)*lo
    h=np.sum((np.sqrt(q)-np.sqrt(mix))**2)/2
    return w,float(h),float(np.abs(q-mix).sum()/2)

def run(path):
    raw=path.read_bytes(); d=json.loads(gzip.decompress(raw)); M=(1,32,128)
    result=[]
    for r in d['contexts']:
        halves=[]
        for field in ('counts_h1','counts_h2'):
            counts=np.asarray(r[field]);p=counts[counts>0]/counts.sum()
            w,h,tv=compare(p)
            lo=-np.expm1(np.array(M)*np.log1p(-h))
            # The upper is for the oracle fitted mixture, not the whole class.
            hi=np.sqrt(-np.expm1(2*np.array(M)*np.log1p(-h)))
            halves.append(dict(w=w,h=h,tv1=tv,analytic_lower=lo.tolist(),oracle_upper=hi.tolist()))
        result.append(dict(id=r['id'],halves=halves))
    vals=np.array([[z['analytic_lower'] for z in r['halves']] for r in result])
    upper=np.array([[z['oracle_upper'] for z in r['halves']] for r in result])
    med=np.median(vals.mean(axis=1),axis=0)
    # Require both halves independently to clear a threshold, even with per-half oracle weights.
    out=dict(scope='empirical laws only; analytic minimum H² over q2/q3 IID mixture for each half',M=M,
        source=hashlib.sha256(raw).hexdigest(),prefixes=len(result),
        median_lower=med.tolist(),median_oracle_upper=np.median(upper.mean(axis=1),axis=0).tolist(),
        stable={str(t):((vals>t).all(axis=1)).sum(axis=0).tolist() for t in (.01,.03,.05,.10)},
        rows=result)
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    assert compare(np.full(4,.25))[1]==0
    out=run(a.archive);a.out.write_text(json.dumps(out,indent=2)+'\n')
    print({k:v for k,v in out.items() if k!='rows'})
