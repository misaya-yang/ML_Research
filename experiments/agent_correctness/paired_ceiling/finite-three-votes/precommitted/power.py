"""Exact Neyman–Pearson power for two compatible populations and 40 unlabeled tasks."""
from fractions import Fraction as Q
from math import ceil, comb, gcd, log
import json

from selector import band_self, enumerate_transcripts, group_bounds, moments, realise


def four_cells(b, g, ell):
    p = (1+3*b)/4
    k_u, k_s = (3*g+ell)/4, 3*(g-ell)/4
    return [(p+k_u)/2, (p-k_u)/2, (1-p+k_s)/2, (1-p-k_s)/2]


def integer_masses(probs):
    denom = 1
    for x in probs:
        denom = denom*x.denominator//gcd(denom, x.denominator)
    nums = [int(x*denom) for x in probs]
    assert sum(nums) == denom and min(nums) > 0
    return nums, denom


def optimal_power(n, null, alt, alpha):
    pn, dn = integer_masses(null)
    pa, da = integer_masses(alt)
    powers0 = [[p**k for k in range(n+1)] for p in pn]
    powers1 = [[p**k for k in range(n+1)] for p in pa]
    states = []
    for i in range(n+1):
        for j in range(n-i+1):
            for k in range(n-i-j+1):
                counts = (i, j, k, n-i-j-k)
                w0 = w1 = 1
                for cell, count in enumerate(counts):
                    w0 *= powers0[cell][count]
                    w1 *= powers1[cell][count]
                multiplicity = comb(n, i)*comb(n-i, j)*comb(n-i-j, k)
                states.append((Q(w1,w0), multiplicity*w0, multiplicity*w1))
    assert sum(x[1] for x in states) == dn**n and sum(x[2] for x in states) == da**n
    remaining = alpha*dn**n
    correct = Q(0)
    for _, w0, w1 in sorted(states, key=lambda row:row[0], reverse=True):
        take = min(Q(1), remaining/w0)
        correct += take*w1
        remaining -= take*w0
        if not remaining:
            break
    return correct/da**n, len(states)


def display(x):
    return {"exact":str(x), "decimal":float(x)}


def main():
    a, b, c, h, g, ell = map(Q, ("1/8","7/16","5/16","27/512","-11/64","-53/256"))
    groups = moments(a,b,c,h,g,ell)[0]
    m0 = a-4*h/3
    ell0 = m0-2*group_bounds(*groups[1])[1]
    assert (m0, ell0) == (Q(7,128), Q(-731,6400))
    assert moments(a,b,c,h,g,ell0)[-1][1] == m0
    assert band_self(a,m0)[1] == h
    stats, _, bayes, reverse = enumerate_transcripts(realise(groups,m0,ell0))
    assert stats == [a,b,c,h,g,ell0] and bayes == reverse == (1+c)/2
    alpha = Q(1,20)
    null, alt = four_cells(b,g,ell0), four_cells(b,g,ell)
    optimal, count = optimal_power(40, null, alt, alpha)
    divergence = sum(float(x)*log(float(x/y)) for x,y in zip(alt, null))
    required = .8*log(.8/float(alpha)) + .2*log(.2/(1-float(alpha)))
    necessary_n = ceil(required/divergence)
    assert necessary_n == 304
    # The parity-only sufficient inequality needs ell < -9/64.
    threshold = min(4*(c-h)-3*a, a-4*h/3) - (b-c+4*h/3)
    assert threshold == Q(-9,64)
    p0, p1 = (1+threshold)/2, (1+ell)/2
    def cdf(k, p):
        return sum(Q(comb(40,i))*p**i*(1-p)**(40-i) for i in range(k+1))
    k = max(k for k in range(41) if cdf(k,p0) <= alpha)
    assert k == 11 and cdf(k,p1) <= optimal
    return {"n_unlabeled":40, "null_m":m0, "null_ell":ell0, "alternative_ell":ell,
            "cell_order":["U agree","U disagree","S agree","S disagree"],
            "null_cell_probabilities":null, "alternative_cell_probabilities":alt,
            "histograms":count, "false_positive_rate":alpha, "optimal_power":display(optimal),
            "necessary_tasks_for_80pct_power_by_KL":necessary_n,
            "parity_only_sufficient_test":{"positive_product_count_at_most":k,
                "false_positive_at_its_boundary":display(cdf(k,p0)), "power":display(cdf(k,p1))}}


if __name__ == "__main__":
    print(json.dumps(main(), default=str, indent=2))
