#!/usr/bin/env python3
"""Lower bound projected (therefore full) joint TV even for an oracle mixture of arms.

Each candidate law is the *unconditional* law of an M-output group on fixed p.
The oracle may select source-specific mixing weights but draws the arm before seeing its bank.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from scipy.optimize import linprog

def solve(rows, point=False):
    arms=[r['arm'] for r in rows]; events=sorted((int(k) for k in rows[0]['events_count_at_least']))
    # F_i are survival probs at sorted cuts. Differences: -d1, d1-d2,...,d_last.
    # Relax in the FAVORABLE direction, allowing latent probabilities to range
    # anywhere inside all valid simultaneous intervals. Minimize TV of histogram
    # on the nested cells (all categories including the residual).
    A=len(arms); E=len(events); D=np.zeros((E+1,E))
    D[0,0]=-1; D[-1,-1]=1
    for j in range(1,E):D[j,j-1]=1;D[j,j]=-1
    L=np.zeros((A,E));U=L.copy()
    for i,r in enumerate(rows):
        assert sorted(map(int,r['events_count_at_least']))==events
        for j,k in enumerate(events):
            v=r['events_count_at_least'][str(k)]
            L[i,j],U[i,j]=(v['signed_gap'],v['signed_gap']) if point else v['simul_ci']
    # Variables are w, the total mixed signed event differences d, and absolute bin deviations z.
    # L^T w<=d<=U^T w; -z<=Dd<=z.
    o=np.zeros((E,E+1)); o2=np.zeros((E+1,A))
    aub=np.vstack([np.hstack([L.T,-np.eye(E),o]),np.hstack([-U.T,np.eye(E),o]),
                   np.hstack([o2,D,-np.eye(E+1)]),np.hstack([o2,-D,-np.eye(E+1)])])
    objective=np.r_[np.zeros(A+E),np.ones(E+1)/2]
    eq=np.r_[np.ones(A),np.zeros(2*E+1)][None,:]
    res=linprog(objective,A_ub=aub,b_ub=np.zeros(aub.shape[0]),A_eq=eq,b_eq=[1.],
                bounds=[(0.,1.)]*A+[(None,None)]*E+[(0.,None)]*(E+1),method='highs')
    if not res.success:raise ValueError(res.message)
    return dict(projected_tv=float(res.fun),weights={a:float(v) for a,v in zip(arms,res.x[:A]) if v>1e-9},cuts=events)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
    data=json.loads(a.input.read_text())
    if data.get('interval_method')!='simultaneous bounded-variable Hoeffding + empirical Bernstein intersection': raise ValueError('requires simultaneous intervals')
    res=[]
    for s in data['sources']:
        for n in data['budgets']:
            rows=[x for x in data['rows'] if x['source']==s and x['budget']==n]
            if sorted([x['arm'] for x in rows])!=sorted(data['arms']):raise ValueError('incomplete roster')
            obs=solve(rows,True);lower=solve(rows,False)
            res.append({'source':s,'budget':n,'point_projected_tv':obs['projected_tv'],
                        'oracle_mix_joint_tv_lower95':lower['projected_tv'],'point_weights':obs['weights'],'cuts':obs['cuts']})
    out={'input_sha256':hashlib.sha256(a.input.read_bytes()).hexdigest(),'simultaneous_level':data['simultaneous_level'],'rows':res,
         'scope':'fixed per-source whole-group mixtures of tested arms, NOT adaptive policies seeing the drawn bank or per-output adaptive mixtures'}
    if a.out:a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    for r in res:print(f"{r['source']}/{r['budget']}: {r['point_projected_tv']:.5f}, simultaneous lower {r['oracle_mix_joint_tv_lower95']:.5f}")
if __name__=='__main__':main()
