#!/usr/bin/env python3
"""Population-law joint-event test of packed approximate escort samplers, alpha=2.75.

Only IID labels are available to each arm. Population p is known only to the evaluator.
Rao–Blackwellize the downstream outputs; do not average conditional TV distances.
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
import argparse, hashlib, json, math, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from scipy import special
from scipy.stats import binom
import scipy

A = 2.75
H = 32
ARMS = ("plugin", "factorial", "jackknife", "paid_switch", "factorial_split4", "pooled_tail_chao")
# Source family chosen before examining Monte Carlo: exact powered tail probability
# fixed at .10 while support varies; matching it isolates occupancy/finite-sample bias.
SPECS = {
    "dense64": (64, 0.10),
    "mid4096": (4096, 0.10),
    "sparse65536": (65536, 0.10),
    "ragged65536": (65536, 0.10),
    "uniform64": (64, 0.50),
}
RULE = "joint-tail-v2:paid-conditional-multinomial:upper50-upper90:chao"
BS = 32    # logical shards, independent of worker count. Accumulation in order.

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def source(spec):
    K, target_tail = SPECS[spec]
    tail = np.ones(K-H)
    if spec == "ragged65536": tail[:len(tail)//8] = 6.0
    w = (np.sum(tail**A)/H * (1-target_tail)/target_tail)**(1/A)
    den = w*H + tail.sum()
    p = np.concatenate((np.full(H, w/den),tail/den))
    q = p**A; q/=q.sum()
    return p,float(q[H:].sum())

def cuts(m,t):
    # Upper median crossing and a target upper tail with probability <=.10.
    return tuple(sorted(set((int(math.ceil(round(m*t,10))),int(binom.ppf(0.90,m,t))+1))))

def prob(m,ks,t):
    return np.array([special.betainc(k, m-k+1, t) if k<=m else 0.0 for k in ks])

def occupancy(c):
    return np.bincount(c[:H]), np.bincount(c[H:])

def masses(head,tail,n):
    """Equivalent to kernel.weights(Counter(labels), ...), compressed by count."""
    lim=max(len(head),len(tail)); x=np.arange(lim,dtype=float)
    h=np.pad(head,(0,lim-len(head))); b=np.pad(tail,(0,lim-len(tail)))
    obs=(h+b)[1:].sum()
    # Exclude zero-count labels as kernel does; x=0 contributes exactly zero.
    g=x**A
    fac=x*np.maximum(x-1,0)*np.maximum(x-.5,0)**.75
    a=x/n
    loo=a*np.maximum((x-1)/(n-1),0)**A+(1-a)*(x/(n-1))**A
    jack=np.maximum(n*a**A-(n-1)*loo,0)
    def mass(z):
        tot=np.sum((h+b)*z)
        mass=float(np.sum(b*z)/tot) if tot>0 else float(np.sum(b*g)/np.sum((h+b)*g))
        if not 0 <= mass <= 1+1e-12: raise ArithmeticError("invalid baseline mass")
        return min(mass,1.)
    vals=[mass(z) for z in (g,fac,jack)]
    return np.array(vals + [vals[1] if (h[1]+b[1])/obs>.5 else vals[2]])

def pooled_tail_chao(parts,rng):
    """Data-split approximate sampler, not an oracle. Returns its true tail-event probability.
    Select 32 heads in one half; learn frequencies and Chao tail support in the other.
    Samples in the estimated tail are drawn with replacement from second-half tail observations.
    The true head set enters ONLY the final event integration, never head selection or weights.
    """
    a=parts[0]+parts[1]; b=parts[2]+parts[3]
    observed=np.flatnonzero(a>0)
    if len(observed)<=H: chosen=observed
    else:
        counts=a[observed]; kth=np.partition(counts,-H)[-H]
        above=observed[counts>kth]; tied=observed[counts==kth]
        chosen=np.r_[above,rng.choice(tied,size=H-len(above),replace=False)]
    hw=b[chosen].astype(float)**A
    bt=b.copy(); bt[chosen]=0
    total=bt.sum()
    if total==0: return float(hw[chosen>=H].sum()/hw.sum())
    f1=np.count_nonzero(bt==1); f2=np.count_nonzero(bt==2)
    # Chao1 is used only as a heuristic, not a confidence bound on support.
    unseen=((total-1)/total)*(f1*f1/(2*f2) if f2 else f1*(f1-1)/2)
    est_K=np.count_nonzero(bt)+unseen
    tw=(float(total)/est_K)**(A-1)*total
    return float((hw[chosen>=H].sum()+tw*bt[H:].sum()/total)/(hw.sum()+tw))

def splitprob(sub,ks,ts):
    if len(ts)!=4: raise ValueError("four independent banks required")
    j=np.arange(sub+1); coef=special.comb(sub,j)
    pm=np.array([1.0])
    for t in ts:
        pm=np.convolve(pm,coef*t**j*(1-t)**(sub-j))
    return np.array([pm[k:].sum() for k in ks])

def unit(task):
    spec,cap,m,seed,chunk,nreps=task; p,t=source(spec); ks=cuts(m,t)
    rng=np.random.default_rng(np.random.SeedSequence([seed,list(SPECS).index(spec),cap,chunk]))
    sums=np.zeros((len(ARMS),len(ks))); sqs=sums.copy()
    for _ in range(nreps):
        # Four independently drawn banks of n/4 IID observations. Their union is
        # exactly one n-draw bank and is shared by all competing arms.
        groups=rng.multinomial(cap//4,p,size=4)
        cond=np.zeros_like(sums)
        u=masses(*occupancy(groups.sum(axis=0)),cap)
        for i,v in enumerate(u): cond[i]=prob(m,ks,v)
        s=[masses(*occupancy(c),cap//4)[1] for c in groups]
        cond[4]=splitprob(m//4,ks,s)
        cond[5]=prob(m,ks,pooled_tail_chao(groups,rng))
        if not np.isfinite(cond).all() or cond.min() < -1e-13 or cond.max() > 1+1e-12:
            raise ArithmeticError("invalid conditional event probability")
        cond=np.clip(cond,0.,1.)
        sums+=cond; sqs+=cond*cond
    return spec,cap,nreps,sums,sqs

def summarize(n,ss,qq,target,endpoints,level):
    # Simultaneous two-sided coverage; split family alpha equally between Hoeffding
    # and two-sided Maurer–Pontil empirical Bernstein; intersect both intervals.
    # Independent trials with conditional probabilities in [0,1].
    mean=ss/n; var=np.maximum((qq-ss*ss/n)/(n-1),0)
    delta=(1-level)/endpoints
    rh=math.sqrt(math.log(4/delta)/(2*n))
    re=math.sqrt(2*var*math.log(8/delta)/n)+7*math.log(8/delta)/(3*(n-1))
    rad=min(rh,re)
    lo=max(0,mean-rad)-target; hi=min(1,mean+rad)-target
    return {"target_event_mass":target,"method_event_mass":mean,"signed_gap":mean-target,
            "simul_ci":[lo,hi],"joint_tv_lower95":max(0.,lo,-hi),"mc_se":math.sqrt(var/n)}

def atomic(p,v):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+".partial"); tmp.write_text(json.dumps(v,indent=2,sort_keys=True,allow_nan=False)+"\n"); tmp.replace(p)

def run(args):
    start=time.perf_counter(); m=args.m
    if m<4 or m%4 or any(n<8 or n%4 for n in args.budgets): raise ValueError("M and budgets divisible by four")
    if args.reps<2 or args.workers<1 or len(set(args.budgets))!=len(args.budgets) or len(set(args.sources))!=len(args.sources): raise ValueError("invalid inputs")
    specs=args.sources; caps=args.budgets; rows=[]
    E=sum(len(cuts(m,source(s)[1])) for s in specs)*len(caps)*len(ARMS)
    tasks=[(s,c,m,args.seed,i,min(BS,args.reps-i*BS)) for s in specs for c in caps for i in range((args.reps+BS-1)//BS)]
    out={}; j=0
    def consume(items):
        nonlocal j
        for s,c,n,ss,qq in items:
            if (s,c) not in out: out[(s,c)]=[0,np.zeros_like(ss),np.zeros_like(qq)]
            out[(s,c)][0]+=n;out[(s,c)][1]+=ss;out[(s,c)][2]+=qq;j+=1
    if args.workers==1: consume(map(unit,tasks))
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as ex: consume(ex.map(unit,tasks,chunksize=1))
    for s in specs:
        _,t=source(s); ks=cuts(m,t); T=prob(m,ks,t)
        for c in caps:
            n,ss,qq=out[(s,c)]
            for a,name in enumerate(ARMS):
                events={str(k):summarize(n,ss[a,i],qq[a,i],T[i],E,args.level) for i,k in enumerate(ks)}
                rows.append({"source":s,"budget":c,"arm":name,"replicates":n,"events_count_at_least":events,
                             "joint_tv_lower95":max(e["joint_tv_lower95"] for e in events.values())})
    result=dict(protocol=RULE,model="IID population labels; no CALM timing, reference or delivery claim",
                alpha=A,m=m,sources={s:dict(K=SPECS[s][0],K_head=H,target_tail_mass=source(s)[1]) for s in specs},
                budgets=caps,arms=ARMS,reps=args.reps,seed=args.seed,workers=args.workers,
                interval_method="simultaneous bounded-variable Hoeffding + empirical Bernstein intersection",
                simultaneous_level=args.level,endpoints=E,seconds=time.perf_counter()-start,
                python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__,
                code_sha256=sha(__file__),rows=rows)
    atomic(args.out,result)
    return result

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--reps",type=int,default=256)
    a.add_argument("--m",type=int,default=128)
    a.add_argument("--budgets",type=int,nargs="+",default=[65536,131072])
    a.add_argument("--sources",choices=SPECS,nargs="+",default=list(SPECS))
    a.add_argument("--workers",type=int,default=1)
    a.add_argument("--level",type=float,default=.95,choices=[.95])
    a.add_argument("--seed",type=int,default=20261205)
    a.add_argument("--out",type=Path,required=True)
    args=a.parse_args(); res=run(args)
    print(f"{len(res['rows'])} cells, simultaneous {res['simultaneous_level']:.0%}, {res['seconds']:.1f}s -> {args.out}")
    for row in res["rows"]:
        if row["arm"]=="paid_switch":
            print(f"{row['source']:13s} n={row['budget']:6} {row['arm']:16s} TV >= {row['joint_tv_lower95']:.4f}")
if __name__=="__main__": main()
