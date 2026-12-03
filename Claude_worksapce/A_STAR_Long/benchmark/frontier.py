#!/usr/bin/env python3
"""Finite-budget powered-law frontier. Pure CPU, Python stdlib. No network/model."""
import argparse
from collections import Counter
from fractions import Fraction as F
import json
from math import comb, exp, log1p, factorial, sqrt
from pathlib import Path
import random
from statistics import mean

def high(rho, t):
    x = float(rho) ** float(t)
    return x / (1 + x)

def hf(rho, j):
    x = F(rho) ** j
    return x / (1 + x)

def target_gt(rho, alpha, p):
    """Compare H_alpha and the rational p exactly, including ties."""
    if p == 0: return 1
    if p == 1: return -1
    v = F(rho) ** alpha.numerator - (p / (1-p)) ** alpha.denominator
    return (v > 0)-(v < 0)

def exact_mix_bit(rng, rho, alpha, lo, hi):
    """Bernoulli((H_alpha-lo)/(hi-lo)) via certified comparisons; no float."""
    if not 0 <= lo < hi <= 1 or target_gt(rho, alpha, lo) < 0 or target_gt(rho, alpha, hi) > 0:
        raise ValueError("the target is not bracketed")
    if target_gt(rho, alpha, lo) == 0: return False
    if target_gt(rho, alpha, hi) == 0: return True
    n, den = 0, 1
    while True:
        n = 2*n + rng.getrandbits(1)
        den *= 2
        if target_gt(rho, alpha, lo+(hi-lo)*F(n+1, den)) >= 0: return True
        if target_gt(rho, alpha, lo+(hi-lo)*F(n, den)) <= 0: return False

class Oracle:
    def __init__(self, m, rho, rng, orient=None):
        self.m, self.rng, self.n = m, rng, 0
        self.theta = F(rho)/(1+F(rho))
        self.orient = (0,)*m if orient is None else tuple(orient)
        assert len(self.orient)==m and all(x in (0,1) for x in self.orient)
    def draw(self):
        self.n+=1
        i=self.rng.randrange(self.m)
        high=self.rng.randrange(self.theta.denominator)<self.theta.numerator
        return 2*i+(self.orient[i] ^ (not high))

def signed_counts(draw,n):
    d={}
    for _ in range(n):
        x=draw()
        i=x//2
        d[i]=d.get(i,0)+(1 if x%2==0 else -1)
    return d

def posterior_select(m, d, rng, seen=None):
    """Invariant over permutations and flips; when all d==0 use uniform prior."""
    v=max((abs(c) for c in d.values()), default=0)
    if not v: return rng.randrange(2*m) if seen is None else seen
    i=rng.choice([i for i,c in d.items() if abs(c)==v])
    return 2*i+(d[i]<0)

def exact_cdf(m,n,theta,d):
    """Integer-coefficient EGF via multinomial recurrence (small exact cases)."""
    if d < 0: return F(0)
    b=[sum((comb(s,a)*theta**a*(1-theta)**(s-a)
        for a in range(s+1) if abs(2*a-s)<=d),F(0)) for s in range(n+1)]
    acc=[F(1)]+[F(0)]*n
    for _ in range(m):
        acc=[sum((comb(s,j)*b[j]*acc[s-j] for j in range(s+1)),F(0)) for s in range(n+1)]
    return acc[n]/m**n

def exact_posterior_quality(m,n,rho):
    rho=F(rho)
    theta=rho/(1+rho)
    # E[H_D] = H_0 + sum_{j=1}^n (H_j-H_{j-1})P(D>=j).
    return hf(rho,0)+sum(((hf(rho,j)-hf(rho,j-1))*(1-exact_cdf(m,n,theta,j-1))
                          for j in range(1,n+1)),F(0))

def cap_optimal(m,n,rho,alpha,draw,rng,require_witness=False):
    """Exact in promised shape if attainable within n; otherwise TV-optimal.
    Exact EGF only intended for small n. At larger scale use stop_level + mix.
    """
    if require_witness and n<1: raise ValueError('witness requires one draw')
    quality=exact_posterior_quality(m,n,rho)
    floor = hf(rho,1 if require_witness else 0)
    if target_gt(rho, alpha, quality)<0:
        if not exact_mix_bit(rng,F(rho),alpha,floor,quality):
            return draw() if require_witness else rng.randrange(2*m)
    if not require_witness:
        return posterior_select(m,signed_counts(draw,n),rng)
    seen=draw()
    d=signed_counts(draw,n-1)
    d[seen//2]=d.get(seen//2,0)+(1 if seen%2==0 else -1)
    return posterior_select(m,d,rng,seen)

def stop_level(draw, h):
    """Stop on the first pair whose signed imbalance hits +/-h, return its leader."""
    if h<1: raise ValueError(h)
    d={}
    while True:
        x=draw()
        i=x//2
        v=d[i]=d.get(i,0)+(1 if x%2==0 else -1)
        if abs(v)==h: return x

def exact_promised(draw,rho,alpha,rng):
    h=(alpha.numerator+alpha.denominator-1)//alpha.denominator
    if alpha.denominator==1: return stop_level(draw,h)
    upper=exact_mix_bit(rng,F(rho),alpha,hf(rho,h-1),hf(rho,h))
    return stop_level(draw,h if upper else h-1)

def first_collision(draw,h):
    d={}
    while True:
        x=draw()
        d[x]=d.get(x,0)+1
        if d[x]==h: return x,d

def cftp(draw,h):
    """Collision-map CFTP comparator from ICLR candidate, no promise used."""
    if h==1: return draw()
    winner,seen=first_collision(draw,h)
    default=winner
    exc={x:x for x in seen if x!=winner}
    while exc:
        winner,seen=first_collision(draw,h)
        nd=exc.get(winner,default)
        exc={x:exc.get(x,default) for x in seen if exc.get(x,default)!=nd}
        default=nd
    return default

def kappa(rho,h):
    a=float(rho)/(1+float(rho))
    return (a**h+(1-a)**h)/factorial(h)

def theory_hmean(rho,h,t):
    l,u=high(rho,h-1),high(rho,h)
    return u-(u-l)*exp(-kappa(rho,h)*t**h)

def det_cap_constant(rho,alpha,eps,h):
    r=(high(rho,alpha)-eps-high(rho,h-1))/(high(rho,h)-high(rho,h-1))
    if not 0<r<1: raise ValueError("give an interior tolerance on this step")
    return (-log1p(-r)/kappa(rho,h))**(1/h)

def summary(xs):
    mu=mean(xs)
    sd=sqrt(sum((x-mu)**2 for x in xs)/max(1,len(xs)-1))
    return dict(avg=mu,se=sd/sqrt(len(xs)),n=len(xs))

def counted(draw, n):
    return Counter(draw() for _ in range(n))

def power_from_counts(counts,a, prior=0):
    weights=[(n+prior)**float(a) for n in counts]
    z=sum(weights)
    return [v/z for v in weights]

def tv(a,b): return .5*sum(abs(x-y) for x,y in zip(a,b))

def optimal_convex_mix(lo,hi,target):
    # Weighted median solves the one-dimensional convex L1 fit. Clamp to [0,1].
    z=sorted(((t-l)/(h-l),abs(h-l)) for l,h,t in zip(lo,hi,target) if h!=l)
    if not z: return 0.0,tv(lo,target)
    mid=sum(w for _,w in z)/2; s=0
    for v,w in z:
        s+=w
        if s>=mid: break
    lam=min(1,max(0,v))
    return lam,tv([(1-lam)*l+lam*h for l,h in zip(lo,hi)],target)

def hist_check(root,alpha):
    """Optional empirical diagnosis; no fitting/tuning holdout methods."""
    import hashlib
    result=[]
    for path in sorted(root.glob('*.json')):
        content=path.read_bytes(); obj=json.loads(content)
        if 'counts' not in obj: continue
        counts=list(obj['counts'].values())
        k=alpha.numerator//alpha.denominator
        p=power_from_counts(counts,k); q=power_from_counts(counts,k+1)
        y=power_from_counts(counts,alpha)
        wt,res=optimal_convex_mix(p,q,y)
        result.append({'context':obj.get('context',path.stem),'n':sum(counts),
                       'n_distinct':len(counts),'max_count':max(counts),
                       'sha256':hashlib.sha256(content).hexdigest(),
                       'rounded_down_tv':tv(p,y),'rounded_up_tv':tv(q,y),
                       'oracle_mix_up':wt,'oracle_mix_residual_tv':res})
    if not result: raise ValueError("expected real CALM population JSON with counts")
    return result

def stress(reps, quick=False):
    rho=F(2); a=F(11,4); rho_f=float(rho)
    theta=F(rho)/(1+rho); sigma=float(theta)
    M=(48,192,768,3072) if not quick else (48,192)
    b=(1.5,2.5)
    raw=[]
    # Frozen scales: not fit to any outputs. Bayes Rao–Blackwell vs visible labels.
    for m in M:
      for h in (2,3):
       for j,t in enumerate(b):
        n=round(t*m**(1-1/h))
        rr=random.Random(912603+m*409+h*31+j); rng=random.Random(922603+m*409+h*31+j)
        q=[]; observed=[]; counts=Counter()
        qs=[high(rho,z) for z in range(n+1)]
        for _ in range(reps):
            # Uniform source pairs; orientation alternates across fixed labels.
            d=signed_counts(lambda:2*(i:=rr.randrange(m))+((i%2)^ (rr.random() >=sigma)),n)
            v=max((abs(x) for x in d.values()),default=0)
            counts[v]+=1; q.append(qs[v])
            y=posterior_select(m,d,rng); observed.append((y%2)==((y//2)%2))
        raw.append(dict(m=m,h=h,scaled_budget=t,cap=n,
                        posterior=summary(q), observed=summary(observed),
                        formula=theory_hmean(rho_f,h,n/m**(1-1/h)),
                        max_evidence=dict(sorted(counts.items()))))
    sampled=[]
    for m in M:
      for j,name in enumerate(('round1','round2','round3','exact_frontier','cftp2','cftp3')):
        queries=[]; obs=[]
        rng=random.Random(702603+997*m+31*j)
        sx=min(512,reps)
        for rep in range(sx):
            src=Oracle(m,rho,rng)
            if name=='exact_frontier':
                y=exact_promised(src.draw,rho,a,rng)
            elif name.startswith('cftp'):
                y=cftp(src.draw,int(name[-1]))
            else:
                y=stop_level(src.draw,int(name[-1]))
            queries.append(src.n); obs.append(y%2==0)
        reported=(high(rho,a) if name=='exact_frontier' else high(rho,int(name[-1])))
        sampled.append(dict(m=m,arm=name,calls=summary(queries),p_high=summary(obs),
                            target=reported,proved_tv=abs(high(rho,a)-reported)))
      # Real-comparator call costs via exact renewal analysis with estimated CFTP candidate.
      z=lambda s:m*((sigma/m)**s+((1-sigma)/m)**s)
      zz=z(float(a)); r=z(float(a)-1)/zz
      c2=next(x['calls']['avg'] for x in sampled if x['m']==m and x['arm']=='cftp2')
      sampled.append(dict(m=m,arm='cftp2_mendo_fractional',calls={'avg': r+c2*z(2)/zz},
                          p_high=None,target=high(rho,a),proved_tv=0.0,
                          note='plug measured CFTP2 mean into proved exact renewal cost, no trajectory timing'))
      sampled.append(dict(m=m,arm='direct_fractional',calls={'avg':r+2/zz},
                          p_high=None,target=high(rho,a),proved_tv=0.0,
                          note='analytical early abort + Mendo, uncensored'))
    return dict(contract='known paired support and ratio; CPU synthetic proof stress, not model/GPU evidence',
                rho=str(rho),alpha=str(a),scales=M,sim_reps=reps,
                interpolation_constants={str(h):{str(e):det_cap_constant(rho,a,e,h)
                    for e in al} for h,al in ((2,(.20,.10,.08)),(3,(.06,.03,.01,0.0)))},
                collisions=raw,samplers=sampled)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=Path(__file__).with_name('receipt.json'))
    ap.add_argument('--reps',type=int,default=1536)
    ap.add_argument('--quick',action='store_true')
    ap.add_argument('--calm-populations',type=Path)
    a=ap.parse_args()
    if a.reps<2: ap.error('--reps is too small')
    out=stress(a.reps,a.quick)
    if a.calm_populations:
        out['descriptive_empirical_only']=hist_check(a.calm_populations,F(11,4))
    a.out.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print(a.out)
if __name__=='__main__':main()
