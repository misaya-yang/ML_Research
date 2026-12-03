"""Enumerate a likelihood ratio and audit the finite no-overlap clock bills."""

import argparse
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
import json
from math import erfc, exp, isqrt, pi, sqrt
from pathlib import Path


def likelihood_check():
    supports = [set(x) for x in combinations(range(12), 3)]
    total, compatible = Counter(), Counter()
    for p in supports:
        for q in supports:
            h = len(p & q)
            total[h] += 1
            if 0 in p - q and 1 in q - p and 2 not in p | q and 3 in p and 4 in q:
                compatible[h] += 1
    ratios = [F(compatible[h], total[h]) for h in (0, 1)]
    assert ratios[1] / ratios[0] == F(2, 3) ** 2 * F(7, 6) * F(3, 4) == F(7, 18)
    return {
        "universe": 12,
        "support_size": 3,
        "overlaps": [0, 1],
        "eligible": [compatible[h] for h in (0, 1)],
        "total": [total[h] for h in (0, 1)],
        "likelihood_ratio": str(ratios[1] / ratios[0]),
    }


def bracket(value):
    scale = 10**9
    lower = value.numerator * scale // value.denominator
    return [str(F(lower, scale)), str(F(lower + 1, scale))]


def zero_overlap(t):
    n, theta, price = t**4, t * t, t * t
    c = 1 + F(theta, n * n)
    squared_scale = 8 * c * n * n / theta
    m = isqrt(squared_scale.numerator // squared_scale.denominator)
    u = F(m - 1, m)

    def geometric_pgf(average):
        return u / (average - (average - 1) * u)

    # At h=0 the stopping clock is independent of all real sample streams.
    # The conditional raw bill has a compound-Poisson PGF exp(-rate*time).
    rate = 1 - geometric_pgf(F(2)) + 2 * (1 - geometric_pgf(c))
    coeff = [1]
    for _ in range(theta):
        updated = [0] * (len(coeff) + 2)
        for j, a in enumerate(coeff):
            updated[j] += a
            updated[j + 1] += a
            updated[j + 2] -= a
        coeff = updated
    survival_transform = n * sum(
        a / (theta + j + n * rate) for j, a in enumerate(coeff)
    )
    time_transform = 1 - rate * survival_transform
    bill_transform = u ** (2 * price) * geometric_pgf(c) * time_transform
    assert 0 < bill_transform < 1
    return {
        "t": t,
        "N": n,
        "theta": theta,
        "h": 0,
        "price": price,
        "m_floor_of_normalization": m,
        "bill_pgf_argument": str(u),
        "expected_u_to_billed_cost_rational_bracket": bracket(bill_transform),
        "expected_u_to_billed_cost_display": round(float(bill_transform), 8),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    rows = [zero_overlap(t) for t in (2, 4, 8, 16)]
    predicted = 1 - sqrt(pi) / 2 * exp(1 / 4) * erfc(1 / 2)
    receipt = {
        "likelihood": likelihood_check(),
        "finite_zero_overlap_clock": rows,
        "asymptotic_bill_transform_predicted": predicted,
        "type": "Analytic oracle-bill readout; no empirical runs or fitted parameters.",
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as file:
        json.dump(receipt, file, indent=2)
        file.write("\n")
    print(
        receipt["likelihood"],
        [r["expected_u_to_billed_cost_display"] for r in rows],
        predicted,
    )
