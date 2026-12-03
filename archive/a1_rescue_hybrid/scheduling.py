"""Exact stopped-clock costs, optimized whole-batch lower bounds, scale test."""

import argparse
from collections import Counter
from fractions import Fraction as F
import json
from math import isqrt
from pathlib import Path
import random

from check_hybrid import FiniteInstance
from hybrid import sample_streamed


def integral(n, shared):
    # With rates 1:2 and z=exp(-t/n), G(t)=z(1+z-z*z). Integrate its
    # integer power exactly. Signed coefficients are combined as rationals.
    coefficients = [1]
    for _ in range(shared):
        updated = [0] * (len(coefficients) + 2)
        for k, value in enumerate(coefficients):
            updated[k] += value
            updated[k + 1] += value
            updated[k + 2] -= value
        coefficients = updated
    return n * sum(F(value, shared + k) for k, value in enumerate(coefficients))


def sqrt_lower(x, digits=9):
    scale = 10**digits
    return F(isqrt(x.numerator * scale * scale // x.denominator), scale)


def batch_bound(n, shared, c):
    # Minimize sqrt(s)/(1-(1-s)^H). The positive stationary point is
    # unique beyond 1/(2H-1). Work over integer powers of exact fractions.
    low, high = F(1, 2 * shared - 1), F(1)
    for _ in range(42):
        middle = (low + high) / 2
        test = (1 - middle) ** (shared - 1) * (1 + (2 * shared - 1) * middle)
        if test > 1:
            low = middle
        else:
            high = middle
    # Use the more favorable endpoint of each factor to get a lower bound.
    denominator = 1 - (1 - high) ** shared
    value = 2 * n * sqrt_lower(2 * c * low) / denominator
    floor = F(value.numerator * 10**6 // value.denominator, 10**6)
    return floor, (low, high)


def exp_bounds(y):
    term = total = F(1)
    for k in range(1, 25):
        term *= y / k
        total += term
    return total, total + term * y / 25 / (1 - y / 26)


def general_batch_bound(n, h, theta, c):
    lower, upper = F(12564, 10000), F(12565, 10000)
    assert exp_bounds(lower)[1] < 1 + 2 * lower
    assert exp_bounds(upper)[0] > 1 + 2 * upper
    # At the interior optimum e**y=1+2*y and (1+2*y)/(2*sqrt(y))
    # increases for y>1/2. Use -n log(1-1/n) <= n/(n-1).
    i_squared_lower = (1 + 2 * lower) ** 2 / (4 * lower)
    real_target = F(h, h + theta)
    return real_target * 2 * n * sqrt_lower(2 * c * F(n - 1, n * h) * i_squared_lower)


def finite(t):
    n, h, theta, price = t**4, t * t, t * t, t * t
    shared = h + theta
    c = 1 + F(theta, n * n)
    stopped = 2 * price + c + (2 + 2 * c) * integral(n, shared)
    batch, interval = batch_bound(n, shared, c)
    general = general_batch_bound(n, h, theta, c)
    return {
        "t": t,
        "N": n,
        "h": h,
        "theta": theta,
        "score_price": price,
        "streamed_poisson_exact_cost": str(stopped),
        "whole_batch_lower_free_calibration": str(batch),
        "any_complete_batch_real_witness_lower_with_free_h_and_anchor": str(general),
        "general_batch_over_streamed_lower": str(general / stopped),
        "general_display": [round(float(z), 6) for z in (general, general / stopped)],
        "optimum_witness_probability_bracket": list(map(str, interval)),
        "guaranteed_ratio": str(batch / stopped),
        "display": [round(float(z), 6) for z in (stopped, batch, batch / stopped)],
    }


def scale_test():
    n, h, L = 8, 2, 24
    out = []
    for label in ("anchor", "reference", "private"):
        laws = []
        for theta in (h, 2 * h):
            factor = {"anchor": F(theta, n), "reference": F(1), "private": F(0)}[label]
            laws.append(Counter(2**j * factor for j in range(L)))
        tv = F(
            sum(abs(laws[0][s] - laws[1][s]) for s in laws[0].keys() | laws[1].keys()),
            2 * L,
        )
        assert tv == (F(1, L) if label == "anchor" else 0)
        out.append({"first_score_at": label, "between_worlds_tv": str(tv)})
    d = F(h * n * n, (n * n + h) * (n * n + 2 * h))
    return {
        "N": n,
        "h": h,
        "theta_pair": [h, 2 * h],
        "scales": "2**j, j=0,...,23",
        "first_reads": out,
        "raw_q_tv": str(d),
        "target_tv": "1/6",
        "mean_q_draws_lower_without_anchor_and_reference": str((F(1, 6) - F(1, L)) / d),
    }


def traces():
    rows = []
    for theta in (F(2), F(5, 2)):
        for poisson in (False, True):
            for seed in range(3):
                src = FiniteInstance(8, 2, theta, F(2), F(19, 5), seed)
                label = sample_streamed(
                    8,
                    "anchor",
                    src.p,
                    src.q,
                    src.score,
                    random.Random(20261202 + seed),
                    poisson_marks=poisson,
                )
                assert label == "anchor" or label in set(src.left) & set(src.right)
                assert src.calls["q_score"] == 2
                rows.append(
                    {
                        "theta": str(theta),
                        "poisson_marks": poisson,
                        "seed": seed,
                        "output": label,
                        "paid": dict(src.calls),
                    }
                )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    assert integral(1, 1) == F(7, 6)  # E[max(Exp(1),Exp(2))].
    finite_curves = [finite(t) for t in (4, 6, 8)]
    receipt = {
        "finite": finite_curves,
        "single_score": scale_test(),
        "execution": traces(),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as out:
        json.dump(receipt, out, indent=2)
        out.write("\n")
    print([(r["N"], r["display"]) for r in finite_curves])


if __name__ == "__main__":
    main()
