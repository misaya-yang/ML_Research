"""Verify the new gray-tail bound's finite batch algebra and critical sequence."""

from itertools import product
from math import ceil, e, factorial, gamma, prod

import mpmath as mp


def histograms(size, cells):
    if cells == 1:
        yield (size,)
        return
    for first in range(size + 1):
        for rest in histograms(size - first, cells - 1):
            yield (first,) + rest


def falling(n, j):
    return factorial(n) // factorial(n - j) if n >= j else 0


def finite_batches():
    total_histograms = 0
    cases = 0
    worst_envelope = 0
    for h, d, r, N in product((2, 3, 4), (.2, .5, .8), (16, 40), (1, 2)):
        m = r / (r + N)
        u = m / r
        p = [m] + [u] * N
        M, U = .9 * m, .94 * u
        n = h + ceil(4 * h * (M / U) ** (d / h) / M)
        assert n - h >= 3 * h * r ** (d / h) / m
        a, k = h - d, h - 1
        Z = sum(z**a for z in p)
        R = sum(z ** (a - 1) for z in p) / Z
        g = 1 / gamma(d)
        for designated in (0, 1):
            c = [U] * (len(p) + 1)
            c[designated] = M
            first = [z ** (-d) for z in c]
            second = [g * z ** (1 - d) for z in c]
            mean_envelope, inverse = 0.0, 0.0
            for counts in histograms(n - h, len(p)):
                prob = factorial(n - h) // prod(factorial(x) for x in counts)
                prob *= prod(z**x for z, x in zip(p, counts))
                qualified = counts + (0,)
                def weight(i, occurrences):
                    return (first[i] * falling(occurrences, h)
                            + (n - k) * second[i] * falling(occurrences, k))
                base = sum(weight(i, x) for i, x in enumerate(qualified))
                envelope = base + max(weight(i, x + h) - weight(i, x)
                                      for i, x in enumerate(qualified))
                mean_envelope += prob * envelope
                inverse += prob / envelope
                total_histograms += 1
            J = falling(n, h) * inverse
            cost = J * sum(first[i] * z**h * (1 - (1 + z / c[i]) ** (-d)) / z
                           + second[i] * z ** (h - 2) for i, z in enumerate(p))
            assert J * Z <= 1 + 1e-12
            assert cost <= (2 + e) * d * R + (6 / m if designated else 0)
            if designated == 0:
                bound = 8 / 7 * (1 + 2**h) * (1 + g) * falling(n, h) * Z
                worst_envelope = max(worst_envelope, mean_envelope / bound)
                assert mean_envelope <= bound
                assert J * Z >= 7 / (8 * (1 + 2**h) * (1 + g))
            cases += 1
    print(f"Checked {cases} good/wrong assignments, {total_histograms} residual histograms.")
    print(f"Largest observed correct-class E[D]/analytic upper {worst_envelope:.9f}")


def gray_sequence():
    mp.mp.dps = 60
    print("d        upper r^(d/3)/(dmR)   lower gray q_(a-1)    lower d log[1/(M_old u)]")
    for value in (".125", ".0625", ".03125", ".015625", ".0078125"):
        d = mp.mpf(value)
        v, a = 2 + d / 2, 3 - d
        lt = -1 / d**2
        t = mp.exp(lt)
        eps = mp.log1p(mp.exp(v * lt))  # bounds log(ceil(t^-v)/t^-v)
        def tail(j, delta):
            return mp.exp((v * (j - 1) - j) * lt + j * mp.log1p(-t)
                          + (1 - j) * delta)
        logr_lo = (1 - v) * lt - mp.log1p(-t)
        numerator_upper = mp.exp(d * (logr_lo + eps) / 3)
        Rlower = (1 + tail(a - 1, eps)) / (1 + tail(a, 0))
        ratio_upper = numerator_upper / (d * Rlower)
        gray_lower = tail(a - 1, eps) / (1 + tail(a - 1, eps))
        penalty_lower = d * (logr_lo - mp.log1p(tail(2, 0)))
        print(f"{value:8} {mp.nstr(ratio_upper, 10):23} {mp.nstr(gray_lower, 11):22} "
              f"{mp.nstr(penalty_lower, 11)}")
        assert tail(3, 0) < 1 and penalty_lower > 1
    assert ratio_upper < mp.mpf("1e-6")
    print("Bounds include the integer ceiling in the support size.")


if __name__ == "__main__":
    finite_batches()
    gray_sequence()
