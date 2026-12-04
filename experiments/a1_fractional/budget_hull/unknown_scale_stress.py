#!/usr/bin/env python3
"""CPU stress of scale-pilot proof; not an empirical proof of uniform TV."""
import itertools,json,math,sys,hashlib
from pathlib import Path
import numpy as np

ALPHAS=(2.25,2.75,3.25,3.75,4.5)
M=(32,128,512,2048,8192)
R=160

def spectrum(m,r):
    N=math.ceil(m**(r/(r-1)))
    h=np.array([1.,2.,4.])/m
    return h,N,float((1-h.sum())/N)
def raw(rng,n,h,N):
    a=rng.random(n)
    v=np.searchsorted(h.cumsum(),a)
    tail=v==3
    v[tail]=rng.integers(3,N+3,size=tail.sum())
    return v
def firstk(draws,k):
    ii=np.argsort(draws,kind="stable"); a=draws[ii]
    if len(a)<k:return None
    ok=a[k-1:]==a[:1-k]
    return int(ii[k-1:][ok].min()+1) if ok.any() else None
def calc(alpha,m):
    r=int(alpha);h,n,v=spectrum(m,r);d=r+1-alpha
    z=lambda s:sum(h**s)+n*v**s
    q= h**alpha/z(alpha)
    mass=n*v**alpha/z(alpha)
    poly=np.array([2**(2*r+1),-(2**r+2**(r+1)),1])
    delta=-poly@q/np.ptp(poly.tolist()+[0])
    lows=tuple(np.array([.125,.25,.5,1])*m)
    rows=[]
    rng=np.random.default_rng(int(round(alpha*100000))+m)
    for j in range(R):
        x=raw(rng,2*m,h,n)
        H=firstk(x,r+1)
        while H is None:
            x=np.r_[x,raw(rng,len(x),h,n)]
            H=firstk(x,r+1)
        J=max(1,math.ceil(math.log2(32*m/H)))
        # Proxy for the pre-threshold budget bound, not the adaptive algorithm's run cost.
        planned=H+sum(H*2**k*(1+math.log1p(k)) for k in range(1,J+1))
        # Fixed paid candidate all p can run; measure head discovery and estimation
        # separately from the rigorous validation stage. Unseen tail included in TV.
        b=32*m
        y=raw(rng,b,h,n)
        labels,counts=np.unique(y,return_counts=True)
        ii=np.argsort(-counts,kind="stable")[:3]
        pred=counts[ii]**alpha;pred=pred/pred.sum()
        true_at=np.array([q[x] if x<3 else v**alpha/z(alpha) for x in labels[ii]])
        trial_tv=0.5*(np.abs(pred-true_at).sum()+1-true_at.sum())
        rows.append((H,J,planned,trial_tv,int(set(labels[ii])=={0,1,2})))
    rows=np.asarray(rows)
    pilot=rows[:,0]/m
    assert delta>0
    grid=[]
    for x in lows:
        c=int(x);ub=min(1.,math.comb(c,r+1)*z(r+1))
        obs=np.mean(rows[:,0]<=c)
        grid.append(dict(n=c,union=float(ub),observed=float(obs)))
    return dict(alpha=alpha,m=m,tail_labels=n,exact_R=float(z(alpha-1)/z(alpha)),
        exact_mean_analytic_lower=float(d*z(alpha-1)/z(alpha)),hull_TV_lower=float(delta),
        tail_target_mass=float(mass),pilot_H_over_m_mean=float(pilot.mean()),
        pilot_H_over_m_ci95=[float(pilot.mean()-1.96*pilot.std(ddof=1)/math.sqrt(R)),float(pilot.mean()+1.96*pilot.std(ddof=1)/math.sqrt(R))],
        pilot_H_over_m_p95=float(np.quantile(pilot,.95)),scale_budget_proxy_over_m=float(np.mean(rows[:,2]/m)),
        against_early_pilot=grid,paid_32m_unvalidated_head_error=float(np.mean(rows[:,3])),
        paid_32m_head_recall=float(np.mean(rows[:,4])))

def main():
    assert firstk(np.array([1,2,2,1,3,2]),3)==6
    assert firstk(np.array([1,2,3,1,4]),3) is None
    rows=[]
    for a,m in itertools.product(ALPHAS,M):
        rows.append(calc(a,m))
        print(a,m,round(rows[-1]["pilot_H_over_m_mean"],3),flush=True)
    out=dict(contract="Unknown-scale pilot stress only; no claimed test certificate or safe deployed sampler.",
             reps=R, rows=rows, code_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    Path(sys.argv[1]).write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":main()
