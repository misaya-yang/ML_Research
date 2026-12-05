#!/usr/bin/env python3
"""Analytic, oracle-only capped Mendo vs slack gate feasibility on fixed spectra."""
import argparse,json,math
from pathlib import Path
import numpy as np
from scipy.special import logsumexp
from exact_cost_fingerprint import load
CAPS=(1,2,4,8,16,32,64,128)
SLACK=(0.,.002,.005,.01,.02,.05,.1)
GAMMAS=(0.,.125,.25,.5,1.)
def main():
    a=argparse.ArgumentParser();a.add_argument('panel',type=Path);a.add_argument('cross',type=Path);a.add_argument('out',type=Path);v=a.parse_args()
    rows=json.loads(v.cross.read_text())['rows']['2.75'];lp=dict(load(v.panel))
    rows2=[]
    for r in rows:
        x=lp[r['id']]; k=2; b=.75
        p=np.exp(x); z=logsumexp(k*x); qk=np.exp(k*x-z); goal=np.exp((k+b)*x-logsumexp((k+b)*x))
        X=math.exp(logsumexp((k+b)*x)-z); B=math.exp(logsumexp((k+b-1)*x)-z); C=r['pred']['1']*X-B
        c=(C/(r['pred']['2']*X-2*B))**(1/b); u=np.clip(c*p,0,1); w=[]
        for d in SLACK:
            y=d+(1-d)*u; t=np.ones_like(p); s=np.zeros_like(p)
            for L in range(1,1+max(CAPS)):
                s+=t
                t=t*(1-y)*(1-b/L)
                if L not in CAPS:continue
                for gamma in GAMMAS:
                    # Heads by L, plus an optional accepted unresolved (Sibuya>N) tail.
                    g=y*s+gamma*t; mass=g*qk; acc=mass.sum()
                    W=mass/acc
                    mean=(C+(1-d)*2*c*np.dot(s,qk))/acc
                    tv=float(.5*np.abs(W-goal).sum())
                    # A triangle certificate: native regularization + truncation unresolved overlap.
                    Au=float(np.dot(qk,y**b)); early=float(np.dot(qk,y*s)); H=float(np.dot(qk,t))
                    bias_bound=1-float(np.dot(qk,u**b))/Au + H/(early+H)
                    w.append(dict(d=d,L=L,gamma=gamma,tv=tv,mean_ratio=float(mean/r['pred']['2']),simple_bound=bias_bound))
        rows2.append({'id':r['id'],'points':w})
    out={}
    for e in (.01,.03,.05):
      for mode in ['cap_only','slack_plus_cap']:
       ok=[]
       for q in rows2:
        chosen=[x for x in q['points'] if x['tv']<=e and (mode!='cap_only' or x['d']==0)]
        ok.append(min((x['mean_ratio'] for x in chosen),default=1.))
       out[str(e)+'/'+mode]=dict(cost_ratio_optimistic=float(np.mean(np.minimum(ok,1))),count_at_least_20pct_savings=sum(x<=.8 for x in ok),count_40pct=sum(x<=.6 for x in ok))
    v.out.write_text(json.dumps(dict(summary=out,rows=rows2)));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
