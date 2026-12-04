"""Exact checks for the budget polytope and its closed-form short-slack face."""
from collections import Counter, defaultdict
from fractions import Fraction
from functools import cache
from itertools import product
from math import comb, factorial, prod


@cache
def partitions(n, cap):
    if n == 0:
        return [()]
    return [(v,) + tail for v in range(min(n, cap), 0, -1)
            for tail in partitions(n - v, v)]


def shape(v):
    return tuple(sorted((x for x in v if x), reverse=True))


def multinomial(v):
    return factorial(sum(v)) // prod(factorial(x) for x in v)


def targets(c, k, m):
    if not c:
        if m == 0:
            yield ()
        return
    for t in range(min(c[0] // k, m) + 1):
        for tail in targets(c[1:], k, m - t):
            yield (t,) + tail


def rows(k, m, n):
    for c in partitions(n, n):
        weights = Counter()
        for t in targets(c, k, m):
            residual = shape([x - k * y for x, y in zip(c, t)])
            weights[residual] += multinomial(t)
        if weights:
            yield weights, multinomial(c)


def short_coefficient(r, k, m, n):
    largest = max(r, default=0)
    return Fraction(factorial(n) * factorial(largest),
                    factorial(k*m + largest) * prod(factorial(v) for v in r))


def check_all_short_faces():
    cases = constraints = 0
    for k in range(2, 7):
        for m in range(1, 5):
            for slack in range(k):
                n = k*m + slack
                if n > 18:
                    continue
                sharp = {}
                for weights, rhs in rows(k, m, n):
                    assert len(weights) == 1
                    (r, count), = weights.items()
                    cap = Fraction(rhs, count)
                    sharp[r] = min(cap, sharp.get(r, cap))
                    constraints += 1
                assert sharp == {r: short_coefficient(r, k, m, n)
                                 for r in partitions(slack, slack)}
                cases += 1
    return cases, constraints


def ordered_check(p, k, m, n, coeff):
    labels = tuple(range(len(p)))
    words = list(product(labels, repeat=m))
    counts = {word: tuple(word.count(i) for i in labels) for word in words}
    out = defaultdict(Fraction)
    # Enumerate every ordered input string, with independent internal decision masses.
    for seq in product(labels, repeat=n):
        c = tuple(seq.count(i) for i in labels)
        likelihood = prod(p[i] for i in seq)
        total = Fraction()
        for word in words:
            r = tuple(x-k*y for x,y in zip(c, counts[word]))
            if min(r) < 0:
                continue
            weight = Fraction(coeff.get(shape(r), 0), multinomial(c))
            total += weight
            out[word] += likelihood * weight
        assert total <= 1
    delivered = sum(out.values())
    zk = sum(x**k for x in p)
    for word in words:
        assert out[word] == delivered * prod(p[i]**k/zk for i in word)
    return delivered


def short_formula(p, k, m, n):
    slack = n-k*m
    average = Fraction()
    for seq in product(range(len(p)), repeat=slack):
        rmax = max(Counter(seq).values(), default=0)
        average += prod(p[i] for i in seq)/comb(k*m+rmax, rmax)
    return sum(x**k for x in p)**m * comb(n,slack) * average


def main():
    cases, constraints = check_all_short_faces()
    print(f"Short slack: {cases} full polytopes; {constraints} exact nonempty rows.")
    p = (Fraction(1,2), Fraction(1,3), Fraction(1,6))
    for k,m,n in [(2,1,3),(2,2,5),(3,1,5),(4,1,5)]:
        coeff = {r: short_coefficient(r,k,m,n) for r in partitions(n-k*m,n-k*m)}
        delivery = ordered_check(p,k,m,n,coeff)
        assert delivery == short_formula(p,k,m,n)
        print(f"Ordered inputs: k={k} M={m} n={n} delivery={delivery}")
    u = (Fraction(1,3),)*3
    for a, expected in [(0,196),(1,195)]:
        coeff = dict(zip(partitions(5,5), (a,7,21-a,42,98,0,0)))
        for weights, rhs in rows(2,1,7):
            assert sum(coeff[r]*v for r,v in weights.items()) <= rhs
        value = ordered_check(u,2,1,7,coeff)
        assert value == Fraction(expected,243)
        assert ordered_check((Fraction(1),),2,1,7,coeff) == a
        print(f"Seven-draw frontier: point mass={a}, uniform-three={value}.")
    print("All rational checks passed.")


if __name__ == "__main__":
    main()
