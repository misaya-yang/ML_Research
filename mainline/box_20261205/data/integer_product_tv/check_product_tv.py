from itertools import product
import numpy as np
from scipy.optimize import minimize_scalar
from floor import power
R=np.random.default_rng(422)
tested=0;max_advantage=0.
for _ in range(512):
    k=int(R.integers(1,5)); a=k+R.uniform(.1,.9)
    p=np.exp(R.uniform(-6,0,int(R.integers(3,7))));p/=p.sum()
    m=int(R.integers(2,5)); u=np.array(list(product(range(len(p)),repeat=m)))
    qtrue=np.prod(power(p,a)[u],axis=1); allpowers=np.array([power(p,i) for i in range(10)])
    lo,hi=allpowers[k:k+2]
    def tv(q):return np.abs(qtrue-np.prod(q[u],axis=-1)).sum(axis=-1)/2
    def f(w):return tv((1-w)*lo+w*hi)
    adj=min(f(w) for w in np.linspace(0,1,257))
    r=minimize_scalar(f,bounds=(0.,1.),method='bounded',options={'xatol':1.e-13})
    adj=min(adj,r.fun)
    w=np.r_[R.dirichlet(.2*np.ones(10),size=128), R.dirichlet(2*np.ones(10),size=64), np.eye(10)]
    mix=np.einsum("wk,kj->wj",w,allpowers)
    assert np.all(np.isfinite(mix)) and np.allclose(mix.sum(axis=1),1)
    other=float(np.min(np.abs(qtrue[None,:]-np.prod(mix[:,u],axis=-1)).sum(axis=1)/2))
    max_advantage=max(max_advantage,adj-other)
    assert adj<=other+1e-8,(p,a,m,adj,other)
    tested+=1
print(f'{tested} finite laws × explicit joint TV, M=2–4; max broad-mixture advantage {max_advantage:.4g}')
