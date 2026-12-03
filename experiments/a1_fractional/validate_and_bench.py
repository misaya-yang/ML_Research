"""CPU-only validation and matched sampled-oracle benchmark. No model-weight access."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from itertools import product
from math import sqrt
from statistics import mean, median, stdev
from time import perf_counter
import json
import random
import fractional_power as fp


class Oracle:
    def __init__(self, counts, seed):
        self.rng = random.Random(seed)
        self.labels = tuple(range(len(counts)))
        self.counts = tuple(counts)
        from itertools import accumulate
        self.cdf = tuple(accumulate(self.counts))
        self.calls = 0

    def draw_one(self):
        from bisect import bisect_right
        self.calls += 1
        return bisect_right(self.cdf, self.rng.randrange(self.cdf[-1]))

    def draw_batch(self, n):
        return [self.draw_one() for _ in range(n)]


def exact_proposal_audit():
    # Enumerate input tuples and remove one selected witness; independently
    # brute-force all u,v completions for the denominator.
    checked = 0
    for probs in [(Fraction(1,2), Fraction(1,3), Fraction(1,6)),
                  (Fraction(4,49), Fraction(9,49), Fraction(36,49))]:
        for n in (1,2):
            p = list(probs)
            H = [Fraction() for _ in p]
            def total(c):
                return sum(c[0][v]*c[1][v]*(1+c[2][v]) for v in range(5))
            for path in product(range(3), repeat=3*n):
                c = [Counter(path[j*n:(j+1)*n]) for j in range(3)]
                w = Fraction(1)
                for v in path:
                    w *= p[v]
                for x in range(3):
                    for z in range(3):
                        mult = c[0][x]*c[1][x]*c[2][z]
                        if not mult:
                            continue
                        c[0][x]-=1; c[1][x]-=1; c[2][z]-=1
                        D = 0
                        for a,b in product(range(5), repeat=2):
                            c[0][a]+=1; c[1][a]+=1; c[2][b]+=1
                            D=max(D,total(c))
                            c[0][a]-=1; c[1][a]-=1; c[2][b]-=1
                        H[x] += w*mult*(1+n*(x==z))/D
                        c[0][x]+=1; c[1][x]+=1; c[2][z]+=1
            Q = [H[x]/(p[x]**2*(Fraction(1,n)+p[x])) for x in range(3)]
            assert Q[0] == Q[1] == Q[2], (p,n,Q)
            checked += len(p)
    return checked


def trial_one(sampler, counts, alpha, repetitions, seed):
    out, costs = Counter(), []
    a = Oracle(counts, seed)
    rng = random.Random(seed ^ 10594291)
    t = perf_counter()
    for _ in range(repetitions):
        old = a.calls
        out[sampler(a, rng, alpha)] += 1
        costs.append(a.calls-old)
    sec = perf_counter()-t
    costs.sort()
    return dict(mean=mean(costs), sem=stdev(costs)/sqrt(len(costs)) if len(costs)>1 else None,
                median=median(costs), p90=costs[int(.9*len(costs))],
                p99=costs[int(.99*len(costs))], fraction_over_256=sum(x>256 for x in costs)/len(costs),
                fraction_over_1024=sum(x>1024 for x in costs)/len(costs),
                label_counts=dict(out), seconds=sec)


def smoke():
    checked=exact_proposal_audit()
    for alpha in ('2', '2.5', '2.75'):
        counts=[9,4,2]
        target=[v**float(alpha)/sum(c**float(alpha) for c in counts) for v in counts]
        for name,sampler in (('new',fp.sample_new),('old',fp.sample_old),('direct',fp.sample_reject)):
            r=trial_one(sampler,counts,alpha,1536,8124452)
            assert max(abs(r['label_counts'].get(i,0)/1536-p) for i,p in enumerate(target)) < .052, (alpha,name,r)
            r.pop("seconds")
            print(json.dumps(dict(test="distribution_smoke",alpha=alpha,method=name,**r)))
    c=trial_one(fp.sample_old,[1,1],'2',4000,30139)
    assert abs(c['mean']-5) < .25, c
    print(json.dumps(dict(status="pass",exact_proposal_label_checks=checked,
                          binary_cftp_calls=c['mean'],binary_cftp_expected=5)))


def main():
    ap=ArgumentParser()
    ap.add_argument("--smoke",action="store_true")
    ap.add_argument("--n",type=int,nargs="+",default=[16,64,256])
    ap.add_argument("--power",nargs="+",default=["2","2.01","2.5","2.75"])
    ap.add_argument("--rep",type=int,default=128)
    ap.add_argument("--seed",type=int,default=20261203)
    ap.add_argument("--laws",type=str)
    ap.add_argument("--family",choices=["uniform","two-level","zipf","head"],default="two-level")
    ap.add_argument("--methods",nargs="+",choices=["new","old","direct"],default=["new","old","direct"])
    a=ap.parse_args()
    if a.smoke:
        smoke()
        return
    if a.laws:
        with open(a.laws) as f:
            rows=[(r["pid"],r["counts"]) for r in json.load(f)]
    else:
        def make(n):
            if a.family=="uniform": return [1]*n
            if a.family=="two-level": return [3]*(n//2)+[1]*(n-n//2)
            if a.family=="head": return [n-1]+[1]*(n-1)
            return [max(1,round(100000/(i**1.15))) for i in range(1,n+1)]
        rows=[(f"{a.family}-{n}",make(n)) for n in a.n]
    funcs={"new":fp.sample_new,"old":fp.sample_old,"direct":fp.sample_reject}
    for i,(pid,counts) in enumerate(rows):
        for alpha in a.power:
            d=float(alpha)
            Z=lambda r: sum((c/sum(counts))**r for c in counts)
            gamma=sqrt(Z(2))/Z(d-1)
            for j,method in enumerate(a.methods):
                seed=a.seed+i*917+j*777
                r=trial_one(funcs[method],counts,alpha,a.rep,seed)
                r.pop("label_counts")
                print(json.dumps(dict(pid=pid,alpha=alpha,method=method,seed=seed,
                     exact_target_R=Z(d-1)/Z(d),gamma=gamma,**r)),flush=True)

if __name__=="__main__":
    main()
