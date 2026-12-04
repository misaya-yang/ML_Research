"""Supplemental one-head family with exact balance at order alpha-1."""
import argparse
import json
from pathlib import Path
from statistics import mean, variance

import numpy as np
from common import Z, split_alpha, cell_seed
from exp2_eta_exponent import eta_formula, wald_identity
from exp2_tier_event import sample_costs


def go(a):
    rows = []
    fits = []
    for alpha in ("9/4", "11/4", "7/2", "15/4", "17/4", "9/2", "11/2"):
        z,k,_=split_alpha(alpha)
        s=float(z-1)
        pairs=[]
        for e in (3,4,5,6,8,10,12,14,16,18):
            N=10**e
            h=1/(1+N**((s-1)/s))
            m=[h,(1-h)/N]
            c=[1,N]
            R=Z(s,m,c)/Z(s+1,m,c)
            sim=sample_costs(h,N,k,a.reps,cell_seed(alpha,e,"sharp-v2"))
            ec=mean(sim['costs'])
            se=(variance(sim['costs'])/a.reps)**.5
            pairs.append((N,h,R,ec,se))
        for r in range(1,k+2):
            local=[]
            for N,h,R,ec,se in pairs:
                est=wald_identity(alpha,r,[h,(1-h)/N],[1,N],ec)/R
                se_ratio=(est-r)*se/ec
                rec={'alpha':alpha,'order':r,'N':N,'head':h,'R':R,'identity_over_R':est,'identity_mc_se':se_ratio,
                     'mc95':[est-1.96*se_ratio,est+1.96*se_ratio], 'candidate_mc_mean':ec,'candidate_mc_se':se,
                     'candidate_reps':a.reps}
                local.append(rec)
                rows.append(rec)
            ls=local[-3:]
            x=np.log([t['R'] for t in ls]); x-=x.mean()
            v=x/(x@x)
            slope=float(v @ np.log([t['identity_over_R'] for t in ls]))
            se=float(sum((w*t['identity_mc_se']/t['identity_over_R'])**2 for w,t in zip(v,ls))**.5)
            fits.append({'alpha':alpha,'order':r,'eta_predicted':eta_formula(alpha,r),'eta_local_largest3':slope,
                         'mc95':[slope-1.96*se,slope+1.96*se], 'range_R':[ls[0]['R'],ls[-1]['R']]})
        print(alpha, 'done',flush=True)
    target=a.out
    target.mkdir(parents=True,exist_ok=True)
    (target/'sharp_ray.json').write_text(json.dumps({'fits':fits,'rows':rows,'uncertainty':'95% delta-method Monte Carlo intervals; do not include finite-grid/asymptotic or numerical quadrature discrepancies'},indent=2)+'\n')
    print(len(rows), 'cells,',len(fits),'fits')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--reps',type=int,default=2000)
    p.add_argument('--out',type=Path,required=True)
    go(p.parse_args())
