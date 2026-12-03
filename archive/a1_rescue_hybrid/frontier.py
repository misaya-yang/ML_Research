"""Finite, rational cost certificates; no model calls or random replay."""

import argparse
from fractions import Fraction as F
import json
from math import isqrt
from pathlib import Path
import random

from check_hybrid import FiniteInstance
from hybrid import sample_priced


def block_length(support, shared):
    # Smallest b with b*b*shared >= support*support, using integer arithmetic.
    b = isqrt(support * support // shared)
    return b if b * b * shared == support * support else b + 1


def certificate(t):
    n, h, theta, price = t**4, t**2, t**2, t**2
    augmented_size, shared = n + theta, h + theta
    b = block_length(augmented_size, shared)
    q_reference = 1 + F(theta, n * n)
    # In each block a common element appears on both sides with probability
    # at least 1/5. For integer theta the first candidate is always accepted.
    hybrid_upper = (
        2 * price + q_reference + 5 * b * F(n, augmented_size) * (2 + q_reference)
    )
    one_draw_tv = F(h * n * n, (n * n + h) * (n * n + 2 * h))
    pure_lower = 1 / (6 * one_draw_tv)
    # Grant the one-direction endpoint h, theta, its entire source support AND
    # a free sample from the opposite uniform background. It lands in the
    # intersection with probability h/n. Exclusion is allowed. Replacing
    # 1/binom(n,h) by 1 weakens the lower bound and avoids large factorials.
    mixture = F(h, h + theta)
    cold_reads_lower = max(0, mixture - F(h, n)) * (F(n + 1, h + 1) - 1)
    scored_lower = price * cold_reads_lower
    endpoint_lower = min(pure_lower, scored_lower)
    # The actual uniform permutation or reverse direction can only cost more
    # than the named-membership lower bound under the stated generous grant.
    return {
        "t": t,
        "N": n,
        "D": 4 * n,
        "h_verifier_only": h,
        "theta_verifier_only": theta,
        "score_price": price,
        "block_pairs_upper": b,
        "hybrid_cost_upper": str(hybrid_upper),
        "pure_sample_cost_lower": str(pure_lower),
        "one_direction_or_enumeration_cost_lower": str(scored_lower),
        "best_endpoint_over_hybrid_lower": str(endpoint_lower / hybrid_upper),
        "ratio_display": round(float(endpoint_lower / hybrid_upper), 6),
    }


def finite_blocks(t):
    """Bound E[first cross collision] using exact one-sided occupancy counts."""
    row = certificate(t)
    n, h, theta = row["N"], row["h_verifier_only"], row["theta_verifier_only"]
    m, common = n + theta, h + theta
    step = max(1, block_length(m, common) // 8)
    stop = step * 24
    # counts[k] is the number of length-i left sequences with k distinct
    # common labels. Conditional on that set, the right must avoid all k.
    counts = [1] + [0] * common
    survival = []
    grid = 10**9
    for i in range(stop + 1):
        if i % step == 0:
            numerator = sum(c * (m - k) ** i for k, c in enumerate(counts) if c)
            denominator = m ** (2 * i)
            upper = (grid * numerator + denominator - 1) // denominator
            survival.append(F(upper, grid))
        if i == stop:
            break
        for k in range(min(i + 1, common), 0, -1):
            counts[k] = counts[k] * (m - common + k) + counts[k - 1] * (common - k + 1)
        counts[0] *= m - common
    # Survival is decreasing within the grid window. Independent fresh
    # blocks at this cutoff upper bound the original unbroken-history cost.
    pairs = step * sum(survival[:-1]) / (1 - survival[-1])
    q_ref = 1 + F(theta, n * n)
    cost = 2 * row["score_price"] + q_ref + pairs * F(n, m) * (2 + q_ref)
    cheaper = min(
        F(row["pure_sample_cost_lower"]),
        F(row["one_direction_or_enumeration_cost_lower"]),
    )
    return {
        "t": t,
        "N": n,
        "h": h,
        "theta": theta,
        "price": row["score_price"],
        "step": step,
        "stop": stop,
        "survival_upper": list(map(str, survival)),
        "virtual_pairs_upper": str(pairs),
        "hybrid_cost_upper": str(cost),
        "endpoint_cost_lower": str(cheaper),
        "guaranteed_ratio": str(cheaper / cost),
        "display": [round(float(x), 6) for x in (cost, cheaper, cheaper / cost)],
    }


def check_schedule(n, h, theta):
    rows = []
    # Per-trial probability of returning each eligible label from a raw pair.
    raw_masses = [theta / (2 * (n * n + theta))] + [1 / (2 * (n * n + theta))] * h
    target = [theta / (theta + h)] + [1 / (theta + h)] * h
    for price in (1, 2, 128):
        warm_pairs = price // 2
        raw_success = sum(raw_masses)
        fallback = (1 - raw_success) ** warm_pairs
        law = [
            (1 - fallback) * mass / raw_success + fallback * after
            for mass, after in zip(raw_masses, target)
        ]
        assert law == target
        smokes = []
        for seed in range(5):
            instance = FiniteInstance(n, h, theta, F(2), F(3, 7), seed)
            label = sample_priced(
                n,
                "anchor",
                price,
                instance.p,
                instance.q,
                instance.score,
                random.Random(3000 + seed),
            )
            assert label == "anchor" or label in set(instance.left) & set(
                instance.right
            )
            smokes.append({"seed": seed, "label": label, "paid": dict(instance.calls)})
        rows.append(
            {
                "price": price,
                "warm_pairs": warm_pairs,
                "fallback_probability": str(fallback),
                "exact_law": list(map(str, law)),
                "execution_smokes": smokes,
            }
        )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    data = [certificate(t) for t in (4, 8, 16, 32, 64, 128)]
    assert all(
        F(row["best_endpoint_over_hybrid_lower"]) > 1 for row in data if row["t"] >= 32
    )
    n, h, theta = 8, 2, 2
    naive_anchor, true_anchor = F(theta, n * n + theta), F(theta, h + theta)
    assert (naive_anchor, true_anchor) == (F(1, 33), F(1, 2))
    receipt = {
        "price_unit": "one independent raw sample; named scores cost lambda once per source-label key",
        "type": "rational expectation bounds for a cold start; no large arrays, empirical replay or wall-clock measurements",
        "family": data,
        "small_finite_occupancy_certificates": [finite_blocks(t) for t in (4, 6, 8)],
        "wrong_coarse_then_retry": {
            "N": n,
            "h": h,
            "theta": theta,
            "coarse_anchor": str(naive_anchor),
            "target_anchor": str(true_anchor),
            "background_local_overlap": str(F(h, n * n)),
        },
        "private_h_price_schedule": check_schedule(n, h, F(theta)),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as file:
        json.dump(receipt, file, indent=2)
        file.write("\n")
    for row in data:
        print(row["t"], row["N"], row["ratio_display"])


if __name__ == "__main__":
    main()
