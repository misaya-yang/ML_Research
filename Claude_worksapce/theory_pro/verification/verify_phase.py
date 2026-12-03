"""Exact small-histogram checks and an independently metered implementation.

Run with python3 verify_phase.py. No probability estimate is used by the sampler.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import comb, factorial, log, sqrt
from random import Random
from statistics import mean, stdev


def compositions(total, parts):
    if parts == 1:
        yield (total,)
        return
    for first in range(total + 1):
        for rest in compositions(total - first, parts - 1):
            yield (first, *rest)


def hweights(counts, order):
    return [comb(v, order) for v in counts]


def envelope(counts, order):
    current = sum(hweights(counts, order))
    increase = max((comb(v + order, order) - comb(v, order) for v in counts),
                   default=1)
    return current + max(1, increase)


def exact_histograms(prob, n):
    for c in compositions(n, len(prob)):
        multiplicity = factorial(n)
        for v in c:
            multiplicity //= factorial(v)
        p_hist = F(multiplicity)
        for v, u in zip(c, prob):
            p_hist *= u**v
        yield c, p_hist


def enum_batch(prob, n, s):
    masses = [F() for _ in prob]
    for c, weight in exact_histograms(prob, n):
        for i, tuples in enumerate(hweights(c, s)):
            if tuples:
                residual = list(c)
                residual[i] -= s
                masses[i] += weight * F(tuples, envelope(residual, s))
    reciprocal = sum(weight / envelope(c, s)
                     for c, weight in exact_histograms(prob, n - s))
    assert masses == [comb(n, s) * reciprocal * u**s for u in prob]
    return masses, reciprocal


def coefficients(delta, limit):
    coeffs = [F(1)]
    for j in range(limit):
        coeffs.append(coeffs[-1] * (j + delta) / (j + 1))
    return coeffs


def continuation_bounds(u, delta, start, cutoff):
    lo, hi = F(), F(1)
    for j in range(cutoff - 1, start - 1, -1):
        next_weight = (1 - u) * (j + delta) / (j + 1)
        lo, hi = u + next_weight * lo, u + next_weight * hi
    return lo, hi


def exact_checks():
    examples = [
        ([F(9, 25), F(16, 25)], [F(3, 5), F(4, 5)], 2),
        ([F(27, 216), F(64, 216), F(125, 216)],
         [F(3, 6), F(4, 6), F(5, 6)], 3),
    ]
    cases, cell_count = 0, 0
    max_bracket = F()
    for prob, roots, degree in examples:
        assert [t**degree for t in roots] == prob
        for exponent in range(1, degree):
            delta = F(exponent, degree)
            for h in (2, 3):
                k = h - 1
                for n_h, n_k in ((h, k), (h + 2, k + 1), (h + 4, k)):
                    masses_h, b_h = enum_batch(prob, n_h, h)
                    masses_k, b_k = enum_batch(prob, n_k, k)
                    ah, ak = comb(n_h, h), comb(n_k, k)
                    limit = (ah + ak - 1) // ak
                    rho = delta * ah / (limit * ak)
                    eta = 1 / (1 + rho)
                    coeffs = coefficients(delta, limit)
                    norm = sum(coeffs[:-1])
                    assert coeffs[-1] == delta * norm / limit
                    assert sum(j * v for j, v in enumerate(coeffs[:-1])) / norm == (
                        delta * (limit - 1) / (1 + delta))
                    accepted = []
                    for i, (u, root) in enumerate(zip(prob, roots)):
                        v = 1 - u
                        partial = sum(coeffs[j] * v**j for j in range(limit))
                        tail = root**(-exponent) - partial
                        cond = u * tail / (v**limit * coeffs[-1])
                        cb_lo, cb_hi = continuation_bounds(u, delta, limit, limit + 360)
                        assert cb_lo <= cond <= cb_hi
                        # Two computations: observed-table masses and a closed-form coefficient.
                        raw_short = eta * b_k * masses_h[i] * partial / norm
                        long_prefix = (1 - eta) * b_h * masses_k[i] * v**limit
                        raw_total = raw_short + long_prefix * cond
                        closed = eta * ah * b_k * b_h / norm * u**h / root**exponent
                        assert raw_total == closed
                        assert raw_short + long_prefix * cb_lo <= closed <= (
                            raw_short + long_prefix * cb_hi)
                        max_bracket = max(max_bracket, long_prefix * (cb_hi - cb_lo))
                        accepted.append(raw_total)
                        cell_count += 1
                    target = [u**h / root**exponent for u, root in zip(prob, roots)]
                    assert [x/sum(accepted) for x in accepted] == [
                        x/sum(target) for x in target]
                    cases += 1
    print(f"rational exactness cases={cases}, per-label equalities={cell_count}, TV=0")
    print(f"max independent recursive probability bracket width={float(max_bracket):.3e}")


def numeric_tail_checks():
    from scipy.special import betainc
    # g_L(u) is the upper mass of negative-binomial(δ,u), equivalently I_(1-u)(L,δ).
    checked, worst = 0, 0
    for ds, n, z in product((.001, .01, .1, .27, .6, .95, .999),
                            (1, 2, 5, 32, 100, 1000, 8192),
                            (1e-11, 1e-7, 1e-3, .02, .3, .95, 1.0)):
        val = betainc(n, ds, 1 - z)
        envelope_val = min(1., 4 * ds * (1 + max(0, -log(n*z))))
        assert val <= envelope_val + 1e-11
        checked += 1
        worst = max(worst, val/envelope_val)
    print(f"negative-binomial tail inequality cases={checked}, max ratio={worst:.8f}")


class UniformOracle:
    def __init__(self, size, rng):
        self.size, self.rng, self.count = size, rng, 0

    def draw(self):
        self.count += 1
        return self.rng.randrange(self.size)


def sample(sampler_input, h, dnum, dden, rng):
    oracle, delta = sampler_input, F(dnum, dden)
    k = h - 1

    def coin(p):
        return rng.randrange(p.denominator) < p.numerator

    def pilot(s):
        if s == 1:
            return 1
        c = Counter()
        length = 0
        while True:
            label = oracle.draw()
            c[label] += 1
            length += 1
            if c[label] == s:
                return length

    def reciprocal(n, s):
        c = Counter(oracle.draw() for _ in range(n - s))
        return rng.randrange(envelope(list(c.values()), s)) == 0

    def tuple_batch(n, s):
        c = Counter(oracle.draw() for _ in range(n))
        weights = [(x, comb(m, s)) for x, m in c.items() if m >= s]
        total = sum(w for _, w in weights)
        if not total:
            return None
        pick = rng.randrange(total)
        for x, w in weights:
            if pick < w:
                c[x] -= s
                den = envelope(list(c.values()), s)
                return x if rng.randrange(den) < total else None
            pick -= w
        raise AssertionError("out of range")

    while True:
        nh = max(pilot(h), pilot(h))
        nk = max(pilot(k), pilot(k))
        ah, ak = comb(nh, h), comb(nk, k)
        length = (ah + ak - 1) // ak
        eta = 1 / (1 + delta * ah / (length * ak))
        if coin(eta):
            if not reciprocal(nk, k):
                continue
            x = tuple_batch(nh, h)
            if x is None:
                continue
            # β(δ,1)-binomial representation of weights is not required for correctness.
            # Sample J backwards by P(J=j | J<=j) = δ/(j+δ). The first atom is forced.
            for j in range(length - 1, 0, -1):
                if coin(delta / (j + delta)):
                    break
            else:
                j = 0
            if all(oracle.draw() != x for _ in range(j)):
                return x
        else:
            if not reciprocal(nh, h):
                continue
            x = tuple_batch(nk, k)
            if x is None or any(oracle.draw() == x for _ in range(length)):
                continue
            j = length
            while True:
                if oracle.draw() == x:
                    return x
                if not coin((j + delta) / (j + 1)):
                    break
                j += 1


def sampler_checks():
    rng = Random(102938)
    for h, n, dn, dd, reps in ((2, 9, 1, 16, 220), (2, 64, 1, 8, 220),
                                (3, 16, 1, 8, 220)):
        oracle, costs = UniformOracle(n, rng), []
        returned = Counter()
        for _ in range(reps):
            before = oracle.count
            returned[sample(oracle, h, dn, dd, rng)] += 1
            costs.append(oracle.count - before)
        assert sum(costs) == oracle.count
        assert sum(returned.values()) == reps
        chi2 = sum((returned[i] - reps/n)**2 / (reps/n) for i in range(n))
        print(f"Monte Carlo U_{n} h={h} δ={dn}/{dd} reps={reps} "
              f"total={oracle.count} mean={mean(costs):.2f} "
              f"SEM={stdev(costs)/sqrt(reps):.2f} chi2/df={chi2/(n-1):.2f}")


if __name__ == "__main__":
    exact_checks()
    numeric_tail_checks()
    sampler_checks()
