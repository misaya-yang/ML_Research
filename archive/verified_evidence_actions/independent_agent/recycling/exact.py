from __future__ import annotations
import argparse,functools,itertools,json
from fractions import Fraction as F
from pathlib import Path
import sympy as sp

N=4;FULL=2**N-1
ORIG=((6,2),(10,10),(5,5),(7,4),(11,3),(12,0),(10,0))
weights=(F(1,2),F(1,2),F(1,2),F(1,2),0,F(1,2),F(1,2))
X=tuple(range(2**N))
accepted=tuple(x for x in X if not any(x&s==v for s,v in ORIG));P=F(len(accepted),len(X));bad=set(X)-set(accepted)

def mask(s):return tuple(x for x in X if not x&(~s&FULL))

def sample_targets(x,r):return [x&~r|a for a in mask(r)]

def all_scopes(events,x):
    active=tuple(i for i,(s,v) in enumerate(events) if x&s==v)
    @functools.lru_cache(None)
    def recurse(mark,checked):
        S=functools.reduce(int.__or__,(s for i,(s,v) in enumerate(events) if mark>>i&1),0)
        candidates=[i for i,(s,v) in enumerate(events) if not (mark|checked)>>i&1 and s&S]
        if not candidates:return frozenset([S])
        outs=set()
        for i in candidates:
            s,v=events[i];valid=((x^v)&s&S)==0
            if valid:outs.update(recurse(mark|1<<i,checked))
            else:outs.update(recurse(mark,checked|1<<i))
        return frozenset(outs)
    return recurse(sum(1<<i for i in active),0) if active else frozenset()

def prime_cubes():
    all_bad={(s,v) for s in range(1,FULL+1) for v in mask(s) if all(x in bad for x in X if x&s==v)}
    return sorted((s,v) for s,v in all_bad if not any((s^(1<<i),v&(s^(1<<i))) in all_bad for i in range(N) if s>>i&1))

def value_prs(covers):
    scopes={x:all_scopes(covers,x) for x in sorted(bad)};inds=sorted(bad);pidx={x:i for i,x in enumerate(inds)};pol={x:min(scopes[x]) for x in inds}
    while True:
        A=sp.eye(len(inds));b=sp.zeros(len(inds),1)
        for x in inds:
            r=pol[x];i=pidx[x];b[i,0]=r.bit_count();ys=sample_targets(x,r)
            for y in ys:
                if y in pidx:A[i,pidx[y]]-=sp.Rational(1,len(ys))
        val=A.inv()*b;E={x:F(val[pidx[x]]) for x in inds}
        def branch(x,r):
            ys=sample_targets(x,r);return r.bit_count()+sum(E.get(y,0) for y in ys)/len(ys)
        best={x:min(scopes[x],key=lambda r:branch(x,r)) for x in inds}
        if all(branch(x,best[x])==E[x] for x in inds):return N+sum(E.values())/len(X),scopes
        pol=best

@functools.lru_cache(None)
def lazy_value(s,v):
    if not any(x&s==v for x in accepted) or s==FULL:return F(0)
    return min(1+(lazy_value(s|1<<i,v)+lazy_value(s|1<<i,v|1<<i))/2 for i in range(N) if not s>>i&1)

@functools.lru_cache(None)
def lazy_cdf(t,s=0,v=0):
    if not any(x&s==v for x in accepted):return lazy_cdf(t,0,0)
    if s==FULL:return F(1)
    if t<=0:return F(0)
    return max((lazy_cdf(t-1,s|1<<i,v)+lazy_cdf(t-1,s|1<<i,v|1<<i))/2 for i in range(N) if not s>>i&1)

masses={c:F(0) for c in range(N+1)}
for (s,v),w in zip(ORIG,weights):masses[s.bit_count()]+=w*F(1,2**s.bit_count())
masses[N]=1-P-sum(masses.values());assert all(sum(w for (s,v),w in zip(ORIG,weights) if x&s==v)<=1 for x in X)
@functools.lru_cache(None)
def fractional_cdf(t):
    if t<N:return F(0)
    return P+sum(p*fractional_cdf(t-d) for d,p in masses.items() if p)

def prs_cdfs(scopes):
    @functools.lru_cache(None)
    def from_state(t,x):
        if x in accepted:return F(1)
        probs=[]
        for r in scopes[x]:
            if t<r.bit_count():continue
            ys=sample_targets(x,r);probs.append(sum(from_state(t-r.bit_count(),y) for y in ys)/len(ys))
        return max(probs,default=F(0))
    return lambda t:sum(from_state(t-N,x) for x in X)/len(X) if t>=N else F(0)

if __name__=='__main__':
    parser = argparse.ArgumentParser(description='Compare exact search policies for a four-bit predicate.')
    parser.add_argument('--output', type=Path, help='also save the JSON receipt at this path')
    args = parser.parse_args()
    v,scope=value_prs(ORIG);new=prime_cubes();vq,sq=value_prs(new);fp=prs_cdfs(scope);fq=prs_cdfs(sq);exp=N+sum(d*p for d,p in masses.items())/P
    z=dict(valid=accepted,original=list(ORIG),prime_cube_cover=new,lp_weights=list(map(str,weights)),recycle=str(exp),best_fresh_lazy=str(lazy_value(0,0)/P),GJL_best_order_original=str(v),GJL_best_order_primes=str(vq),original_scopes={k:sorted(v) for k,v in scope.items()},cdf=[])
    for t in range(4,41):
        a,b,c,d=fractional_cdf(t),lazy_cdf(t),fp(t),fq(t);z['cdf'].append(dict(budget=t,recycle=str(a),lazy=str(b),GJL_original=str(c),GJL_primes=str(d)))
    payload = json.dumps(z, indent=2)+'\n'
    if args.output is not None:
        args.output.write_text(payload)
    print(payload, end='')
