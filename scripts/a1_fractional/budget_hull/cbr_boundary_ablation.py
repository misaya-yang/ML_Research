#!/usr/bin/env python3
"""Pay same tape and stopping time: test whether damped count-2 mass helps adaptive JK."""
import argparse,json,math,collections,numpy as np
from pathlib import Path
from slack_wald_ceiling import panels
G=(0.,.5,1.,2.,float('inf'))
def arrays(labels,steps):
    for n in steps:
        x,c=np.unique(labels[:n],return_counts=True)
        v=x>=0; x=x[v];c=c[v]
        if len(c) and c.max()>=6:break
    if not len(c):return np.array([0]),np.array([1.]),n,0.,np.array([1])
    cf=c.astype(float); N=cf.sum()
    f=lambda z:z*np.maximum(z-1,0)*np.maximum(z-.5,0)**.75
    w=f(cf); D=w-f(cf-1); W=w.sum(); den=W-D
    y=cf.copy()
    if W>0 and np.all(den>0):
        k=np.maximum(N*w/W-(N-1)*(w*np.dot(cf/N,1/den)-(cf/N)*D/den),0.)
        if k.sum()>0:y=k
    # Use the occupied collision boundary only. This is not a TV certificate.
    ratio=float(w[cf>=3].sum()/W) if W else 1.
    return x,y,n,ratio,c
def getrows(panel,split,reps,seed,step,cap,gs):
    out=[]
    for j,(name,s,id,p,m) in enumerate(panel):
        if s!=split:continue
        q=p**2.75;q/=q.sum()
        p2=np.r_[m*p,1-m]
        N=len(p)
        S=np.random.default_rng(seed+j).choice(len(p2),(reps,cap),p=p2)
        S[S==N]=-1
        agg=np.zeros((len(gs),len(p)));sq=np.zeros(len(gs)); sp=np.zeros(len(gs)); sumdraw=0; counts=[]
        for seq in S:
            x,v,paid,R,c=arrays(seq,list(range(step,cap+1,step))); sumdraw+=paid;counts.append(R)
            weights=np.tile(v,(len(gs),1))
            if 0<R<1:
                for i,g in enumerate(gs):
                    if g:weights[i,c==2]*=R**g
            weights[weights.sum(axis=1)==0]=v
            weights/=weights.sum(axis=1,keepdims=True)
            agg[:,x]+=weights
            sq+=(weights**2).sum(axis=1)
        mu=agg/reps
        tv=.5*np.sum(np.abs(mu-q),axis=1)
        U=((agg**2).sum(axis=1)-sq)/(reps*(reps-1))-2*(mu@q)+np.dot(q,q)
        out.append(dict(id=id,raw=sumdraw/reps,tv=tv.tolist(),l2=U.tolist(),boundary_mean=1-float(np.mean(counts))))
    return out
def main():
    a=argparse.ArgumentParser();a.add_argument('out',type=Path);a.add_argument('--dev',type=int,default=768);a.add_argument('--holdout',type=int,default=4096);v=a.parse_args()
    ds=list(panels()); result={}
    for name,step,cap in [('calm',32,192),('qwen',32,192)]:
        pool=[r for r in ds if r[0]==name]
        train=getrows(pool,'dev',v.dev,616138,step,cap,G)
        means=[float(np.mean([x['l2'][k] for x in train])) for k in range(len(G))]
        i=min(range(len(G)),key=lambda x:means[x])
        b=getrows(pool,'holdout',v.holdout,519832,step,cap,[0.,G[i]])
        tv=np.asarray([z['tv'] for z in b]); l2=np.asarray([z['l2'] for z in b]); inds=np.random.default_rng(5).integers(0,len(b),(20000,len(b)))
        delta=l2[:,1]-l2[:,0]; d=delta[inds].mean(1)
        result[name]=dict(picked=str(G[i]),n=len(b),dev_l2=means,mean_physical_draws=float(np.mean([z['raw'] for z in b])),plugin_tv=tv.mean(0).tolist(),u_l2=l2.mean(0).tolist(),paired_l2_delta_ci=np.quantile(d,[.025,.975]).tolist(),rows=b)
    v.out.write_text(json.dumps(result,indent=2));print(json.dumps({n:{k:x for k,x in t.items() if k!='rows'} for n,t in result.items()},indent=2))
if __name__=='__main__':main()
