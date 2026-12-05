#!/usr/bin/env python3
"""Stage B, no GPU: oracle ceilings for delta-regularized Wald, Qwen exact-logit and CALM empirical-law diagnostics. 2026-12-04."""
import argparse, gzip, hashlib, json, time, zipfile, subprocess, tempfile, shutil
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq
ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'results/local_runs'
OUTPUT=RUN/'a1-slack-ceiling-20261204'
QWEN=RUN/'a1-a100-hidden-logit-20261204/outputs_r989aa7'
CALM=RUN/'a1-a100hm-20261203'
BETA=.75
def panels():
    for fp in sorted(QWEN.glob('*.npz')):
        with np.load(fp,allow_pickle=False) as d:
            s=str(d['split'])
            if s not in ('dev','holdout'):continue
            lp=d['logp']; p=np.exp(lp-lp.max()); p=p[p>0]; p/=p.sum()
            yield 'qwen',s,str(d['context_id']),p,1.
    for fp in [CALM/'word_frontier_dev.zip',*sorted((CALM/'word_frontier_holdout').glob('*part*.zip'))]:
        with zipfile.ZipFile(fp) as z:
            for nm in sorted(x for x in z.namelist() if x.endswith('.json.gz')):
                blob=z.read(nm); expected=z.read(nm[:-3]+'.sha256').decode().strip()
                if hashlib.sha256(blob).hexdigest()!=expected and hashlib.sha256(gzip.decompress(blob)).hexdigest()!=expected:raise ValueError(f'bad checksum: {nm}')
                d=json.loads(gzip.decompress(blob)); h=Counter()
                for hh in d['reference_word_counts']: h.update(hh)
                total=sum(h.values()); h.pop('__INVALID__',None); mass=sum(h.values()); p=np.asarray(list(h.values()),float)/mass
                yield 'calm',nm.split('/')[0],d['id'],p,mass/total
def exact_mu(p):
    # E T2 = integral exp(-t) product(1+p_i*t) dt via rate-one Poisson embedding.
    # Discard only the integral beyond t=80/pmax: <= (82/pmax)*exp(-80).
    # Aggregate the p_i < 1e-7*pmax tail to cubic in log survival. Fourth-order
    # truncation of |log S| bounded uniformly by 80^4 * sum((p/pmax)^4) / 4.
    top=np.max(p); low=p<1e-7*top; a=p[~low]/top; b=p[low]/top
    b2=np.sum(b*b); b3=np.sum(b**3)
    def surv(t):
        v=a*t
        return np.exp(np.sum(np.log1p(v)-v)-t*t*b2/2+t**3*b3/3)
    return quad(surv,0,80,epsabs=1e-11,epsrel=1e-11,limit=100)[0]/top
def fine_arrays(p):
    # Collapse equal entries (exact, important for input logits quantized to float16 or empirical counts)
    u,n=np.unique(p,return_counts=True); w2=n*u*u; w2/=sum(w2); m=exact_mu(p)
    u=np.minimum(1,m*u/2)
    q=w2*u**BETA; a0=sum(q); q/=a0
    h0=np.sum(w2*u**(BETA-1))
    def evaluate(d):
        v=d+(1-d)*u; w=w2*v**BETA; aa=sum(w)
        return {'tv':float(.5*np.sum(np.abs(w/aa-q))),'A':float(aa),'old_bound':float(min(1,d**BETA/aa)),'improved_bound':float(max(0,1-a0/aa)), 'h':float(np.dot(w2,v**(BETA-1))*(1-d)),
                # C_prop >= mu (needs >=1 collision block), so this is a rigorous gain CEILING over all fixed proposal implementations obeying it.
                'upper_mean_speedup':float((aa/a0)*(1+h0)/(1+np.dot(w2,v**(BETA-1))*(1-d))),
                'lower_mean_speedup':float(aa/a0)}
    return m,evaluate
def frontier(e,metric,tv):
    if e(1)[metric]<=tv:return 1.
    return brentq(lambda x:e(x)[metric]-tv,0,1,xtol=2e-14)
def analytical():
    t=time.monotonic(); rows=[]
    for name,split,idx,p,valid in panels():
        m,e=fine_arrays(p); out={}
        for metric in ['tv','improved_bound','old_bound']:
            d=frontier(e,metric,.01); out[metric]={'delta':d,**e(d)}
        row=dict(panel=name,split=split,id=idx,valid=valid,mu=m,zero=e(0),frontier=out,pmax=float(max(p)))
        rows.append(row)
    assert sum(x['panel']=='qwen' and x['split']=='holdout' for x in rows)==32
    assert sum(x['panel']=='calm' and x['split']=='holdout' for x in rows)==48
    def summ(l):
        v=np.array(l);return {'mean':float(np.mean(v)),'median':float(np.median(v)),'min':float(np.min(v)),'max':float(np.max(v))}
    summary={}
    for name in ('qwen','calm'):
        for s in ('dev','holdout'):
            z=[r for r in rows if r['panel']==name and r['split']==s]
            summary[name+'/'+s]={'n':len(z),'raw_valid_fraction':summ([r['valid'] for r in z])}
            for k in ('tv','improved_bound','old_bound'):
                bb=[r['frontier'][k] for r in z]
                summary[name+'/'+s][k]={'delta':summ([v['delta'] for v in bb]),'mean_gain_ceiling':summ([v['upper_mean_speedup'] for v in bb]),'n_ceiling_ge_3':sum(v['upper_mean_speedup']>=3 for v in bb),'n_ceiling_ge_5over3':sum(v['upper_mean_speedup']>=5/3 for v in bb),'true_tv':summ([v['tv'] for v in bb])}
    (OUTPUT/'analytical.json').write_text(json.dumps(dict(summary=summary,rows=rows,elapsed_seconds=time.monotonic()-t),indent=1))
    for k,r in summary.items(): print(k,r['n'],[(metric,'median',r[metric]['mean_gain_ceiling']['median'],'max',r[metric]['mean_gain_ceiling']['max'],'>=3',r[metric]['n_ceiling_ge_3'],'median delta',r[metric]['delta']['median']) for metric in ('tv','improved_bound','old_bound')],flush=True)
CPP=r"""
#include <iostream>
#include <iomanip>
#include <vector>
#include <algorithm>
#include <numeric>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <sstream>
#include <unordered_set>
#include <unordered_map>
#include <random>
using namespace std;
struct Rng{uint64_t a;Rng(uint64_t x):a(x){}uint64_t raw(){a+=0x9e3779b97f4a7c15ULL;uint64_t t=a;t=(t^(t>>30))*0xbf58476d1ce4e5b9ULL;t=(t^(t>>27))*0x94d049bb133111ebULL;return t^(t>>31);}double u(){return (raw()>>11)*0x1.0p-53;}};
struct Alias{
 vector<double> w; vector<int> alt;
 explicit Alias(const vector<double>& p){int n=p.size();w.resize(n);alt.resize(n);vector<int> s,l;for(int i=0;i<n;i++){w[i]=p[i]*n;(w[i]<1?s:l).push_back(i);alt[i]=i;}while(!s.empty()&&!l.empty()){int a=s.back(),b=l.back();s.pop_back();l.pop_back();alt[a]=b;w[b]-=1-w[a];(w[b]<1?s:l).push_back(b);} for(int a:s)w[a]=1;for(int a:l)w[a]=1;}
 int draw(Rng& r)const{int i=int(r.u()*w.size());return r.u()<w[i]?i:alt[i];}};
struct Tape{const Alias& tab;double v;vector<int> x;Rng r;Tape(const Alias&a,double v,uint64_t seed):tab(a),v(v),r(seed){x.reserve(1024);}
 int at(int i){if(i>4000000)throw runtime_error("unbounded run crossed explicit guard; NO results issued");while(i>=int(x.size()))x.push_back(v>=1||r.u()<v?tab.draw(r):-1);return x[i];}
 int valid(int& n){while(true){int y=at(n++);if(y>=0)return y;}}};
typedef unordered_set<int> Set;
typedef unordered_map<int,int> Map;
int coll(Tape&t,int& n,Set& s){s.clear();while(true){int y=t.valid(n);if(!s.insert(y).second)return y;}}
int cftp(Tape&t,int& n){Set s;int def=coll(t,n,s);Map exc;for(int i:s)if(i!=def)exc[i]=i;
 while(!exc.empty()){int y=coll(t,n,s);auto look=[&](int a){auto it=exc.find(a);return it==exc.end()?def:it->second;};int nxt=look(y);Map neu;for(int i:s){int z=look(i);if(z!=nxt)neu[i]=z;}def=nxt;exc.swap(neu);}return def;}
int sample(Tape&t,Rng&r,double d,int& n){for(;;){int x=cftp(t,n);for(int j=1;;j++){if(d>0&&r.u()<d)return x;Set s;int y=coll(t,n,s);int m=s.count(x)+(y==x);if(m==2||(m==1&&r.u()<.5))return x;if(r.u()<.75/j)break;}}}
using W=vector<pair<int,double>>;
double sfn(int n){return n<2?0.:n*(n-1)*pow(n-.5,.75);}
W jk(const Map& c,int unknown){if(c.empty())return {{unknown,1}};double W0=0,N=0;for(auto v:c){N+=v.second;W0+=sfn(v.second);}bool fallback=W0<=0;vector<double> d, w;W out;double avg=0,total=0;for(auto v:c){double weight=sfn(v.second), dif=weight-sfn(v.second-1);d.push_back(dif);w.push_back(weight);if(W0-dif<=0)fallback=true;else avg+=(v.second/N)/(W0-dif);}int i=0;for(auto v:c){double a=fallback?v.second:max(0.,N*w[i]/W0-(N-1)*(w[i]*avg-(v.second/N)*d[i]/(W0-d[i])));out.emplace_back(v.first,a);total+=a;i++;}if(total<=0){for(auto& v:out)v.second=double(c.at(v.first))/N;}else for(auto& v:out)v.second/=total;return out;}
struct Stat{
 vector<double> sum[2],shift;vector<int> cost;int n[2]={0,0},timeouts=0;double sq=0;
 Stat(const vector<double>& s):shift(s){sum[0].resize(s.size());sum[1].resize(s.size());}
 // Each observation is shift_i plus sparse signed vector z. Difference-to-target is evaluated by analytically adding the exact shift.
 void add(int h,int t,const W& w,int minus=-1,bool f=false){cost.push_back(t);timeouts+=f;n[h]++;double n2=0;for(auto v:w){sum[h][v.first]+=v.second;n2+=v.second*v.second;if(v.first==minus)n2-=2*v.second;}if(minus>=0){sum[h][minus]-=1;n2+=1;}sq+=n2;}
 void emit(ostream& out){sort(cost.begin(),cost.end());int nall=cost.size();double l2=0,full=0,proj=0,projcross=0,sumscore=0;int H=min(16,(int)shift.size()-1);double rest[2]={0,0},fullcross=0;for(int i=0;i<(int)shift.size();i++){double a=shift[i]+sum[0][i]/n[0],b=shift[i]+sum[1][i]/n[1];l2+=a*b;full+=fabs((a+b)*.5)*.5;double cross=((a>0)-(a<0))*b*.25+((b>0)-(b<0))*a*.25;fullcross+=cross;if(i<H){proj+=fabs(a+b)*.25;projcross+=cross;}else{rest[0]+=a;rest[1]+=b;}}proj+=fabs(rest[0]+rest[1])*.25;projcross+=(((rest[0]>0)-(rest[0]<0))*rest[1]+((rest[1]>0)-(rest[1]<0))*rest[0])*.25;
 out<<"{\"mean\":"<<accumulate(cost.begin(),cost.end(),0.)/nall<<",\"p95\":"<<cost[int(ceil(nall*.95))-1]<<",\"p99\":"<<cost[int(ceil(nall*.99))-1]<<",\"miss640\":"<<double(timeouts)/nall<<",\"l2_cross\":"<<l2<<",\"tv_plugin\":"<<full<<",\"tv_full_signed_witness\":"<<fullcross<<",\"proj_tv_plugin\":"<<proj<<",\"proj_signed_witness\":"<<projcross<<"}";}
};
int main(int argc,char** argv){int n=stoi(argv[1]),reps=stoi(argv[2]);double valid=stod(argv[3]),ds=stod(argv[4]),df=stod(argv[5]),mu=stod(argv[6]);uint64_t seed=stoull(argv[7]);vector<double> p(n),q(n+1),sl[3];cin.read((char*)p.data(),n*8);if(!cin||reps%2)throw runtime_error("payload"); const double d[3]={0,ds,df};
 double z=0;for(int i=0;i<n;i++){q[i]=pow(p[i],2.75);z+=q[i];}for(double &v:q)v/=z;vector<string> names;vector<Stat> stats;
 for(int a=0;a<3;a++){sl[a].resize(n+1);double sum=0;for(int i=0;i<n;i++){sl[a][i]=p[i]*p[i]*pow(d[a]+(1-d[a])*mu*p[i]/2,.75);sum+=sl[a][i];}for(int i=0;i<=n;i++)sl[a][i]=sl[a][i]/sum-q[i];if(a==0)for(auto& v:sl[a])v=0;const char* nm=(a==0?"wald":a==1?"oracle":"devfixed");for(auto s:{"_uncapped","_jk640"}){names.emplace_back(string(nm)+s);stats.emplace_back(sl[a]);}}
 auto negq=q;for(auto& v:negq)v=-v;int fixed[]={32,64,96,128,160,192,256,320,384,512,640},nf=11;for(int B:fixed){names.emplace_back("jk"+to_string(B));stats.emplace_back(negq);}for(int k:{6,12}){names.emplace_back("adaptive_jk"+to_string(k));stats.emplace_back(negq);}
 Alias alias(p);for(int rep=0;rep<reps;rep++){int g=rep%2;uint64_t rseed=seed+uint64_t(rep)*0x3333333333333391ULL;Tape t(alias,valid,rseed);Map count;int pos=0,mx=0,adap[2]={0,0};W tail;
 for(int j=0;j<nf;j++){int B=fixed[j];while(pos<B){int y=t.at(pos++);if(y>=0)mx=max(mx,++count[y]);}W w=jk(count,n);stats[6+j].add(g,B,w);if(B==64||B==128||B==256||B==384||B==640){for(int i=0;i<2;i++)if(!adap[i]&&(mx>=(i?12:6)||B==640)){stats[6+nf+i].add(g,B,w);adap[i]=B;}}if(B==640)tail=std::move(w);}
 for(int a=0;a<3;a++){int cost=0;Rng r(rseed^0x1fdde25b1543abcdULL);int y=sample(t,r,d[a],cost);stats[2*a].add(g,cost,{},-1,cost>640);if(cost<=640)stats[2*a+1].add(g,cost,{});else stats[2*a+1].add(g,640,tail,y,true);}}
 // Mixture marginal, NOT a weighted average of endpoint TVs: exact conditional averaging across routing draws. P95 uses the corresponding cost-mixture CDF.
 if(argc==12){
 auto mix=[&](string label,string aa,string bb,double weight){int a=find(names.begin(),names.end(),aa)-names.begin(),b=find(names.begin(),names.end(),bb)-names.begin(); const Stat&A=stats[a],&B=stats[b];Stat M(A.shift);M.n[0]=A.n[0];M.n[1]=A.n[1];for(int h:{0,1})for(int j=0;j<=n;j++)M.sum[h][j]=(1-weight)*A.sum[h][j]+weight*B.sum[h][j];Rng router(seed^0x8810abc72873ULL);for(int i=0;i<reps;i++)M.cost.push_back(router.u()<weight?B.cost[i]:A.cost[i]);names.push_back(label);stats.push_back(std::move(M));};
 mix("matched_fixed_jk",string("jk")+argv[8],string("jk")+argv[9],stod(argv[10]));mix("matched_adaptive_jk","adaptive_jk6","adaptive_jk12",stod(argv[11]));}
 cout<<setprecision(12)<<"{";for(int j=0;j<(int)names.size();j++){if(j)cout<<",";cout<<"\""<<names[j]<<"\":";stats[j].emit(cout);}cout<<"}"<<endl;}
"""
def ci_mean(a,seed=33471):
    a=np.asarray(a); b=np.random.default_rng(seed).integers(0,len(a),(4096,len(a)));return [float(a.mean()),*np.quantile(a[b].mean(axis=1),[.025,.975]).tolist()]
def summarize_mc(records,init):
    out={}
    for name in ('qwen','calm'):
        dev=[r for r in records if r['panel']==name and r['split']=='dev']
        if len(dev)!=16:continue
        # Match a randomized baseline by DEV mean raw labels. Mixtures chosen without holdout; interpolation of arm TVs is an upper bound, not its exact TV.
        nm='devfixed_jk640';wanted=np.mean([r['arms'][nm]['mean'] for r in dev]); bs=[32,64,96,128,160,192,256,320,384,512,640]
        lo=max((b for b in bs if b<=wanted),default=32);hi=min((b for b in bs if b>=wanted),default=640); wh=min(1,max(0,(wanted-lo)/(max(hi-lo,1))))
        a6=np.mean([r['arms']['adaptive_jk6']['mean'] for r in dev]);a12=np.mean([r['arms']['adaptive_jk12']['mean'] for r in dev]);wa=min(1,max(0,(wanted-a6)/max(a12-a6,1e-15)))
        for split in ('dev','holdout'):
            z=[r for r in records if r['panel']==name and r['split']==split]
            if not z:continue
            met=lambda a,f: np.array([r['arms'][a][f] for r in z])
            match=lambda a,b,w,f:(1-w)*met(a,f)+w*met(b,f)
            a='oracle_uncapped';base='wald_uncapped'; fix='devfixed_jk640'
            # Report paired ratio of mean-per-context p95, not pooled p95. 95% paired context bootstrap.
            def ratio(x,y):
                inds=np.random.default_rng(128886).integers(0,len(x),(4096,len(x)));s=x[inds].mean(1)/y[inds].mean(1);return [float(np.mean(x)/np.mean(y)),*list(map(float,np.quantile(s,[.025,.975])))]
            fixed={k:ci_mean(v) for k,v in {
                'wald_uncapped_mean':met(base,'mean'),'oracle_uncapped_mean':met(a,'mean'),
                'oracle_uncapped_p95':met(a,'p95'),'wald_uncapped_p95':met(base,'p95'),'oracle_modeled_tv':[r['init']['frontier']['tv']['tv'] for r in z],
                'devfixed_delta_no_cap_true_tv':met('devfixed_uncapped','tv_plugin'),
                'wald_jk640_cost':met('wald_jk640','mean'),'devfixed_jk640_cost':met(fix,'mean'),'devfixed_jk640_p95':met(fix,'p95'),
                'devfixed_miss640':met(fix,'miss640'),'wald_miss640':met(base,'miss640'),
                'devfixed_jk640_full_tv_plugin':met(fix,'tv_plugin'),'devfixed_jk640_projected_signed_tv_witness':met(fix,'proj_signed_witness'),
                'devfixed_jk640_l2sq':met(fix,'l2_cross'), 'adap_jk6_l2sq':met('adaptive_jk6','l2_cross'),'adap_jk12_l2sq':met('adaptive_jk12','l2_cross'),
                'pilot32_oracle_delta_cost_relative_to_one_slack_output':[1+32*r['init']['frontier']['tv']['A'] for r in z],
                'fixed_jk_mean':match('jk'+str(lo),'jk'+str(hi),wh,'mean'), 'fixed_jk_TV_upper_plugin':match('jk'+str(lo),'jk'+str(hi),wh,'tv_plugin'),
                'adaptive_jk_mean':match('adaptive_jk6','adaptive_jk12',wa,'mean'),
                }.items()}
            fixed.update({'oracle_mean_speedup':ratio(met(base,'mean'),met(a,'mean')),'oracle_p95_speedup':ratio(met(base,'p95'),met(a,'p95')),
                    'wald_p95_reduction_fraction_devfixed_jk640':(lambda r:[1-r[0],1-r[2],1-r[1]])(ratio(met(fix,'p95'),met(base,'p95'))), 'fixed_jk_mixture':[lo,hi,wh], 'adaptive_jk_mixture12':wa,'n':len(z)})
            # Single nearby fixed JK and adaptive endpoints: signed and plug-in TV are distinct noise-aware diagnostics, full-pair U-statistic squared L2 is unbiased.
            for method in [f'jk{lo}',f'jk{hi}','adaptive_jk6','adaptive_jk12']:
                for field in ['mean','p95','tv_plugin','proj_signed_witness','l2_cross']:
                    fixed[f'{method}_{field}']=ci_mean(met(method,field))
            out[name+'/'+split]=fixed
    return out
def simulate(reps,lockpath=None):
    start=time.monotonic(); init=json.loads((OUTPUT/'analytical.json').read_text())['rows']; mapping={(r['panel'],r['split'],r['id']):r for r in init}
    # Freeze a single feasible dev-tuned maximum delta per panel. No claim of holdout certification.
    freeze={m:min(r['frontier']['tv']['delta'] for r in init if r['panel']==m and r['split']=='dev') for m in ['qwen','calm']}
    lock=json.loads(Path(lockpath).read_text())['summary'] if lockpath else None
    suffix='_locked' if lock else ''; rows=[]; nn=OUTPUT/f'context_r{reps}{suffix}.jsonl'; completed={}
    if nn.exists():
        for li in nn.read_text().splitlines():
            if li:
                v=json.loads(li); completed[(v['panel'],v['split'],v['id'])]=v
    with tempfile.TemporaryDirectory() as td:
        src=Path(td)/'cpu.cpp'; exe=src.with_suffix('');src.write_text(CPP);subprocess.run([shutil.which('clang++') or 'c++','-std=c++17','-O3',str(src),'-o',str(exe)],check=True)
        with nn.open('a') as fo:
            for model,s,i,p,v in panels():
                k=(model,s,i);ini=mapping[k]
                if k in completed: rows.append(completed[k]);continue
                P=np.sort(p)[::-1].astype(np.float64); seed=int.from_bytes(hashlib.sha256(f'slacklaw-1204-v1|{model}|{i}|{reps}'.encode()).digest()[:8],'big')
                delta=ini['frontier']['tv']['delta']; extra=[]
                if lock:
                    dev=lock[model+'/dev']; ll,hh,w=dev['fixed_jk_mixture']; extra=[str(int(ll)),str(int(hh)),str(w),str(dev['adaptive_jk_mixture12'])]
                sm=subprocess.run([str(exe),str(len(P)),str(reps),str(v),str(delta),str(freeze[model]),str(ini['mu']),str(seed),*extra],input=P.tobytes(),capture_output=True,check=True)
                row=dict(panel=model,split=s,id=i,devfixed_delta=freeze[model],arms=json.loads(sm.stdout),init=ini);rows.append(row);fo.write(json.dumps(row)+'\n');fo.flush()
                if len(rows)%16==0:print('replays',len(rows),'elapsed',round(time.monotonic()-start,1),flush=True)
    summary=summarize_mc(rows,init)
    if lock:
        for dataset in ('qwen','calm'):
            for split in ('dev','holdout'):
                zs=[r for r in rows if r['panel']==dataset and r['split']==split]
                S=summary[dataset+'/'+split]
                S['previous_dev_frozen_mix']=[lock[dataset+'/dev']['fixed_jk_mixture'],lock[dataset+'/dev']['adaptive_jk_mixture12']]
                S['n_holdout_above_dev_allowed_tv']=sum(r['arms']['devfixed_uncapped']['tv_plugin']>.01 for r in zs)
                for arm in ('matched_fixed_jk','matched_adaptive_jk','wald_jk640','devfixed_jk640','oracle_jk640'):
                    for key in ('mean','p95','tv_plugin','l2_cross','proj_signed_witness'): S[arm+'__'+key]=ci_mean([r['arms'][arm][key] for r in zs])
                for arm in ('matched_fixed_jk','matched_adaptive_jk'):
                    # For a fixed panel with independent simulator repetitions, Jensen + McDiarmid yields a finite-MC upper bound on true TV.
                    # One replacement changes each empirical probability vector's TV by <=1/n, even Rao-Blackwellized.
                    t=S[arm+'__tv_plugin'][0];S[arm+'__mean_true_tv_upper_mc99']= t+np.sqrt(np.log(100)/(2*len(zs)*reps))
                    for alt in ('wald_jk640','devfixed_jk640'):
                        for key in ('mean','p95','l2_cross','tv_plugin','proj_signed_witness'):
                            S[arm+'__minus__'+alt+'__'+key]=ci_mean([r['arms'][arm][key]-r['arms'][alt][key] for r in zs])
                S['p95_reduction_due_to_slack_at_equal_cap']=ci_mean([r['arms']['wald_jk640']['p95']-r['arms']['devfixed_jk640']['p95'] for r in zs])
    (OUTPUT/f'mc_r{reps}{suffix}.json').write_text(json.dumps(dict(summary=summary,reps_per_context=reps,ncontexts=len(rows),elapsed_this_invocation=time.monotonic()-start,frozen_delta=freeze,cpp_sha256=hashlib.sha256(CPP.encode()).hexdigest()),indent=1))
    for nm,fields in summary.items():print(nm,'uncap mean/p95 improvement',fields['oracle_mean_speedup'],fields['oracle_p95_speedup'],'pilot32 multiplier',fields['pilot32_oracle_delta_cost_relative_to_one_slack_output'][0],flush=True)
def smoke():
    """Independent end-to-end check: direct output counts and direct CFTP/gate measurements; NO analytic control variates."""
    code=CPP[:CPP.index('int main(int argc')]+r"""
int main(int argc,char**argv){int k=stoi(argv[1]),m=stoi(argv[2]);double d=stod(argv[3]);vector<double> p(k);cin.read((char*)p.data(),k*8);Alias z(p);vector<int> counts(k);double tot=0,pro=0;for(int i=0;i<m;i++){uint64_t seed=81734189ULL+uint64_t(i)*0x3333333333333391ULL;Tape t(z,1,seed);Rng r(seed^0x0ffeecbbdad70ULL);int n=0;int y=sample(t,r,d,n);counts[y]++;tot+=n;n=0;cftp(t,n);pro+=n;}cout<<setprecision(14)<<tot/m<<" "<<pro/m<<" ";for(auto n:counts)cout<<double(n)/m<<" ";}
"""
    out=[]
    with tempfile.TemporaryDirectory() as td:
        src=Path(td)/'smoke.cpp';exe=src.with_suffix('');src.write_text(code);subprocess.run([shutil.which('clang++') or 'c++','-std=c++17','-O3',str(src),'-o',str(exe)],check=True)
        for p in [np.array([.45,.32,.22,.01]),np.array([.97,.02,.01]),np.array([.2]*5)]:
            mu,e=fine_arrays(p); zero=e(0)
            for d in [0,.02,.4]:
                obj=e(d); reps=100000
                vals=np.fromstring(subprocess.run([str(exe),str(len(p)),str(reps),str(d)],capture_output=True,input=p.tobytes(),check=True).stdout.decode(),sep=' ')
                observed,proposal=vals[:2]; outp=vals[2:]; weights=p*p*(d+(1-d)*mu*p/2)**BETA;true=weights/weights.sum();tv=float(np.abs(true-outp).sum()/2);pred=(proposal+mu*obj['h'])/obj['A']
                assert tv<.01 and abs(observed/pred-1)<.025,(p,d,tv,observed,pred)
                out.append(dict(p=p.tolist(),delta=d,reps=reps,draws_measured=observed,draws_predicted=pred,output_tv_sampling_error=tv,unadjusted_empirical_output=outp.tolist(),analytic_output=true.tolist()))
    (OUTPUT/'SMOKE.json').write_text(json.dumps(out,indent=1));print('9/9 smoke tests passed: empirical output vs analytic law, measured raw cost vs model; max TV',max(r['output_tv_sampling_error'] for r in out))
def lowbudget(reps):
    """Exploratory CALM matched-mean experiment with all arms now capped at 192 RAW calls, not 640."""
    from collections import defaultdict
    t=time.monotonic();ini={(r['split'],r['id']):r for r in json.loads((OUTPUT/'analytical.json').read_text())['rows'] if r['panel']=='calm'}
    delta=min(r['frontier']['tv']['delta'] for (s,i),r in ini.items() if s=='dev')
    code=CPP
    for old,new in [('||B==640)){stats[6+nf+i]', '||B==192)){stats[6+nf+i]'),('if(B==64||B==128||B==256||B==384||B==640)', 'if(B==32||B==64||B==96||B==128||B==160||B==192)'),('if(B==640)tail=', 'if(B==192)tail='),('cost>640','cost>192'),('cost<=640','cost<=192'),('.add(g,640,tail','.add(g,192,tail')]:
        if old not in code:raise ValueError(old)
        code=code.replace(old,new)
    # Add a third genuinely stronger shorter-budget control: JK threshold 3 (vs 6), mixture tuned on dev.
    code=code.replace('for(int k:{6,12})','for(int k:{3,6})').replace('mx>=(i?12:6)', 'mx>=(i?6:3)').replace('mix("matched_adaptive_jk","adaptive_jk6","adaptive_jk12"', 'mix("matched_adaptive_jk","adaptive_jk3","adaptive_jk6"')
    bysplit=defaultdict(list);extra=[];devlock=None
    with tempfile.TemporaryDirectory() as td:
        src=Path(td)/'low.cpp';exe=src.with_suffix('');src.write_text(code);subprocess.run([shutil.which('clang++') or 'c++','-std=c++17','-O3',str(src),'-o',str(exe)],check=True)
        for stage in ('dev','holdout'):
            for m,s,i,p,valid in panels():
                if m!='calm' or s!=stage:continue
                P=np.sort(p)[::-1].astype(np.float64);e=ini[s,i];seed=int.from_bytes(hashlib.sha256(f'calm-low192-v1-{i}-{reps}'.encode()).digest()[:8],'big')
                proc=subprocess.run([str(exe),str(len(p)),str(reps),str(valid),str(e['frontier']['tv']['delta']),str(delta),str(e['mu']),str(seed),*extra],capture_output=True,input=P.tobytes(),check=True)
                arms=json.loads(proc.stdout);arms={k.replace('jk640','jk192cap') if '_jk640' in k else k:v for k,v in arms.items()}
                bysplit[stage].append(dict(id=i,arms=arms))
            if stage=='dev':
                rows=bysplit[stage];av=lambda ar:np.mean([r['arms'][ar]['mean'] for r in rows]); cost=av('devfixed_jk192cap');x,y=av('adaptive_jk3'),av('adaptive_jk6');w=min(1,max(0,(cost-x)/(y-x))); bs=[32,64,96,128,160,192];lo=max(b for b in bs if b<=cost);hi=min(b for b in bs if b>=cost);u=(cost-lo)/max(hi-lo,1)
                devlock=dict(mean=cost,adaptive3=x,adaptive6=y,weight6=w,fixedlow=lo,fixedhigh=hi,weightupper=u,delta=delta);extra=[str(lo),str(hi),str(u),str(w)]
                (OUTPUT/'low192_devlock.json').write_text(json.dumps(devlock,indent=1))
    rows=bysplit['holdout'];report={}
    for arm in ('wald_uncapped','oracle_uncapped','wald_jk192cap','devfixed_jk192cap','oracle_jk192cap','matched_fixed_jk','matched_adaptive_jk'):
        report[arm]={k:ci_mean([r['arms'][arm][k] for r in rows]) for k in ('mean','p95','l2_cross','tv_plugin','proj_signed_witness')};report[arm]['mean_tv_mc99_upper']=report[arm]['tv_plugin'][0]+np.sqrt(np.log(100)/(2*len(rows)*reps))*(2 if '192cap' in arm else 1)
    for alt in ('wald_jk192cap','devfixed_jk192cap'):
        report['adaptive_minus_'+alt]={k:ci_mean([r['arms']['matched_adaptive_jk'][k]-r['arms'][alt][k] for r in rows]) for k in ('mean','p95','l2_cross','tv_plugin')}
    # 0.25% total error for this single directional test. JK plugin is upward biased in expectation.
    # Each learned half witness is evaluated on the independent other half; validate with the larger 2-RANGE tail
    # for oracle-mean plus timeout*(JK - onehot continuation), even though deployed algorithms use no logits.
    M=len(rows); significance=.0025; pval=significance/3
    U=float(report['matched_adaptive_jk']['tv_plugin'][0]+np.sqrt(np.log(1/pval)/(2*M*reps)))
    L=float(report['devfixed_jk192cap']['proj_signed_witness'][0]-2*np.sqrt(np.log(1/pval)/(2*M*(reps//2))))
    (OUTPUT/'low192_gain_boundary.json').write_text(json.dumps(dict(contexts=M,reps=reps,composite_alpha=significance,per_component_alpha=pval,adaptive_jk_tv_mc_upper=U,slack_jk_tv_mc_lower=L,max_possible_true_mean_gain_vs_adaptive=U-L,reused_calm_laws_only=True),indent=1))
    (OUTPUT/f'calm_low192_r{reps}.json').write_text(json.dumps(dict(frozen=devlock,rows=bysplit,report=report,wall_sec=time.monotonic()-t,reps=reps),indent=1))
    print('CALM-192',devlock,[(a,report[a]['mean'][0],report[a]['p95'][0],report[a]['tv_plugin'][0]) for a in ('wald_jk192cap','devfixed_jk192cap','matched_fixed_jk','matched_adaptive_jk')],flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--stage',choices=('analytic','mc','all','smoke','lowbudget'),default='all');parser.add_argument('--reps',type=int,default=2048);parser.add_argument('--lock',type=Path,help='Use fixed/adaptive comparator mixtures chosen solely on an earlier dev split.');cli=parser.parse_args()
    OUTPUT.mkdir(exist_ok=True)
    if cli.stage=='lowbudget':lowbudget(cli.reps)
    if cli.stage=='smoke':smoke()
    if cli.stage in ('analytic','all'):analytical()
    if cli.stage in ('mc','all'):simulate(cli.reps,cli.lock)
