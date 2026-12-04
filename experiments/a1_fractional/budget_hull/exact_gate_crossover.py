#!/usr/bin/env python3
"""Predict Wald/Mendo crossover without fitting to final sampler rollouts."""
import argparse, json, math
from pathlib import Path
import numpy as np
from scipy.special import logsumexp
from exact_cost_fingerprint import load
from fractional_power import cftp, collision
from head_budget_replay import Oracle,Cutoff
def predict(p,lp,k,b,C,mus):
    zp=logsumexp((k+b)*lp); zk=logsumexp(k*lp)
    B=math.exp(logsumexp((k+b-1)*lp)-zk); S=math.exp(zp-zk)
    return {r:(C*(r/u)**b+r*B)/S for r,u in mus.items()}
def main():
    a=argparse.ArgumentParser();a.add_argument('panel',type=Path);a.add_argument('replay',type=Path);a.add_argument('out',type=Path);v=a.parse_args()
    panel=load(v.panel); obs=json.loads(v.replay.read_text())['details']; report={x:[] for x in obs}
    for i,(ident,lp) in enumerate(panel):
        p=np.exp(lp);p/=p.sum(); rg=np.random.default_rng(810726+i)
        D=rg.choice(len(p),(256,4096),p=p)
        means={}; trims={}
        for label,k in [('cftp2',2),('cftp3',3),('first2',2),('first3',3),('first4',4)]:
            vals=[]; ff=cftp if label.startswith('cftp') else collision
            for d in D:
                o=Oracle(d)
                try:ff(o,k);vals.append(o.i)
                except Cutoff:vals.append(4096)
            means[label]=float(np.mean(vals)); trims[label]=sum(x==4096 for x in vals)
        for s,rr in obs.items():
            rr=rr[i]; assert rr['id']==ident
            a=float(s); k=int(a); pred=predict(p,lp,k,a-k,means['cftp'+str(k)],{1:1.,**{r:means['first'+str(r)] for r in (2,3,4)}})
            y=rr['arms']; report[s].append(dict(id=ident,pred=pred,fits_censored=trims,pred_w2_vs_r1=pred[1]/pred[2],observed_cftp_vs_w2=y['cftp_mendo']['rmst']/y['wald']['rmst']))
    from scipy.stats import spearmanr
    summary={}
    for s,rows in report.items():
        x=[r['pred_w2_vs_r1'] for r in rows];y=[r['observed_cftp_vs_w2'] for r in rows]
        summary[s]={'predict_mean_r1_over_r2':float(np.mean(x)),'sample_advantage_mean_ratio':float(np.mean(y)),'rank_rho':float(spearmanr(x,y).statistic),'pred_r2_wins':sum(w>1 for w in x),'same_sign':sum((a>1)==(b>1) for a,b in zip(x,y)),'oracle_gate_counts':{r:sum(min(x['pred'],key=x['pred'].get)==r for x in rows) for r in (1,2,3,4)},'max_censored_C':max(max(r['fits_censored'].values()) for r in rows)}
    v.out.write_text(json.dumps(dict(summary=summary,rows=report),indent=2));print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
