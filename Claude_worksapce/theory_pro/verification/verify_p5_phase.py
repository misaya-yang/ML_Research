"""Checks both directions of the two-tier phase and bounds on general spectra."""

from itertools import product
import random

import mpmath as mp


mp.mp.dps = 72
LOG2 = mp.log(2)


def normalized_scale(order, log_tail):
    """Return m*F_order from log(sum_tail(p_i/m)^order)."""
    if log_tail >= 0:
        return order / mp.expm1(mp.log1p(mp.exp(log_tail)) / order)
    return max(order, order**2 / (1 - log_tail))


def phase_table():
    print("Exact two-tier mass ratios with d=1/2 and h=2^k (k divisible by 4)")
    print("k      theta    Fa/(Fh+dR)      KL bound/(Fh+dR)   adaptive bound/scale")
    d = mp.mpf(1) / 2
    for exponent, theta in product((8, 32, 1024, 16384), (0, mp.mpf(1) / 4, d)):
        h = mp.mpf(2) ** exponent
        logh = exponent * LOG2
        a = h - d
        logS_h = -theta * logh
        logS_a = (d - theta) * logh
        D = mp.log1p(mp.exp(logS_a))
        mR = (1 + mp.exp(logS_a + logh)) / (1 + mp.exp(logS_a))
        integer = normalized_scale(h, logS_h)
        fractional = normalized_scale(a, logS_a)
        ratio = fractional / (integer + d * mR)
        lower_ratio = LOG2 / 12 * ratio
        # The derived all-instance universal sampler upper, normalized by
        # h²/[m(1+(d−theta)log h)].
        normalized_adaptive = 5400 * (1 + (d - theta) * logh) / D
        print(f"{exponent:<6} {mp.nstr(theta, 3):8} {mp.nstr(ratio, 10):16} "
              f"{mp.nstr(lower_ratio, 10):19} {mp.nstr(normalized_adaptive, 8)}")
        assert mp.mpf(".1") <= fractional * D / h**2 <= 1
        assert ((1 + theta * logh) / (1 + (d - theta) * logh) / 6
                <= ratio <= 6 * (1 + theta * logh) / (1 + (d - theta) * logh))
    print()


def logsum(values):
    maximum = max(values)
    return maximum + mp.log(mp.fsum(mp.exp(x - maximum) for x in values))


def check_weighted_spectra():
    rng = random.Random(34701)
    orders = (2, 3, 5, 12, 32, 125)
    distances = tuple(mp.mpf(x) for x in (".00001", ".125", ".5", ".99"))
    count = 0
    ratios = [mp.mpf(0)] * 4
    for h, d in product(orders, distances):
        a = h - d
        for _ in range(25):
            # Log-counts are logs of integer multiplicities. Each tier has
            # equal masses, including one separate top atom.
            tiers = []
            for _ in range(rng.randrange(1, 7)):
                spread = mp.mpf(10) ** rng.uniform(-1.4, 1.65)
                crossover = h + rng.uniform(-2.0, 2.0)
                number = max(1, int(mp.floor(mp.exp(spread * crossover))))
                tiers.append((mp.log(number), spread))

            def tail(t):
                return logsum([logcount - t * spread for logcount, spread in tiers])

            Sh, Sa, Sb = tail(h), tail(a), tail(a - 1)
            Dh, Da, Db = (mp.log1p(mp.exp(x)) for x in (Sh, Sa, Sb))
            rho = mp.exp(Db - Da)
            L = 1 + d * mp.log(h)
            ih, ra = normalized_scale(h, Sh), normalized_scale(a, Sa)
            v = [((ra + d * rho) / ((ih + d * rho) * L)),
                 ((ih + d * rho) / ((ra + d * rho) * L)),
                 (h * mp.exp(-Dh / h) / (ra + d * rho)),
                 (Da - Dh - d * mp.log(rho))]
            assert v[0] <= 5
            assert v[1] <= 137
            assert v[2] <= 4
            assert v[3] <= mp.mpf("1e-66")
            ratios = [max(x, y) for x, y in zip(ratios, v)]
            count += 1
    print(f"General finite grouped spectra: {count} cases.")
    print("Max (Fa+dR)/[(Fh+dR)L]", mp.nstr(ratios[0], 9), "proved <= 5")
    print("Max (Fh+dR)/[(Fa+dR)L]", mp.nstr(ratios[1], 9), "proved <= 137")
    print("Max (h/||p||h)/(Fa+dR)", mp.nstr(ratios[2], 9), "proved <= 4")
    print("Max positive log-convexity residual", mp.nstr(ratios[3], 5))


if __name__ == "__main__":
    phase_table()
    check_weighted_spectra()
