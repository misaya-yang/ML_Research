"""Adaptive-only p-blind comparator. All decisions use counts, no fitted test."""
from pathlib import Path
from math import comb
from fractions import Fraction as F
from functools import lru_cache
import json,sys,time,os
import numpy as np
from scipy.stats import binom
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
D=np.arange(1,5)*64
M=32; ALPHA=2.75
def powered(p):return p**ALPHA/(p**ALPHA+(1-p)**ALPHA)
def grp(n,c):return min(c,n-c)
pgrid=np.linspace(.33,.5,int(os.getenv('GRID','25')))
MGRID=len(pgrid)
def data(n,pg):return binom.pmf(np.arange(n+1),n,pg[:,None])
P={n:data(n,pgrid) for n in D};Target=data(M,powered(pgrid)); wts=data(1,np.array([.5]))
# Symmetric quantile-neighborhood policy class. Each pair of mirrored raw
# counts has identical row. At the middle, one parameter per symmetric orbit.
varw=[];varr=[]; eq=[];il=[];io=[];same={}
def elig(n,c):
    q=powered(c/n); mu=M*q
    k=6 if n==256 else 6
    ss=set(range(max(0,int(np.floor(mu-k))),min(M,int(np.ceil(mu+k)))+1))
    lo=max(0,M-(n-c));hi=min(M,c)
    ss.update([min(hi,max(lo,round(mu)))])
    return sorted(x for x in ss if lo<=x<=hi)
for n in D:
  for c in range(n//2+1):
    for b in elig(n,c):
      if n==2*c and b>M-b:continue
      orb=tuple(sorted(set([(c,b),(n-c,M-b)])))
      varw.append((n,orb))
    if n<256:varr.append((n,c))
WN=len(varw); RN=len(varr); dims=WN+RN+MGRID*(M+1)
wr={k:i+WN for i,k in enumerate(varr)}
rindex=lambda n,c:wr[n,grp(n,c)]
R=[];J=[];V=[]; Eq=[]
AR=[];AJ=[];AV=[]; B=[]
def add_eq(r,j,v):R.append(r);J.append(j);V.append(v)
def add_in(r,j,v):AR.append(r);AJ.append(j);AV.append(v)
for n in D:
    for c in range(n//2+1):
        i=len(Eq);Eq.append(float(n==64));same[n,c]=i
        if n<256:add_eq(i,rindex(n,c),1.)
        if n>64:
            for a in range(max(0,c-64),min(n-64,c)+1):
                H=comb(n-64,a)*comb(64,c-a)/comb(n,c)
                if H>0:add_eq(i,rindex(n-64,a),-H)
WPG={n:data(n,np.linspace(.33,.67,61)).mean(axis=0) for n in D}
cost=[0.]*dims
for j,(n,c) in enumerate(varr):
    cost[j+WN]=WPG[n][c]*(1 if 2*c==n else 2) # 64 units scaled out
for j,(n,orb) in enumerate(varw):
    for c,b in orb:
        if c<=n//2:add_eq(same[n,c],j,1.)
        for i,x in enumerate(P[n][:,c]):
            if x>1e-13:add_in(i*(M+1)+b,j,x)
B=list(Target.ravel())
tol=float(os.getenv('TOL','.0097'))
for i,p in enumerate(pgrid):
    ti=len(B); B.append(tol)
    for b in range(M+1):
        add_in(i*(M+1)+b,WN+RN+i*(M+1)+b,-1.)
        add_in(ti,WN+RN+i*(M+1)+b,1.)
Aeq=coo_matrix((V,(R,J)),shape=(len(Eq),dims)).tocsr()
A=coo_matrix((AV,(AR,AJ)),shape=(len(B),dims)).tocsr()
print('start',dims,len(B),len(Eq),A.nnz,Aeq.nnz,flush=True)
res=linprog(cost,A_ub=A,b_ub=B,A_eq=Aeq,b_eq=Eq,bounds=(0,1),method='highs-ipm',options={'time_limit':120,'dual_feasibility_tolerance':1e-9,'primal_feasibility_tolerance':1e-9})
print(res.message,'time',time.asctime(),flush=True)
if not res.success:sys.exit(2)
# Turn occupancy weights into conditional *rational* kernels, row-wise.
Q=1<<36
W={int(n):[{} for c in range(n+1)] for n in D}
for j,(n,orb) in enumerate(varw):
    for c,b in orb:
        W[int(n)][c][b]=float(max(0,res.x[j]))
pol={}
for n in D:
    n=int(n);rows=[]
    for c in range(n//2+1):
        r=W[n][c];v=list(range(M+1)) if n==256 else list(range(M+2))
        cf=dict(r);cf[M+1]=0 if n==256 else float(max(0,res.x[rindex(n,c)]))
        s=sum(cf.values())
        if s<=1e-12:
            # The optimized occupancy was zero; keep physical feasibility if
            # rounding makes this unreachable region become barely reachable.
            ind=min(c,max(int(M-(n-c)),round(M*powered(c/n))))
            cf={ind:1};s=1
        raw=np.array([cf.get(i,0)/s for i in v])*Q
        floor=np.floor(raw).astype(np.int64)
        if n==2*c:
            assert np.max(np.abs(raw[:M+1]-raw[:M+1][::-1]))<1
            floor[M//2]+=Q-sum(floor)
        else:floor[int(np.argmax(raw))]+=Q-sum(floor)
        rv=floor.tolist()+([] if n!=256 else [0])
        assert min(rv)>=0 and sum(rv)==Q
        rows.append(rv)
    pol[n]=rows
Path(__file__).with_name('policy.json').write_text(json.dumps({'den':Q,'rows':pol},separators=(',',':'))+'\n')
print('sample-average-LP',64*(1.+res.fun),flush=True)
