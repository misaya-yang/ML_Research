#!/usr/bin/env python3
"""Pay for every Bernoulli-factory calibration coin in the self-certified slack method."""
import json,sys,math,numpy as np
from pathlib import Path
from scipy.special import logsumexp
from exact_cost_fingerprint import load
panel=dict(load(Path(sys.argv[1])))
rows=json.loads(Path(sys.argv[2]).read_text())['rows']['2.75']
out={}
for eps in [.01,.03,.05]:
 eta=2**math.floor(math.log2(eps**(4/3))); records=[]
 for r in rows:
  lp=panel[r['id']]; p=np.exp(lp); q=np.exp(2*lp-logsumexp(2*lp)); target=np.exp(2.75*lp-logsumexp(2.75*lp)); S=np.dot(q,p**.75); B=np.exp(logsumexp(1.75*lp)-logsumexp(2*lp)); pred=r['pred']; C=pred['1']*S-B; c=(C/(pred['2']*S-2*B))**(4/3); mu=2*c
  u=np.clip(c*p,0,1); h=float(np.dot(q,u)); delta=eta*h*h; w=delta+(1-delta)*u
  W=q*w**.75; A=float(W.sum()); loaded=((1-delta)*mu+eta*(1+h)*(C+mu))
  mean=(C+loaded*float(np.dot(q,w**-.25)))/A
  records.append(dict(id=r['id'],h=h,delta=delta,mean_ratio=float(mean/pred['2']),TV=float(.5*np.abs(W/A-target).sum()),mean=float(mean)))
 out[str(eps)]=dict(eta=eta,average_cost_ratio=float(np.mean([r['mean_ratio'] for r in records])),improvements=sum(r['mean_ratio']<1 for r in records),average_TV=float(np.mean([r['TV'] for r in records])),rows=records)
Path(sys.argv[3]).write_text(json.dumps(out,indent=2))
print({k:{kk:vv for kk,vv in v.items() if kk!='rows'} for k,v in out.items()})
