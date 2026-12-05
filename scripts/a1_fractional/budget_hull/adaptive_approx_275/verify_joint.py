from joint_runtime import *
from math import comb
from binary_quantile_approx_control import bin_interval,S,ceil
from rational_275_approx_256 import powered_interval
import os,numpy as np
from scipy.stats import binom
tag=os.getenv('TAG','joint90');path=Path(__file__).resolve().with_name(tag+'.json');ex,Q,pol,sha=load(str(path))
SN=1<<160;N=256;S2=1<<96
def times(a,g,high):
    return (ceil(a*g.numerator,g.denominator) if high else a*g.numerator//g.denominator)
def lift(prev,old,n):
    # Condition each saved prefix amount on the later raw count.
    if not old:return [SN]*(n+1),[SN]*(n+1)
    result=[[],[]];C=[comb(old,a) for a in range(old+1)];D=[comb(n-old,d) for d in range(n-old+1)]
    for z in range(n+1):
        cn=comb(n,z)
        for j in range(2):
            s=sum(C[a]*D[z-a]*prev[j][a] for a in range(max(0,z-(n-old)),min(old,z)+1))
            result[j].append(ceil(s,cn) if j else s//cn)
    return result
x=([],[]);pr=0;stats={};C256=[comb(N,z) for z in range(257)]
# Quantities accumulated on raw count at each stage: first counts, exact-first probability, costs.
for n in J:
    med=lift(x,pr,n);x=[[],[]];out=[[],[]]
    for c in range(n+1):
        hb=hazards(ex,n,c);hm=sum(hb.values(),F(0));row=pol[n][c] if n!=88 else [0]*(M+1)+[Q]
        for hi in range(2):
            a=med[hi][c];free=times(a,1-hm,hi);exmass=times(a,hm,hi)
            r=[times(a,hb.get(b,F(0)),hi)+times(free,F(v,Q),hi) for b,v in enumerate(row[:M+1])]
            x[hi].append(times(free,F(row[-1],Q),hi))
            out[hi].append(r+[exmass,sum(r)*((n+63)//64)*64])
    stats[n]=out;pr=n
assert all(v<=32 for v in x[1])
hist=[[0]*(M+3) for _ in range(N+1)];histU=[[0]*(M+3) for _ in range(N+1)]
for n,out in stats.items():
    for ix in range(M+3):
        poss=lift(([r[ix] for r in out[0]],[r[ix] for r in out[1]]),n,N)
        for z in range(N+1):
            hist[z][ix]+=poss[0][z];histU[z][ix]+=poss[1][z]
for z in range(257):
    assert sum(hist[z][:M+1])<=SN<=sum(histU[z][:M+1])
    assert hist[z][:M+1]==hist[256-z][M::-1]
src=[comb(192,c) for c in range(193)];base=[]
for z in range(N+1):
    a=F(comb(z,88)+comb(256-z,88),comb(N,88))
    b=F(sum(ex.sums[0][c]*src[c]*comb(64,z-c) for c in range(max(0,z-64),min(192,z)+1)),Ncomb*H) if (Ncomb:=C256[z]) else F(0)
    base.append(256-128*a-64*b)
rawlo=np.array([r[:M+1] for r in hist],dtype=float)/SN
pg=np.linspace(.33,.5,1701);pp=binom.pmf(np.arange(257),256,pg[:,None]);gt=binom.pmf(np.arange(33),32,(pg**2.75/(pg**2.75+(1-pg)**2.75))[:,None])
tvnorm=np.max(.5*np.sum(abs(np.einsum('ij,jk->ik',pp,rawlo)-gt),axis=1))
print('dense true tv',tvnorm,flush=True)
if tvnorm>.012019:print('cannot certify chosen tolerance with 10k grid',flush=True)
# Rigorous uniform bounds over all binary p in [.33,.67]
Tl=[[r[b]*S2//SN for b in range(M+3)] for r in hist]
Tu=[[ceil(r[b]*S2,SN) for b in range(M+3)] for r in histU]
G=[S2*base[z].numerator//base[z].denominator-Tu[z][M+2] for z in range(257)]
mesh=int(os.getenv('CHECK_MESH','10000')); eX=0;wP=0;elow=S2;gap=257*S2
mc=[comb(M,b) for b in range(M+1)]
for i in range(33*mesh//100,mesh//2+1):
    lq,uq=powered_interval(i,mesh);tl,tu=bin_interval(M,lq,uq,mc)
    pl,pu=bin_interval(N,S*i//mesh,ceil(S*i,mesh),C256)
    pl=[v*S2//S for v in pl];pu=[ceil(v*S2,S) for v in pu]
    tl=[v*S2//S for v in tl];tu=[ceil(v*S2,S) for v in tu]
    fl=[sum(v*r[b] for v,r in zip(pl,Tl))//S2 for b in range(M+2)]
    fu=[ceil(sum(v*r[b] for v,r in zip(pu,Tu)),S2) for b in range(M+1)]
    ep=sum(max(y-u,t-x) for x,y,t,u in zip(fl,fu,tu,tl))
    if ep>eX:eX,wP=ep,i
    elow=min(elow,fl[M+1]);gap=min(gap,sum((v if g>=0 else w)*g for v,w,g in zip(pl,pu,G))//S2)
# Each provisionally flagged first is pursued to exact final; check all shared path marks and paid counts.
import random
vchecks=0;provs=0;early=0;changed=0
for k in range(512):
    p=(k%103)/102
    def src0(seed):
        u=random.Random(seed);it=iter(range(1000000));return lambda:(next(it),int(u.random()<p))
    s={};s0=45009+23*k;cr=11+7*k;pi=77+13*k
    target=ex.run_marked(src0(s0),lambda x:x[1],random.Random(cr),s)
    j=Request(src0(s0),lambda x:x[1],str(path),random.Random(cr),random.Random(pi))
    assert len(j.first)==len({i for i,b in j.first})==M
    rr=j.finalize()
    assert rr==target and s['logical']==j.used and j.fc<=64*((j.used+63)//64)
    provs+=not j.exhit;early+=j.fc<64*((j.used+63)//64);changed+=j.first!=rr;vchecks+=1
def vals(p):
    pm=binom.pmf(np.arange(N+1),N,p)
    return [sum(v*float(ac) for v,ac in zip(pm,a)) for a in (base,[x[-1]/SN for x in hist],[x[-2]/SN for x in hist])]
res={'sha256':sha,'uniform_whole_word_tv_upper':eX/(2*S2)+18/mesh,'uniform_first_already_exact_lower':elow/S2-9/mesh,'minimum_mean_first_paid_savings_versus_6j_over_band':gap/S2-3300/mesh,'input_domain':[.33,.67],'grid_worst_tv_p':wP/mesh,'cost_rows_by_p':{str(p):vals(p) for p in [.33,.35,.4,.425,.45,.475,.5,.55,.575,.6,.65,.67]},'cost_columns':['6j_first','new_first','already_final_probability_at_first'],'equal_final_path_checks':vchecks,'cpu_provisional_routes':provs,'cpu_first_paid_before_final':early,'cpu_first_marked_word_different_from_exact_final':changed,'native_wall_not_measured':True}
path.with_name(tag+'_verified.json').write_text(json.dumps(res,sort_keys=True,indent=2)+'\n'); print(json.dumps(res),flush=True)
