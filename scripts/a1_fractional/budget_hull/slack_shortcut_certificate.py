#!/usr/bin/env python3
"""Offline closed-form check of the zero-extra-label observable shortcut certificate."""
import json,math,argparse
from pathlib import Path
import numpy as np
from scipy.special import logsumexp
from exact_cost_fingerprint import load
def analyze(lp,pred,a,k,r):
    beta=a-k; p=np.exp(lp); qk=np.exp(k*lp-logsumexp(k*lp))
    qa=np.exp(a*lp-logsumexp(a*lp))
    S=np.dot(qk,p**beta)
    B=np.exp(logsumexp((a-1)*lp)-logsumexp(k*lp))
    C=pred['1']*S-B
    c=(C/(pred[str(r)]*S-r*B))**(1/beta) if r>1 else 1.
    u=np.clip(c*p,0,1); A0=np.dot(qk,u**beta)
    out={}
    for d in (.0005,.001,.002,.005,.01,.02,.05,.1,.2):
        w=d+(1-d)*u; W=qk*w**beta; A=np.sum(W)
        # mark iff output accepted with zero-draw known shortcut.
        mark=d*np.dot(qk,w**(beta-1))/A
        m=(C+(1-d)*r*c*np.dot(qk,w**(beta-1)))/A
        out[str(d)]=[float(.5*abs(W/A-qa).sum()),float(1-A0/A),float(mark),float(d**beta/A),float(m),float(m/pred[str(r)])]
    return out
def main():
    a=argparse.ArgumentParser();a.add_argument('panel',type=Path);a.add_argument('crossover',type=Path);a.add_argument('out',type=Path);v=a.parse_args()
    data=dict(load(v.panel)); orig=json.loads(v.crossover.read_text())['rows']['2.75']
    table=[analyze(data[r['id']],r['pred'],2.75,2,2) for r in orig]
    keys=list(table[0]); agg={k:np.asarray([x[k] for x in table]) for k in keys}
    out={k:{'means':y.mean(0).tolist(),'cert_at_3pct':int((y[:,2]<=.03).sum()),'true_at_3pct':int((y[:,0]<=.03).sum()),'mean_save_20pct_and_cert_3pct':int(((y[:,2]<=.03)&(y[:,5]<=.8)).sum())} for k,y in agg.items()}
    cols=['true_TV','monotone_overlap_bound','observable_shortcut_bound','original_Gemini_bound','expected_cost','cost_over_delta0']
    v.out.write_text(json.dumps(dict(columns=cols,aggregate=out,per_context=table),indent=2));print(json.dumps(dict(columns=cols,aggregate=out),indent=2))
if __name__=='__main__':main()
