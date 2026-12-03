"""Rational cost enclosures for finite promises, full-clock controls and endpoints."""

import argparse
from fractions import Fraction as F
from math import comb
from pathlib import Path
import json
import random

from promise_clock import sample, sqrt_bracket
from check_hybrid import FiniteInstance


def expected_at_cutoff(n, h, v):
    a, b = F(2), 1 + F(2, n * n)
    w = 1 - v
    if w == 0:
        return F(0), F(0)
    q = (a - b) ** 2 / (4 * a * b)

    def terms(last):
        coefficient, total = F(1), F(0)
        for j in range(last + 1):
            integral = sum(
                F((-1) ** k * comb(h - 1, k), 2 * (j + k) + 1) * w ** (j + k)
                for k in range(h)
            )
            assert integral > 0
            total += coefficient * q**j * integral
            coefficient *= F(1 - 2 * j, 2 * (j + 1))
        return total

    base = (a + b) * (1 - v**h) / (2 * h)
    lo, hi = sqrt_bracket(a * b * w, 64)
    return n * (base + 2 * lo * terms(10)), n * (base + 2 * hi * terms(11))


def cost(n, h, distribution, price=F(1)):
    calibration = 2 * price + 1 + F(2, n * n)
    bounds = [calibration, calibration]
    for weight, value in distribution:
        for i, v in enumerate(expected_at_cutoff(n, h, F(value))):
            bounds[i] += weight * v
    return bounds


def compact(bounds):
    scale = 10**7
    return [
        str(F((bounds[0] * scale).__floor__(), scale)),
        str(F((bounds[1] * scale).__ceil__(), scale)),
    ]


def fixed_ratio_cost(n, h, c):
    """Isolate all positive critical points of the universal Beta clock's fixed pace."""
    import sympy as s

    r = s.symbols("r")
    shared = h + 2
    shape = sum(
        s.binomial(shared, j)
        * s.factorial(j)
        / s.prod(shared - j + r * j + i for i in range(j + 1))
        for j in range(shared + 1)
    )
    a = s.Rational(2)
    b = s.Rational(c.numerator, c.denominator)
    cost_func = s.cancel(2 + b + n * (a + b * r) * shape)
    nz = s.Poly(s.diff(cost_func, r).as_numer_denom()[0], r).sqf_part()
    roots = [
        (F(int(left.p), int(left.q)), F(int(right.p), int(right.q)))
        for (left, right), _ in nz.intervals(eps=s.Rational(1, 10**11))
        if right > 0
    ]
    assert roots and all(left > 0 for left, right in roots)

    def integral(rate):
        from math import factorial, prod

        return sum(
            F(comb(shared, j) * factorial(j))
            / prod(shared - j + rate * j + i for i in range(j + 1))
            for j in range(shared + 1)
        )

    lower = min(2 + c + n * (2 + c * left) * integral(right) for left, right in roots)
    upper = min(2 + c + n * (2 + c * right) * integral(left) for left, right in roots)
    return {
        "cost": compact((lower, upper)),
        "positive_critical_rate_brackets": [list(map(str, x)) for x in roots],
    }


def row(n, h):
    c = 1 + F(2, n * n)
    priced = cost(n, h, [(F(1, 3), 1), (F(2, 3), F(1, 2))])
    any_three = cost(n, h, [(F(1, 18), 0), (F(25, 36), F(3, 5)), (F(1, 4), 1)])
    # The universal continuous clock integrates the same cost for h+theta.
    beta = cost(n, h + 2, [(F(1), 0)])
    know = cost(n, h, [(F(h, h + 2), 0), (F(2, h + 2), 1)])
    assert any_three[0] > priced[1] > know[0] and beta[0] > any_three[1]
    lower_source_reads = max(0, F(h, h + 2) - F(h, n)) * (
        F(n + 1, h + 1) - F(1, comb(n, h))
    )
    # Compare theta=2 at h=1 to theta=1; at h=2 the partner is theta=4.
    pure_lower = F((n * n + h) * (n * n + 2 * h), 6 * h * n * n)
    upper_ex_setup = priced[1] - 2
    allowed = (
        (upper_ex_setup / (lower_source_reads - 2), (pure_lower - upper_ex_setup) / 2)
        if lower_source_reads > 2
        else None
    )
    if allowed is not None and allowed[1] <= max(F(1), allowed[0]):
        allowed = None
    paid_dir_upper = 2 + c + F(2 * n, h + 2) + F(h, h + 2) + F(n - h, h + 3)
    assert paid_dir_upper < priced[0]
    shared = h + 2
    score_visits = F(h, shared) + F(n - h, shared + 1)
    left_cost = paid_dir_upper - F(h, n * shared)
    # The q-background used for calibration is independent of the recovered
    # weight. It serves as the first proposal whenever a background is needed.
    right_cost = 2 + c + c * F(n, shared) - c * F(n, n + 2) + score_visits
    # Random-permutation scan on D names plus the two virtual names. Read
    # q first so the calibration reference also saves a probe on q-only names.
    enum_cost = 2 + c + F(h, shared) + F(4 * n - h, shared + 1) + score_visits
    enum_cost -= F(h, n * shared) + F(n - h, n * (shared + 1))
    return {
        "N": n,
        "h": h,
        "theta": 2,
        "price": 1,
        "two_moment_optimal_clock": compact(priced),
        "three_moment_baseline_lower_and_achievable_bounds": compact(any_three),
        "continuous_universal_clock_best_variable_pace": compact(beta),
        "continuous_clock_best_constant_pace": fixed_ratio_cost(n, h, c),
        "three_moment_lower_over_new": float(any_three[0] / priced[1]),
        "continuous_over_new": float(beta[0] / priced[1]),
        "known_h_clock_also_pays_calibration": compact(know),
        "calibrated_direction_guaranteed_upper_at_price_one": str(paid_dir_upper),
        "calibrated_p_background_cached_cost_at_price_one": str(left_cost),
        "calibrated_q_background_with_reference_reused_cost_at_price_one": str(
            right_cost
        ),
        "named_permutation_early_enumeration_with_cached_reference_cost_at_price_one": str(
            enum_cost
        ),
        "three_moment_lower_even_with_first_raw_reference_credit": compact(
            (any_three[0] - c, any_three[1] - c)
        ),
        "pure_pair_mean_draws": str(F(4 * (n * n + 2), h + 2)),
        "full_enumeration_known_universe_safe_max_reads": 8 * n + 2,
        "pure_sample_information_lower": str(pure_lower),
        "one_direction_free_reference_reads_lower": str(lower_source_reads),
        "price_interval_beating_both_lower_bounds_strict": list(map(float, allowed))
        if allowed
        else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    for j in (1, 2):
        assert F(1, 3) + F(2, 3) * F(1, 2) ** j == F(2, 2 + j)
    for j in (1, 2, 3):
        assert F(1, 4) + F(25, 36) * F(3, 5) ** j == F(2, 2 + j)
    data = [row(n, h) for n in (8, 32, 128) for h in (1, 2)]
    traces = []
    for h in (1, 2):
        for seed in range(4):
            results = []
            for scale in (F(7, 13), F(33, 7)):
                src = FiniteInstance(8, h, F(2), F(3), scale, seed)
                label = sample(
                    8, "anchor", src.p, src.q, src.score, random.Random(8211 + seed)
                )
                assert label == "anchor" or label in set(src.left) & set(src.right)
                assert src.calls["q_score"] == 2
                results.append((label, dict(src.calls)))
            assert results[0] == results[1]
            traces.append({"h": h, "seed": seed, "label": label, "paid": results[0][1]})
    with path.open("x") as f:
        json.dump(
            {
                "rounding": "displayed cost intervals are outward rational bounds",
                "rows": data,
                "scale_and_schedule_traces": traces,
            },
            f,
            indent=2,
        )
        f.write("\n")
    for r in data:
        print(
            r["N"],
            r["h"],
            r["two_moment_optimal_clock"],
            r["three_moment_lower_over_new"],
            r["price_interval_beating_both_lower_bounds_strict"],
        )


if __name__ == "__main__":
    main()
