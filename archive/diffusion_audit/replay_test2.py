"""Recompute the complete TEST2 closure table from feature-level evidence (NumPy only)."""
from pathlib import Path
import json
import numpy as np
D=Path(__file__).resolve().parent
RDIR=D.parent.parent/'results/diffusion_audit'
with np.load(RDIR/'test2_feature_receipt.npz') as f:
 Z=list(zip(f['preview'],f['native']))
 REF=f['reference']; gl=f['gh_labels']; gw=f['gh_logweights']
spec=json.loads((D/'rewards_TEST2_hard.json').read_text())
ar=['GH96','IID96','cold_uniform','cold_strat','shared_uniform','shared_strat']
R=401
def lab(R,x):
 v=np.stack([(x[:,R['fa']]-R['thrA'])/R['wA'],(x[:,R['fb']]-R['thrB'])/R['wB']],1); A,B=(v>0).T
 l=np.stack([A&~B,B&~A,A&B,~(A|B)],1).argmax(1);m=v.max(1).astype(float);g=np.exp(-np.logaddexp(0.,-m))
 return l,g
def tally(l,g,ix,w):
 A=np.arange(4)[None,None,:]==l[ix,None]
 H=A.sum(1)
 Z=((g[ix]*w)[:,:,None]*A).sum(1)
 return H,Z/Z.sum(1,keepdims=True)
def select(g,q,n,ordered):
 if q is None:
  ix=np.stack([g.choice(608,n,False) for _ in range(R)])
  return ix,np.ones(n)
 chunks=np.split(ordered,np.cumsum([12,49,121]))
 ix=np.concatenate([np.stack([g.choice(h,k,False) for _ in range(R)]) for h,k in zip(chunks,q)],1)
 w=np.repeat(np.array([len(h) for h in chunks])*n/(608*np.array(q)),q)
 assert np.isclose(w.sum(),n) and w.max()<2
 return ix,w
stats={a:[] for a in ar}; counts={a:[] for a in ar}; countB={a:[] for a in ar}
for k,s in enumerate(spec):
 r=s
 li,gi=lab(r,REF.reshape(-1,8)); pi=np.bincount(li,weights=gi,minlength=4)/gi.sum()
 for j,(prev,Y0) in enumerate(Z):
  l,g=lab(r,Y0)
  # Ranking logit of max keeps full scalar ordering even when sigmoid roundoff creates ties.
  vs=np.maximum((prev[:,r['fa']]-r['thrA'])/r['wA'],(prev[:,r['fb']]-r['thrB'])/r['wB']).astype(float)
  order=np.lexsort((np.arange(608),-vs))
  gh_l=gl[k,j]; gh_w=np.exp(gw[k,j])
  h,ph=tally(gh_l,gh_w,np.tile(np.arange(96),(R,1)),np.ones(96));stats['GH96'].append(ph-pi); counts['GH96'].append(h); countB['GH96'].append(h)
  h,ph=tally(l,g,np.tile(np.arange(96),(R,1)),np.ones(96)); stats['IID96'].append(ph-pi); counts['IID96'].append(h); countB['IID96'].append(h)
  box=np.bincount(gh_l[:16],minlength=4)
  for a,n,q in [('cold_uniform',48,None),('cold_strat',48,(8,8,12,20)),('shared_uniform',79,None),('shared_strat',79,(12,14,20,33))]:
   ix,w=select(np.random.default_rng(5771215+104729*k+1237*j),q,n,order)
   h,ph=tally(l,g,ix,w)
   stats[a].append(ph-pi); counts[a].append(h+box); countB[a].append(h)
out={}
for a in ar:
 x=np.array(stats[a]); hits=np.array(counts[a]); nat=np.array(countB[a])
 def get(sel):
  d=x[:,sel];hc=hits[:,sel];nc=nat[:,sel]
  return dict(TV=float(.5*abs(d).sum(-1).mean()),RMSE=np.sqrt((d*d).mean((0,1))).tolist(),average_union_hits_per_unit=hc.mean((0,1)).tolist(),average_count_arm_hits_per_unit=nc.mean((0,1)).tolist(),units_miss_B=float((hc[:,:,1]==0).sum(0).mean()),units_count_arm_miss_B=float((nc[:,:,1]==0).sum(0).mean()))
 out[a]=dict(fixed_draw=get(slice(0,1)),rerandomized=get(slice(1,None)))
 for w in ('fixed_draw','rerandomized'): print(a,w,out[a][w],flush=True)
frozen=json.loads((RDIR/'test2_decoupled.json').read_text())['results']
for name,v in frozen.items():
 for mode,m in v.items():
  for key,value in m.items():
   np.testing.assert_allclose(out[name][mode][key],value,atol=2e-8,rtol=0,err_msg=f'{name}.{mode}.{key}')
print('PASS: all archived TEST2 metrics reproduced without model inference.')
