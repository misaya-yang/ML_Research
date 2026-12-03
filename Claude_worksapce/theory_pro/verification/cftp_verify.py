"""Exact finite checks for the collision-map exponential rates. Uses only stdlib."""
from collections import defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from itertools import combinations, product
from math import factorial, prod
import json


def maps(p, k):
    """Sum stopped discrete histories by the multiset preceding its last draw."""
    n = len(p)
    result = defaultdict(Q)
    pow_over_fact = [[mass**r/factorial(r) for r in range(k)] for mass in p]
    for c in product(range(k), repeat=n):
        multiplicity_probability = factorial(sum(c)) * prod(
            pow_over_fact[i][r] for i, r in enumerate(c)
        )
        if not multiplicity_probability:
            continue
        for winner in range(n):
            if c[winner] == k-1:
                image = tuple(i if c[i] and i != winner else winner for i in range(n))
                result[image] += multiplicity_probability * p[winner]
    assert sum(result.values()) == 1
    return result


def outside_polynomial(p, k, i, j):
    coeff = [Q(1)]
    for ell, rate in enumerate(p):
        if ell in (i, j):
            continue
        term = [rate**r/factorial(r) for r in range(k)]
        mul = [Q(0)] * (len(coeff) + len(term) - 1)
        for a, x in enumerate(coeff):
            for b, y in enumerate(term):
                mul[a+b] += x*y
        coeff = mul
    baseline = sum(x*factorial(r) for r, x in enumerate(coeff))
    gain = sum(x*factorial(r+k-1) for r, x in enumerate(coeff))
    return 1 - (p[i]+p[j])*baseline + (p[i]**k+p[j]**k)*gain/factorial(k-1)


def certified_floor_bound(k):
    """Produce a rational upper bound for exp(-2((k-1)!)^(1/(k-1)))."""
    power = k-1
    scale = 1000
    target = 2**power * factorial(power) * scale**power
    lo, hi = 0, 2*k*scale
    while hi-lo > 1:
        mid = (lo+hi)//2
        if mid**power <= target:
            lo = mid
        else:
            hi = mid
    root_lo = Q(lo, scale)
    return 1/sum(root_lo**a/factorial(a) for a in range(25))


def cardinal_expected(qmaps, n):
    """Exact first-step recurrence for forward image size on uniform N."""
    cost = [Q(0)]*(n+1)
    for size in range(2, n+1):
        trans = defaultdict(Q)
        for mapping, mass in qmaps.items():
            trans[len(set(mapping[:size]))] += mass
        cost[size] = (1+sum(trans[j]*cost[j] for j in range(1,size)))/(1-trans[size])
    return cost[n]


def main():
    examples = [(1,1),(1,1,1),(1,1,1,1),(1,1,1,1,1),
                (3,2,1),(7,3,1,0),(10,3,2,0,0),(1,0,0)]
    pairs = 0
    means = []
    for weights in examples:
        p = [Q(v,sum(weights)) for v in weights]
        for k in range(2,7):
            dis = maps(p,k)
            floor_upper = certified_floor_bound(k)
            for i,j in combinations(range(len(p)),2):
                exact = sum(mass for f,mass in dis.items() if f[i] == f[j])
                assert exact == outside_polynomial(p,k,i,j)
                assert exact >= floor_upper
                pairs += 1
            if len(set(weights)) == 1:
                N = len(p)
                exact = outside_polynomial(p,k,0,1)
                ET = cardinal_expected(dis,N)
                assert 1 <= ET*exact <= k+2+k*k
                if N==2: assert ET == 2**(k-1)
                if N==3 and k==2: assert ET == Q(225,91)
                means.append(dict(N=N,k=k,expected_maps=str(ET),pair_merge=str(exact)))
    D = Decimal
    with localcontext() as ctx:
        ctx.prec = 64
        lo, hi = D(1)/3, D(1)/2
        for _ in range(175):
            a = (lo+hi)/2
            if 3*a-2-2*a.ln()-D(3).ln() > 0:
                lo=a
            else:
                hi=a
        a=(lo+hi)/2
        c=a-1-a.ln()
        low=(D(3).ln()-c).exp()
        up=(2/D(1).exp()).exp()
        constants={name:str(val) for name,val in
                   [('a_star',a),('c_star',c),('uniform_base',low),
                    ('all_upper_base',up),('upper_over_lower',up/low)]}
    print(json.dumps(dict(exact_pair_checks=pairs,exact_uniform_chains=means,
                          decimal_constants=constants),indent=2))


if __name__ == '__main__':
    main()
