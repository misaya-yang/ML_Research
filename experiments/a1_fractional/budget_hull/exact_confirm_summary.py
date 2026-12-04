"""Compact, same-panel paired readout; equal-sized entropy strata use evaluator data only."""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.special import logsumexp
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('npz',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    j=json.loads(a.source.read_text()); ids=sorted(x.stem for x in a.npz.glob('*.npz'))
    H={}
    for i in ids:
      with np.load(a.npz/(i+'.npz'),allow_pickle=False) as d:
        z=d['logp'].astype(float)
      z=z-logsumexp(z); keep=np.isfinite(z); H[i]=float(-np.dot(np.exp(z[keep]), z[keep]))
    grp=np.array_split(sorted(ids,key=H.get),3); result={}
    for alpha,rows in j['details'].items():
      rs={r['id']:r for r in rows}
      allm={}
      for group,ii in zip(('all','low','medium','high'),(ids,*grp)):
        bb=[rs[i] for i in ii]
        p=np.asarray([[r['arms'][x]['rmst'] for x in ('wald','cftp_mendo','balanced_mendo','direct')] for r in bb])
        B=np.random.default_rng(1028218).integers(0,len(ii),(12000,len(ii)))
        cost_delta=p[:,0]-p[:,1]; da=np.array([r['arms']['wald']['completed_by'][0]-r['arms']['cftp_mendo']['completed_by'][0] for r in bb])
        allm[group]=dict(n=len(ii),rmst=p.mean(0).tolist(),rmst_delta=float(cost_delta.mean()),
            rmst_delta_CI=np.quantile(cost_delta[B].mean(1),[.025,.975]).tolist(),delivery_delta_128=float(da.mean()),delivery_delta_128_CI=np.quantile(da[B].mean(1),[.025,.975]).tolist(),entropy_range=[min(H[i] for i in ii),max(H[i] for i in ii)])
      result[alpha]=allm
    a.out.write_text(json.dumps(dict(arms=('wald','cftp_mendo','balanced_mendo','direct'),alphas=result),indent=2))
    for k,v in result.items():
      print(k,[(g,z['n'],[round(n,2) for n in z['rmst'][:2]],z['rmst_delta_CI']) for g,z in v.items()])
if __name__=='__main__':main()
