import os,json,sys,time
from pathlib import Path
from math import comb
from fractions import Fraction as F
import numpy as np
from scipy.stats import binom
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
SRC=Path(os.environ.get('POWER_SRC',str(Path(__file__).resolve().parents[1])))
sys.path.insert(0,str(SRC))
from rational_275_three_checkpoint import H,early_prefix,ThreeCheckpointExact275
J=(64,88,128,192,256);M=32
def powered(p):return p**2.75/(p**2.75+(1-p)**2.75)
def hazards(ex,n,c):
 if n==88:return {0:F(1)} if c==0 else ({32:F(1)} if c==88 else {})
 if n not in (192,256):return {}
 rem=1-early_prefix(c,n) if n==192 else ex.late_budget[c]
 return {b:F(w,H)/rem for b,w in ex.weights[int(n==256)][c]} if rem else {}
def solve():
 ex=ThreeCheckpointExact275()
 Q=1<<36
 BUD=float(os.getenv('TOL','.0097'));FMIN=float(os.getenv('FMIN','.9015')); tag=os.getenv('TAG','joint90')
 pg=np.linspace(.33,.5,int(os.getenv('GRID','25')))
 pgobj=np.linspace(.33,.67,61)
 P={n:binom.pmf(np.arange(n+1),n,pg[:,None]) for n in J}
 PM={n:binom.pmf(np.arange(n+1),n,pgobj[:,None]).mean(axis=0) for n in J}
 target=binom.pmf(np.arange(M+1),M,powered(pg[:,None]))
 w=[]; Akey=[]; Rkey=[]
 def elig(n,c):
    mu=M*powered(c/n); k=7
    lo=max(0,M-(n-c),int(np.floor(mu-k)));hi=min(M,c,int(np.ceil(mu+k)))
    return list(range(lo,hi+1))
 for n in J:
    for c in range(n//2+1):
        Akey.append((n,c))
        if n<256:Rkey.append((n,c))
        if n==88:continue
        for b in elig(n,c):
            if c==n//2 and b>M//2:continue
            w.append((n,tuple(sorted(set([(c,b),(n-c,M-b)])))))
 wa=len(w); ak={k:ix+wa for ix,k in enumerate(Akey)};ra=len(Akey)+wa; rk={k:ix+ra for ix,k in enumerate(Rkey)}
 tv=len(Rkey)+ra;dim=tv+len(pg)*(M+1)
 aq=lambda n,c:ak[n,min(c,n-c)]; rq=lambda n,c:rk[n,min(c,n-c)]
 le=[];eq=[]; eqrhs=[];lerhs=[]; obj=np.zeros(dim)
 for n in J:
    prev=J[J.index(n)-1] if n>64 else 0
    for c in range(n//2+1):
        i=len(eqrhs); eqrhs.append(float(n==64));eq.append((i,aq(n,c),1.))
        if prev:
            for a in range(max(0,c-(n-prev)),min(prev,c)+1):
                hg=comb(prev,a)*comb(n-prev,c-a)/comb(n,c)
                if hg>0:eq.append((i,rq(prev,a),-hg))
 fixed={}
 for n in J:
    for c in range(n//2+1):
        i=len(eqrhs);eqrhs.append(0.);haz=hazards(ex,n,c);surv=1-float(sum(haz.values()))
        eq.append((i,aq(n,c),-surv))
        if n<256:eq.append((i,rq(n,c),1.))
        fixed[n,c]=i
 for j,(n,orb) in enumerate(w):
    for c,b in orb:
        if c<=n//2:eq.append((fixed[n,c],j,1.))
        for i,pm in enumerate(P[n][:,c]):
            if pm>1e-13:le.append((i*(M+1)+b,j,pm))
 lerhs=list(target.ravel());fc=len(lerhs)+len(pg)
 for i in range(len(pg)):
    slot=len(lerhs);lerhs.append(BUD)
    for b in range(M+1):
        z=i*(M+1)+b;le.append((z,tv+z,-1.));le.append((slot,tv+z,1.))
 if FMIN>0:lerhs.extend([-FMIN]*len(pg))
 for n in J:
    for c in range(n+1):
        haz=hazards(ex,n,c)
        for b,hw in haz.items():
            for i,pm in enumerate(P[n][:,c]):
                v=float(hw)*pm
                if v>1e-13:le.append((i*(M+1)+b,aq(n,c),v))
        if FMIN>0 and haz:
            for i,pm in enumerate(P[n][:,c]):
                v=float(sum(haz.values()))*pm
                if v>1e-13:le.append((fc+i,aq(n,c),-v))
 for n,c in Rkey:
    if n in (64,128,192):obj[rq(n,c)]=PM[n][c]*(1 if 2*c==n else 2)
 def mat(x,n):
    r,c,v=zip(*x);return coo_matrix((v,(r,c)),shape=(n,dim)).tocsr()
 print('start nested',dim,len(lerhs),len(eqrhs),'min_already_final',FMIN,flush=True)
 res=linprog(obj,A_ub=mat(le,len(lerhs)),b_ub=lerhs,A_eq=mat(eq,len(eqrhs)),b_eq=eqrhs,bounds=(0,1),method='highs-ipm',options={'time_limit':180,'dual_feasibility_tolerance':1e-9,'primal_feasibility_tolerance':1e-9})
 print(res.message,flush=True)
 if not res.success:sys.exit(2)
 weighted={n:[{} for c in range(n+1)] for n in J}
 for j,(n,orb) in enumerate(w):
    for c,b in orb:weighted[n][c][b]=max(0.,res.x[j])
 out={}
 for n in J:
    if n==88:continue
    out[n]=[]
    for c in range(n//2+1):
        ww=dict(weighted[n][c])
        ww[M+1]=max(0.,res.x[rq(n,c)]) if n<256 else 0.
        s=sum(ww.values()); valid=min(c,max(int(M-(n-c)),round(M*powered(c/n))))
        if s<=1e-12:
            ww={M+1 if n<256 else valid:1};s=1
        raw=np.array([ww.get(b,0)*Q/s for b in range(M+2)])
        row=np.floor(raw).astype(np.int64)
        if 2*c==n:
            assert max(abs(raw[:M+1]-raw[M::-1]))<=1.
            row[M//2]+=Q-sum(row)
        else:row[np.argmax(raw)]+=Q-sum(row)
        assert sum(row)==Q and min(row)>=0
        out[n].append(row.tolist())
 Path(__file__).with_name(tag+'.json').write_text(json.dumps({'den':Q,'rows':out},separators=(',',':'))+'\n')
 print('design mean',64*(1+res.fun),flush=True)
if __name__=='__main__':solve()
