"""Exact finite-state verification of the shared-envelope series split."""

from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from math import isqrt, prod


def histogram_law(probs, size):
    law = {(0,)*len(probs): F(1)}
    for _ in range(size):
        after = {}
        for counts, probability in law.items():
            for x, mass in enumerate(probs):
                counts_up = list(counts)
                counts_up[x] += 1
                key = tuple(counts_up)
                after[key] = after.get(key, F(0)) + probability*mass
        law = after
    return law


def check(probs, h, n, cutoff):
    delta = F(1,2)
    coef = [F(1)]
    for j in range(cutoff):
        coef.append(coef[-1]*(delta+j)/(j+1))
    A = sum(coef[:-1]); B=coef[-1]/(1-delta); v=n*B/A
    assert A == cutoff*coef[-1]/delta
    m=len(probs)
    low_mass = histogram_law(probs,n-1)
    high_mass = histogram_law(probs,n)

    @lru_cache(None)
    def envelope(residual):
        def restored_total(branch, x):
            total = sum(prod(block[i]+(i==x) for block in residual[:branch]) for i in range(m))
            return total+(x==m)  # Unseen-label restoration.
        return max(max(restored_total(h,x),v*restored_total(h-1,x)) for x in range(m+1))

    residual_law = product(low_mass.items(), repeat=h)
    inverse = sum(prod(p for _,p in s)/envelope(tuple(c for c,_ in s)) for s in residual_law)
    gate = [F(0)]*m
    for branch in (h,h-1):
        stage=[F(0)]*m
        blocks=[high_mass if j<branch else low_mass for j in range(h)]
        for sample in product(*(block.items() for block in blocks)):
            weight=prod(p for _,p in sample)
            counts=tuple(c for c,_ in sample)
            tuples=[prod(b[i] for b in counts[:branch]) for i in range(m)]
            for x, number in enumerate(tuples):
                if not number: continue
                residual=tuple(tuple(c-(i==x and j<branch) for i,c in enumerate(block))
                               for j,block in enumerate(counts))
                denom=envelope(residual)
                multiplier=1 if branch==h else v
                assert multiplier*sum(tuples)<=denom
                stage[x]+=weight*multiplier*number/denom
        for x,p in enumerate(probs):
            assert stage[x] == (1 if branch==h else v)*n**branch*p**branch*inverse
            inv_sqrt=F(isqrt(p.denominator),isqrt(p.numerator))
            assert inv_sqrt**2*p==1
            partial=sum(b*(1-p)**j for j,b in enumerate(coef[:-1]))
            acceptance=partial/A if branch==h else p*(inv_sqrt-partial)/B
            assert 0<=acceptance<=1
            gate[x]+=stage[x]*acceptance/2
    for x,p in enumerate(probs):
        inv_sqrt=F(isqrt(p.denominator),isqrt(p.numerator))
        assert gate[x] == n**h*inverse*p**h*inv_sqrt/(2*A)
    return len(gate)


if __name__=='__main__':
    cases=coords=0
    for probs in [(F(1),),(F(9,25),F(16,25)),(F(1,9),F(4,9),F(4,9))]:
        for h,n in [(2,1),(2,2),(2,3),(3,2),(3,3),(4,2)]:
            for cutoff in (1,3,7):
                coords+=check(probs,h,n,cutoff)
                cases+=1
    print(f'Shared-envelope window: {cases} exact catalogue cases, {coords} full output-mass identities; both branch prefilters and all pathwise probability bounds passed.')
