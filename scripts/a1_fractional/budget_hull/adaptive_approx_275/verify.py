from math import comb
from fractions import Fraction as F
from pathlib import Path
import json,sys,hashlib,os
import numpy as np
from scipy.stats import binom
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE.parent))
from binary_quantile_approx_control import S,bin_interval,ceil
from rational_275_approx_256 import powered_interval
from rational_275_three_checkpoint import H,ThreeCheckpointExact275
f=HERE/'policy.json'
p=json.loads(f.read_text()); Q=p['den']; rows=p['rows']
M=32;N=256;s=[1];tot=[[0]*(M+1) for _ in range(N+1)];costs=[0]*(N+1)
Ncomb=[comb(N,c) for c in range(N+1)];mcomb=[comb(M,b) for b in range(M+1)]
D0=Q**4
for j,n in enumerate(range(64,257,64),1):
    rh=rows[str(n)];r=rh+[(v[:M+1][::-1]+[v[-1]]) for v in rh[-2::-1]]
    surv=[0]*(n+1)
    for a,sa in enumerate(s):
        for d in range(65):
            surv[a+d]+=sa*comb(64,d)
    s=[]
    for c,(sc,row) in enumerate(zip(surv,r)):
        assert len(row)==M+2 and sum(row)==Q and all(type(z)is int and z>=0 for z in row)
        assert all(not row[b] or b<=c and M-b<=n-c for b in range(M+1))
        s.append(sc*row[-1]);assert n<256 or not s[-1]
        bs=[(b,v) for b,v in enumerate(row[:-1]) if v]
        for d in range(N-n+1):
            z=c+d; mult=sc*comb(N-n,d)*Q**(4-j)
            for b,v in bs:tot[z][b]+=v*mult
            costs[z]+=sum(v for b,v in bs)*mult*n
assert all(sum(v)==D0*Ncomb[c] for c,v in enumerate(tot))
assert all(v==tot[-1-i][::-1] for i,v in enumerate(tot))
SM=1<<96
Tl=[[SM*v//(D0*Ncomb[c]) for v in row] for c,row in enumerate(tot)]
Tu=[[ceil(SM*v,D0*Ncomb[c]) for v in row] for c,row in enumerate(tot)]
Cden=[F(v,D0*Ncomb[c]) for c,v in enumerate(costs)]
ex=ThreeCheckpointExact275(); Csrc=[comb(192,c) for c in range(193)]
Cbase=[]
for z in range(N+1):
    o88=F(comb(z,88)+comb(256-z,88),comb(256,88))
    e192=F(sum(ex.sums[0][c]*Csrc[c]*comb(64,z-c) for c in range(max(0,z-64),min(192,z)+1)),Ncomb[z]*H)
    Cbase.append(256-128*o88-64*e192)
G=[a-b for a,b in zip(Cbase,Cden)]
# Exact Bernstein subdivision for uniform lower bounds where desired
def subdivide(coef,t):
    a=list(coef); l=[a[0]];r=[a[-1]]
    while len(a)>1:
        a=[(1-t)*x+t*y for x,y in zip(a,a[1:])];l.append(a[0]);r.append(a[-1])
    return l,r[::-1]
def cast(coeff,a,b):
    l,_=subdivide(coeff,F(b)); _,z=subdivide(l,F(a)/F(b))
    return [float(min(z)),float(max(z))]
# For cost summary no p information was used at runtime.
def vals(x):
    mass=binom.pmf(np.arange(N+1),N,x)
    return [float(mass@np.array([float(c) for c in a])) for a in (Cbase,Cden,G)]
pgrid=np.linspace(.33,.67,101)
adv=vals(.5)
approxTv=[];qs=lambda p:p**2.75/(p**2.75+(1-p)**2.75)
TF=np.array(Tl,dtype=np.float64)/SM
pg=np.linspace(.33,.5,1701)
emp=binom.pmf(np.arange(257),256,pg[:,None])@TF
truth=binom.pmf(np.arange(33),32,qs(pg[:,None]))
vtv=np.sum(np.abs(emp-truth),axis=1)/2
print('prevalidation max',vtv.max(),pg[vtv.argmax()],'cost at fair',adv, 'min grid gain',min(vals(x)[-1] for x in pgrid),flush=True)
mesh=int(os.getenv('CHECK_MESH','10000'))
eX=0;wP=0;gap=10**100
for i in range(33*mesh//100,mesh//2+1):
    lq,uq=powered_interval(i,mesh); tl,tu=bin_interval(M,lq,uq,mcomb)
    pl,pu=bin_interval(N,S*i//mesh,ceil(S*i,mesh),Ncomb)
    pl=[v*SM//S for v in pl];pu=[ceil(v*SM,S) for v in pu]
    tl=[v*SM//S for v in tl];tu=[ceil(v*SM,S) for v in tu]
    fl=[sum(v*r[b] for v,r in zip(pl,Tl))//SM for b in range(M+1)]
    fu=[ceil(sum(v*r[b] for v,r in zip(pu,Tu)),SM) for b in range(M+1)]
    epsilon=sum(max(y-u,t-x) for x,y,t,u in zip(fl,fu,tu,tl))
    if epsilon>eX:eX,wP=epsilon,i
    lo=sum((p if g>=0 else q)*int(g*SM) for p,q,g in zip(pl,pu,G))//SM-260
    gap=min(gap,lo)
bound=F(eX,2*SM)+F(18,mesh)
# Difference between two conditional mean bills having ranges of length
# <= 192 (both always-return by 256). Standard score/variance derivative
# <= 192*16/sqrt(.33*.67)<6600, so nearest-neighbor penalty <= 3300/mesh
certgap=F(gap,SM)-F(3300,mesh)
summary={'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'error_uniform_upper':float(bound),'max_grid_tv_upper':eX/(2*SM),'worst_grid_p':wP/mesh,
'guaranteed_minimum_raw_saving_vs_hybrid_first_wide_band':float(certgap),
'cost_example':{str(x):vals(x) for x in [.33,.35,.4,.425,.45,.475,.5,.55,.6,.65,.67]},
'region':[.33,.67],'units':'warm physical oracle rows, not elapsed time','global_validity':'opaque marked provisional law simulation; certificate only on the region above, no exact final','tuning':'25/61 synthetic grid averaging, no scored contexts used','files':['solve.py','verify.py','policy.json'],'budget_stages':[64,128,192,256]}
(HERE/'verified.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
print(json.dumps(summary),flush=True)
