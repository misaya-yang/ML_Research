"""Independent finite checks for the two-rate batch and scale calculations."""

from functools import lru_cache
from math import factorial, prod

import mpmath as mp


mp.mp.dps = 70


def histograms(n, cells):
    if cells == 1:
        yield (n,)
        return
    for first in range(n + 1):
        for rest in histograms(n - first, cells - 1):
            yield (first,) + rest


def falling(x, j):
    return 0 if x < j else factorial(x) // factorial(x - j)


def histogram_mass(counts, probabilities):
    coefficient = factorial(sum(counts)) // prod(factorial(x) for x in counts)
    return coefficient * mp.fprod(p**x for x, p in zip(counts, probabilities))


def check_batch(h, n, d, probabilities, rates):
    k = h - 1
    a = h - d
    gamma = 1 / mp.gamma(d)
    weights_first = [c ** (-d) for c in rates]
    weights_second = [gamma * c ** (1 - d) for c in rates]
    cells = len(rates)
    virtual = cells - 1
    additions = list(histograms(h, cells))
    envelope_checks = 0

    def total_weight(counts):
        return sum(w * falling(x, h) for w, x in zip(weights_first, counts)) + (
            n - k
        ) * sum(w * falling(x, k) for w, x in zip(weights_second, counts))

    @lru_cache(None)
    def envelope(residual):
        nonlocal envelope_checks
        all_weights = []
        concentrated_weights = []
        for added in additions:
            full = tuple(x + y for x, y in zip(residual, added))
            weight = total_weight(full)
            all_weights.append(weight)
            if h in added:
                concentrated_weights.append(weight)
        assert mp.almosteq(max(all_weights), max(concentrated_weights))
        envelope_checks += 1
        return max(all_weights)

    first_coins = [(1 + p / c) ** (-d) for p, c in zip(probabilities, rates)]
    second_coins = []
    for p, c in zip(probabilities, rates):
        w = p / c
        second_coins.append(w * mp.gamma(d) * (w ** (-d) - (1 + w) ** (-d)))

    actual = [mp.mpf(0)] * virtual
    full_histograms = 0
    for positive_counts in histograms(n, virtual):
        counts = positive_counts + (0,)
        probability = histogram_mass(positive_counts, probabilities)
        full_histograms += 1
        for i in range(virtual):
            if counts[i] >= h:
                residual = list(counts)
                residual[i] -= h
                actual[i] += (
                    probability
                    * falling(counts[i], h)
                    * weights_first[i]
                    * first_coins[i]
                    / envelope(tuple(residual))
                )
            if counts[i] >= k:
                for last in range(virtual):
                    choices = counts[last] - k * (i == last)
                    if choices == 0:
                        continue
                    residual = list(counts)
                    residual[i] -= k
                    residual[last] -= 1
                    actual[i] += (
                        probability
                        * falling(counts[i], k)
                        * choices
                        * weights_second[i]
                        * second_coins[i]
                        / envelope(tuple(residual))
                    )

    expected_inverse = sum(
        histogram_mass(hist, probabilities) / envelope(hist + (0,))
        for hist in histograms(n - h, virtual)
    )
    predicted = [falling(n, h) * expected_inverse * p**a for p in probabilities]
    error = max(abs(x - y) for x, y in zip(actual, predicted))
    assert error < mp.mpf("1e-60")
    assert 0 < sum(actual) <= 1
    return error, full_histograms, envelope_checks, len(actual)


def main():
    aggregate = dict(cases=0, histograms=0, envelopes=0, coordinates=0)
    worst = mp.mpf(0)
    for h in (2, 3, 4):
        for n in (h, h + 3):
            for d in (mp.mpf(1) / 7, mp.mpf(1) / 2, mp.mpf(6) / 7):
                for p, rates in (
                    ([mp.mpf(1) / 2, mp.mpf(1) / 3, mp.mpf(1) / 6],
                     [mp.mpf(1) / 2, mp.mpf(1) / 5, mp.mpf(1) / 5, mp.mpf(1) / 5]),
                    ([mp.mpf(3) / 5, mp.mpf(1) / 5, mp.mpf(1) / 5],
                     [mp.mpf(1) / 5, mp.mpf(3) / 5, mp.mpf(1) / 5, mp.mpf(1) / 5]),
                ):
                    err, full, denoms, coords = check_batch(h, n, d, p, rates)
                    aggregate["cases"] += 1
                    aggregate["histograms"] += full
                    aggregate["envelopes"] += denoms
                    aggregate["coordinates"] += coords
                    worst = max(worst, err)
    print("Independent full-histogram enumeration", aggregate)
    print("Maximum absolute single-attempt coordinate error", mp.nstr(worst, 5))
    print("The second rate assignment deliberately designates a smaller atom.")
    print()
    print("h               d                 mFh/(h²/D)      (Fh+dR)/proved upper")
    for label, h in [
        ("32", mp.mpf(32)), ("1000", mp.mpf(1000)),
        ("10^6", mp.mpf(10) ** 6), ("2^1000", mp.mpf(2) ** 1000),
        ("2^16384", mp.mpf(2) ** 16384), ("2^100000", mp.mpf(2) ** 100000)
    ]:
        for d in (mp.mpf(1) / 2, 1 / mp.sqrt(mp.log(h))):
            D = mp.log1p(h**d)
            mFh = h / mp.expm1(mp.log(2) / h)
            mR = (1 + h ** (1 + d)) / (1 + h**d)
            gamma = 1 / mp.gamma(d)
            # Each ceiling increases a scaled sample count by at most m <= 1.
            scaled_upper = 4 * (1 + gamma) * (10 * h + 2 + 12 * h**2 / D)
            normalized = mFh * D / h**2
            certified_separation = (mFh + d * mR) / scaled_upper
            print(f"{label:15} {mp.nstr(d, 7):16}  {mp.nstr(normalized, 9):16}  "
                  f"{mp.nstr(certified_separation, 9)}")
            assert scaled_upper <= 345 * h**2 / D
            assert normalized >= (1 + d * mp.log(h)) / 4
    print()
    print("Checks compare the exact-law algebra and analytic bounds, "
          "without sampling the unknown optimum.")


if __name__ == "__main__":
    main()
