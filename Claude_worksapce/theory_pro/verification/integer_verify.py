"""Finite exact checks for the integer audit. Run with Python 3.10+."""
from fractions import Fraction
from math import comb, factorial, gcd, lcm, prod
import json


def counts(total, dims):
    """All weak compositions in named coordinates."""
    if dims == 1:
        yield (total,)
        return
    for first in range(total + 1):
        for tail in counts(total - first, dims - 1):
            yield (first, *tail)


def canonical_laws(max_denominator=12, max_support=8):
    """All rational laws on the grid up to permutation and common scaling."""
    by_support = {s: [] for s in range(1, max_support + 1)}
    for s in by_support:
        for total in range(s, max_denominator + 1):
            for raw in counts(total - s, s):
                w = tuple(x + 1 for x in raw)
                if tuple(sorted(w, reverse=True)) == w and gcd(*w) == 1:
                    by_support[s].append(w)
    return by_support


def multinomial(c):
    return factorial(sum(c)) // prod(factorial(z) for z in c)


def single_batch(k, n, s, grid):
    """Check polynomial coefficients symbolically, then evaluate direct grid output."""
    fact = [factorial(x) for x in range(n + 1)]
    choose = [comb(x, k) if x >= k else 0 for x in range(n + k + 1)]
    choose_nk = comb(n, k)
    records = []
    common_den = 1
    verified = histograms = 0
    for c in counts(n, s):
        histograms += 1
        w = tuple(choose[v] for v in c)
        if not any(w):
            continue
        full_mult = fact[n] // prod(fact[v] for v in c)
        arms = []
        for i, wi in enumerate(w):
            if not wi:
                continue
            r = list(c)
            r[i] -= k
            residual_mass = sum(choose[v] for v in r)
            increment = max([1] + [choose[v+k] - choose[v] for v in r])
            implementation_d = residual_mass + increment
            possible_reinsertions = [residual_mass + 1]  # fresh label
            for j in range(s):
                restored = r.copy()
                restored[j] += k
                possible_reinsertions.append(sum(choose[v] for v in restored))
            direct_d = max(possible_reinsertions)
            assert implementation_d == direct_d and sum(w) <= direct_d
            # Left coefficient uses the actual proposal followed by acceptance.
            # Right coefficient holds out k fixed positions and uses the other n-k.
            coeff = full_mult * wi
            assert Fraction(coeff, implementation_d) == Fraction(
                choose_nk * multinomial(r), direct_d
            )
            arms.append((i, coeff, implementation_d))
            common_den = lcm(common_den, implementation_d)
            verified += 1
        records.append((c, arms))

    # The input probabilities have common denominator total**n. Both this and
    # common_den cancel in all output ratios; every comparison is integer-valued.
    rows = [(c, [(i, coeff * (common_den // d)) for i, coeff, d in arms])
            for c, arms in records]
    for w in grid:
        powers = [[mass**e for e in range(n + 1)] for mass in w]
        numerators = [0] * s
        for c, arms in rows:
            mono = prod(powers[j][v] for j, v in enumerate(c))
            for i, coeff in arms:
                numerators[i] += coeff * mono
        den = common_den * sum(w)**n
        success_num = sum(numerators)
        assert 0 < success_num <= den
        z_num = sum(v**k for v in w)
        assert all(num*z_num == success_num * mass**k
                   for num, mass in zip(numerators, w))
    return histograms, verified, len(grid)


def minimal_budget(k, m, w):
    """Evaluate the actual shared batch on n=km by all output multiplicities."""
    n = k*m
    powers = [Fraction(a, sum(w)) for a in w]
    allocations = list(counts(m, len(w)))
    # For a residual of size zero the envelope is the largest possible
    # number of ordered disjoint monochromatic subsets over all reinsertions.
    full_sequences = []
    for r in allocations:
        multiplicity = multinomial(r)
        per_word = prod(factorial(k*a) for a in r) // factorial(k)**m
        full_sequences.append(multiplicity * per_word)
    envelope = max(full_sequences)
    assert envelope == factorial(n) // factorial(k)**m
    returned = Fraction(0)
    for r in allocations:
        c = tuple(k*x for x in r)
        mono = prod(p**a for p, a in zip(powers, c))
        original = multinomial(c) * mono
        favorable = prod(factorial(a) for a in c) // factorial(k)**m
        rate_for_each_ordered_word = original * favorable / envelope
        assert rate_for_each_ordered_word == mono
        returned += multinomial(r) * rate_for_each_ordered_word
    z = sum(p**k for p in powers)
    assert returned == z**m
    return returned


def main():
    grid = canonical_laws()
    rows = []
    for k in range(2, 7):
        totals = [0, 0, 0]
        for n in sorted({k, k + 2, 2*k}):
            for s in range(1, 9):
                ret = single_batch(k, n, s, grid[s])
                totals = [a+b for a,b in zip(totals, ret)]
        rows.append(dict(k=k, histograms=totals[0],
                         heldout_coefficients=totals[1], rational_evaluations=totals[2]))
    joint = 0
    for p in [(1, 1), (2, 1), (5, 3, 1), (4, 3, 2, 1)]:
        for k in (2, 3, 4):
            for m in (1, 2, 3, 4, 6, 8):
                minimal_budget(k, m, p)
                joint += 1
    separation = []
    for m in (1, 2, 3, 4, 8, 16, 32):
        upper = min(Fraction(1), Fraction(factorial(2*m), 4**m))
        optimal = minimal_budget(2, m, (1, 1))
        separation.append(dict(m=m, n=2*m, union_bound=str(upper),
                               optimal_delivery=str(optimal)))
    assert 3**12 > 2**19
    assert Fraction(63, 100)**3 > Fraction(1, 4)
    assert sum(Fraction(4)**j/factorial(j) for j in range(8)) > Fraction(256,5)
    t = Fraction(27,32)
    assert sum(t**j/factorial(j) for j in range(4)) > Fraction(16,7)
    print(json.dumps(dict(
        integer_grid_denominator=12,
        primitive_positive_laws_by_support={str(s):len(v) for s,v in grid.items()},
        batches="n in unique {k,k+2,2k}, k=2,...,6, support=1,...,8",
        single_batch=rows,
        exact_joint_checks=joint,
        minimal_budget_binary=separation,
        constant_certificates="passed"
    ), indent=2))


if __name__ == "__main__":
    main()
