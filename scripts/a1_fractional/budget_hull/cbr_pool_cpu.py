#!/usr/bin/env python3
"""Isolate Gemini's leave-k-out integer proposal from capped fractional gates."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
import importlib.util,json,math,random,sys
from pathlib import Path
import numpy as np
from scipy.special import logsumexp
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'Claude_worksapce/A_STAR_Long/calm_quality'))
from fractional_power import cftp
from collision_power import stopped_coin
class Budget(Exception):pass
class Stream:
    def __init__(self,row):self.row=row;self.n=0
    def draw_one(self):
        if self.n==len(self.row):raise Budget
        v=int(self.row[self.n]);self.n+=1;return v
    def draw_batch(self,n):return [self.draw_one() for _ in range(n)]
def comb(n,k):return math.comb(n,k) if n>=k else 0
def pooled(o,r,k):
    n=k
    while True:
        c=Counter(o.draw_batch(n))
        w={i:comb(j,k) for i,j in c.items() if j>=k}; total=sum(w.values())
        if total:
            y=r.randrange(total)
            for x,wx in w.items():
                y-=wx
                if y<0:break
            c[x]-=k
            resid=total-w[x]+comb(c[x],k)
            envelope=resid+max(comb(j+k,k)-comb(j,k) for j in c.values())
            if r.randrange(envelope)<total:return x
        n*=2
def trial(o,r,method,stats,phase):
    prop,J,mid=method
    while True:
        phase[0]='integer_proposal'
        prev=o.n
        x=(pooled(o,r,2) if prop=='pool' else cftp(o,2))
        stats['proposal_paid']+=o.n-prev
        phase[0]='fractional_gate'
        t=1
        while True:
            if stopped_coin(o,r,x,r=2):
                stats['accepted_native']+=1
                return x
            if r.randrange(4*t)<3:
                stats['natural_reject']+=1
                break
            if J and t>=J:
                stats['unresolved']+=1
                if mid and r.randrange(2)==0:
                    stats['accepted_mid']+=1
                    return x
                break
            t+=1
ARMS={'cftp_exact':('cftp',0,False),'pool_exact':('pool',0,False),'cftp_cap16':('cftp',16,False),'pool_cap16':('pool',16,False),'pool_cap16_mid':('pool',16,True)}
def u_l2(n,c,q):
    return sum(z*(z-1) for z in c.values())/(n*(n-1)) - 2*sum(z*q[k] for k,z in c.items() if k is not None)/n+float(np.dot(q,q))
def baseline(path):
    spec=importlib.util.spec_from_file_location('qwen_prior',path); mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def eval_one(p,rows,idx,key,mod):
    q=np.exp(2.75*np.log(p,where=p>0,out=np.full_like(p,-np.inf))-logsumexp(2.75*np.log(p,where=p>0,out=np.full_like(p,-np.inf))))
    record={}
    for j,name in enumerate((*ARMS,'jk32')):
        st=Counter(); c=Counter(); raw=[];flags=[]; head=0
        for m,ls in enumerate(rows):
            rng=random.Random(414013+100003*idx+53713*j+104729*m)
            o=Stream(ls); s=Counter(); ph=[None]; flag=False
            if name=='jk32':
                for pnt in sorted({x for x in (32,64,128,256,384,len(ls)) if x<=len(ls)}):
                    while o.n<pnt:o.draw_one()
                    d=Counter(map(int,ls[:o.n]))
                    if max(d.values())>=6:break
                label=mod.choose(rng,mod.jackknife_weights(d,2.75))
                delivered=True
            else:
                try: label=trial(o,rng,ARMS[name],s,ph); delivered=True
                except Budget:
                    st['timeout_'+str(ph[0])]+=1;delivered=False
                    label=mod.choose(rng,mod.jackknife_weights(Counter(map(int,ls)),2.75))
                flag=(not delivered or bool(s['unresolved']))
            st.update(s); st['timely']+=delivered;c[label]+=1
            raw.append((o.n+31)//32*32);flags.append(flag);head+=(label is not None and label<3)
        n=len(rows)
        rate=st['unresolved']/max(1,st['accepted_native']+st['unresolved'])
        record[name]=dict(physical_mean=float(np.mean(raw)),physical_p95=int(np.quantile(raw,.95,method='higher')),deliver=st['timely']/n,timeout_proposal=st['timeout_integer_proposal']/n,timeout_gate=st['timeout_fractional_gate']/n,bad_flag_upper_point=None if name=="jk32" else float(np.mean(flags)),full_l2_u=float(u_l2(n,c,q)),head_mass_emp=head/n,head_mass_target=float(q[:3].sum()),attempt_stats=dict(st),capped_unresolved_point_NOT_iid=rate)
    return dict(id=key,arms=record)
def summary(rows):
    return {a:{k:(None if rows[0]['arms'][a][k] is None else float(np.mean([x['arms'][a][k] for x in rows]))) for k in ('physical_mean','physical_p95','deliver','timeout_proposal','timeout_gate','bad_flag_upper_point','full_l2_u','head_mass_emp','head_mass_target')} for a in rows[0]['arms']}
def synthetic(m,theta):
    N=math.ceil(m**theta)
    return np.asarray([1/m,2/m,4/m]+[(1-7/m)/N]*N)
def main():
    ap=ArgumentParser();ap.add_argument('npz',type=Path);ap.add_argument('prior',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--reps',type=int,default=128);a=ap.parse_args()
    mod=baseline(a.prior); rg=np.random.default_rng(611042); data=[]
    for path in sorted(a.npz.glob('*.npz')):
        with np.load(path,allow_pickle=False) as d:
            if str(d['split'])!='dev':continue
            z=d['logp'].astype(float)
        p=np.exp(z-logsumexp(z));p/=p.sum()
        data.append((path.stem,p))
    if not data:raise ValueError('no dev data')
    out={}
    for cap in (192,640):
        rs=[]
        for i,(ident,p) in enumerate(data):
            S=rg.choice(len(p),(a.reps,cap),p=p)
            rs.append(eval_one(p,S,i+10000*cap,ident,mod))
        out[str(cap)]=dict(contexts=len(rs),summary=summary(rs),rows=rs)
    syn=[]
    for i,(m,t) in enumerate((m,t) for m in (64,128,256,400) for t in (1.65,2.)):
        p=synthetic(m,t); S=rg.choice(len(p),(a.reps,32*math.ceil(4*m/32)),p=p)
        syn.append(eval_one(p,S,5000000+i,f'{m}/{t}',mod))
    out['synthetic']=syn
    a.out.write_text(json.dumps(out,indent=2))
    print(json.dumps({k:{'contexts':v['contexts'],'summary':v['summary']} for k,v in out.items() if k!='synthetic'},indent=2))
if __name__=='__main__':main()
