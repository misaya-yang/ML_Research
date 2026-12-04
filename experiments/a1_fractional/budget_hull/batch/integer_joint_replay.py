"""Joint p^2 sampler: rational packing, plus bottleneck-aware multi-output DP."""
import argparse,json,random,hashlib,statistics,math
from pathlib import Path
from collections import Counter, defaultdict
from functools import lru_cache
from fractions import Fraction as Q
from itertools import product
from math import comb, factorial,prod
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'Claude_worksapce/A_STAR_Long/NextCard'))
from packing import partitions

@lru_cache(None)
def routes(c,m):
    if not m:return {c:1}
    r=Counter()
    for x,mult in Counter(c).items():
        if x<2:continue
        v=list(c);v.remove(x)
        if x>2:v.append(x-2)
        for rest,w in routes(tuple(sorted(v,reverse=True)),m-1).items():
            r[rest]+=mult*comb(x,2)*w
    return dict(r)

def compile_kernel(n,m):
    table={c:routes(c,m) for c in partitions(n)}
    peak=defaultdict(int); neighbors=defaultdict(list)
    for c,row in table.items():
        z=sum(row.values())
        for r,w in row.items():
            peak[r]=max(peak[r],z);neighbors[r].append((c,w))
    w={r:Q(1,z) for r,z in peak.items()}
    slack={c:1-sum(a*w[r] for r,a in row.items()) for c,row in table.items()}
    assert min(slack.values())>=0
    old={c:float(1-v) for c,v in slack.items()}
    # Packing increases all residual weights, retaining exactness on every p.
    for r in sorted(w,reverse=True):
        d=min(slack[c]/coef for c,coef in neighbors[r])
        w[r]+=d
        for c,coef in neighbors[r]:slack[c]-=coef*d
    assert min(slack.values())>=0
    return w,old,{c:float(1-v) for c,v in slack.items()}

def joint_sample(labels,m,weights,rng):
    """Exact conditional joint law, using a count-shape DP, no tuple enumeration."""
    counts=Counter(labels)
    def shape(c):return tuple(sorted((v for v in c.values() if v),reverse=True))
    @lru_cache(None)
    def sub(c,j):
        return sum((v*weights[r] for r,v in routes(c,j).items()),start=Q(0))
    mass=sub(shape(counts),m)
    if not mass or rng.randrange(mass.denominator)>=mass.numerator:return None
    out=[]
    for j in range(m,0,-1):
        choices=[]
        for x,v in counts.items():
            if v<2:continue
            c=counts.copy();c[x]-=2
            q=comb(v,2)*sub(shape(c),j-1)
            if q:choices.append((x,q))
        den=math.lcm(*(q.denominator for _,q in choices))
        width=[(x,int(q*den)) for x,q in choices]
        ticket=rng.randrange(sum(w for _,w in width))
        for x,w in width:
            if ticket<w:
                counts[x]-=2;out.append(x);break
            ticket-=w
        else:raise AssertionError('no exact route')
    return tuple(out)

def sample_plan(draw_one,rng,n,m,plan,weights):
    out=[]
    while m and n>=2*m:
        b,j=plan[n,m]
        assert j<=m and b<=n-2*(m-j)
        answer=joint_sample([draw_one() for _ in range(b)],j,weights[b,j],rng)
        n-=b
        if answer is not None:
            out.extend(answer);m-=j
    return None if m else tuple(out)

def outcomes(c,m,weights):
    if not m:yield (),Q(1);return
    for label,v in enumerate(c):
        if v>=2:
            r=(*c[:label],v-2,*c[label+1:])
            if m==1:
                yield (label,),comb(v,2)*weights[tuple(sorted(filter(None,r),reverse=True))]
            elif m>1:
                for t,w in outcomes(r,m-1,weights):
                    yield (label,)+t,comb(v,2)*w

def validate(weights):
    tally=0
    for n,m in ((6,2),(8,2),(9,3)):
      for p in ((Q(1,2),Q(1,2)),(Q(1,2),Q(1,3),Q(1,6))):
        total=defaultdict(Q)
        for c in product(range(n+1),repeat=len(p)):
            if sum(c)!=n:continue
            weight=Q(factorial(n),prod(factorial(x) for x in c))*prod(a**b for a,b in zip(p,c))
            rs=list(outcomes(c,m,weights[n,m]));assert sum(w for _,w in rs)<=1
            for x,w in rs:total[x]+=weight*w
        success=sum(total.values());z=sum(v*v for v in p)
        assert all(total[x]==success*prod(p[i]**2/z for i in x) for x in product(range(len(p)),repeat=m))
        tally+=1
    return tally

def estimate(p,cache,draws,seed):
    rng=random.Random(seed); ns=sorted({n for n,_ in cache})
    groups={n:Counter() for n in ns};labels=list(range(len(p))); nn=set(ns)
    for _ in range(draws):
        c=Counter()
        for n,x in enumerate(rng.choices(labels,p,k=max(ns)),1):
            c[x]+=1
            if n in nn:groups[n][tuple(sorted(c.values(),reverse=True))]+=1
    out={}
    for (n,m),(old,new) in cache.items():
        out[n,m]=[sum(a*b.get(c,0) for c,a in groups[n].items())/draws for b in (old,new)]
    # Analytic, feasible baseline action: one independent pair.
    out[2,1]=[sum(x*x for x in p)]*2
    return out

def solve(s,mode,policy=None):
    V={(n,0):1. for n in range(97)};P={}
    for n in range(1,97):
      for m in range(1,min(n//2,8)+1):
        if mode=='serial': actions=[(b,j) for b,j in s if j==1 and b<=n-2*(m-1)]
        else:actions=[(b,j) for b,j in s if j<=m and b<=n-2*(m-j)]
        if policy is not None:actions=[policy[n,m]]
        V[n,m],P[n,m]=max((prob*V.get((n-b,m-j),0)+(1-prob)*V.get((n-b,m),0),(b,j)) for b,j in actions for prob in [s[b,j]])
    return V,P

def source(path):
    pds=defaultdict(dict)
    for l in path.open():
      d=json.loads(l);pid=d['pid'];i=d['sample_idx'];assert i not in pds[pid]
      x=d['extracted_answer'];pds[pid][i]=x if x and x!='<none>' else ('unparsed',i)
    leaves={}
    for pid,c in pds.items():
      assert len(c)==64
      leaves[pid]=[x/len(c) for x in Counter(c.values()).values()]
    return leaves

def ci(x,seed=20261203):
    rng=random.Random(seed); bs=sorted(statistics.mean(rng.choices(x,k=len(x))) for _ in range(3000))
    return [bs[75],bs[2924]]

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--reps',type=int,default=768);a=p.parse_args()
 cache={};weights={};table=[]
 grid=[(8,2),(12,2),(16,4),(24,4),(24,8),(32,8),(32,2),(48,4),(64,8),(96,8)]
 choices=set((n,1) for n in range(2,33))|{(n,m) for n,m in grid if n<=32}|{(6,2),(9,3),(12,4)}
 for n,m in sorted(choices):
    w,o,v=compile_kernel(n,m);weights[n,m]=w;cache[n,m]=(o,v)
    table.append({'n':n,'m':m,'active_patterns':sum(bool(x) for x in o.values()),'improved':sum(v[c]>x+1e-12 for c,x in o.items())})
 print('rational audits:',validate(weights),flush=True)
 original=source(a.source); ranked=sorted(original,key=lambda k:hashlib.sha256(('joint-packing-aime-v2/'+k).encode()).digest()); split=len(ranked)//2
 fits={}; tests={}
 for i,pid in enumerate(ranked):
    fits[pid]=estimate(original[pid],cache,a.reps,10100+i)
    tests[pid]=estimate(original[pid],cache,a.reps*2,29300+i)
 synthetic={'uniform32':[1/32]*32,'uniform8':[1/8]*8,'zipf32':[1/(i+1)**1.1 for i in range(32)],'concentrated':[.65]+[.35/7]*7}
 for name,q in synthetic.items():
    z=sum(q);q=[v/z for v in q]
    fits[name]=estimate(q,cache,a.reps,40100+len(fits))
    tests[name]=estimate(q,cache,a.reps*2,50500+len(tests))
 pol={}
 for mode in ('serial','joint'):
    pref={key:statistics.mean(fits[pid][key][1] for pid in ranked[:split]) for key in cache}
    pol[mode]=solve(pref,mode)[1]
 rows=[]
 for name in ranked[split:]+list(synthetic):
    t={k:v[1] for k,v in tests[name].items()}
    fit={k:v[1] for k,v in fits[name].items()}
    res={mode:solve(t,mode,policy=pol[mode] if name in original else solve(fit,mode)[1])[0] for mode in ('serial','joint')}
    oracle={mode:solve(t,mode,policy=solve(fit,mode)[1])[0] for mode in ('serial','joint')}
    for (n,m) in grid:
      rows.append(dict(law=name,n=n,m=m,pmax=max(original.get(name,synthetic.get(name))),raw_joint_new=t.get((n,m)),raw_joint_old=tests[name].get((n,m),[None])[0],serial=res['serial'][n,m],joint=res['joint'][n,m],serial_perlaw=oracle['serial'][n,m],joint_perlaw=oracle['joint'][n,m]))
 stats=[]
 for (n,m) in grid:
    x=[r for r in rows if r['law'] in original and (r['n'],r['m'])==(n,m)]
    for mode in ('','_perlaw'):
      z=[r['joint'+mode]-r['serial'+mode] for r in x]
      stats.append(dict(n=n,m=m,mode=mode or 'train_frozen',n_test=len(x),serial=statistics.mean(r['serial'+mode] for r in x),joint=statistics.mean(r['joint'+mode] for r in x),delta=statistics.mean(z),ci95=ci(z),wins=sum(v>1e-10 for v in z),losses=sum(v < -1e-10 for v in z)))
 # Smoke the rational sampler with the actual frozen policy, under the draw cap.
 rng=random.Random(8172); budget=24; requests=1000; tally=0
 for _ in range(requests):
    taken=[0]
    def draw_one():
        taken[0]+=1;return rng.randrange(8)
    sample=sample_plan(draw_one,rng,budget,4,pol['joint'],weights)
    assert taken[0]<=budget and (sample is None or len(sample)==4)
    tally+=sample is not None
 receipt=dict(runtime_smoke=dict(requests=requests,budget=budget,delivered=tally),frozen_policy={k:[(n,m,*act) for (n,m),act in v.items()] for k,v in pol.items()},n_reps_dev=a.reps,n_reps_eval=2*a.reps,train=ranked[:split],holdout=ranked[split:],grid=grid,kernels=table,audits=6,source_sha256=hashlib.sha256(a.source.read_bytes()).hexdigest(),stats=stats,rows=rows)
 a.out.write_text(json.dumps(receipt,indent=2)+'\n')
 for r in stats:print(r,flush=True)
if __name__=='__main__':main()
