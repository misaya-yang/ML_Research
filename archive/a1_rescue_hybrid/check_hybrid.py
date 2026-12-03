"""Audit exact terminal laws, charge both oracles, and price stronger controls."""

import argparse
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
import json
from math import ceil, comb, log, sqrt
from pathlib import Path
import random

from hybrid import sample


def common_law(m, h):
    """Exact, named-label dynamic program; m uniform elements per virtual source."""

    @lru_cache(None)
    def recur(left, right):
        probabilities = [F(0)] * h
        time, stay = F(1), F(0)
        # -1 denotes a source-private draw. The two private remainders are disjoint.
        choices = [(-1, m - h)] + [(j, 1) for j in range(h)]
        for (u, a), (v, b) in product(choices, repeat=2):
            if not a * b:
                continue
            prob = F(a * b, m * m)
            next_left = left | (1 << u) if u >= 0 else left
            next_right = right | (1 << v) if v >= 0 else right
            hits = next_left & next_right
            if hits:
                for j in range(h):
                    if hits & (1 << j):
                        probabilities[j] += prob / hits.bit_count()
            elif (next_left, next_right) == (left, right):
                stay += prob
            else:
                child_time, child_prob = recur(next_left, next_right)
                time += prob * child_time
                for j, mass in enumerate(child_prob):
                    probabilities[j] += prob * mass
        assert stay < 1
        return time / (1 - stay), tuple(x / (1 - stay) for x in probabilities)

    pairs, masses = recur(0, 0)
    assert sum(masses) == 1 and all(x == F(1, h) for x in masses)
    return pairs, masses, recur.cache_info().currsize


def two_directions(n, h, theta):
    """Directed rejection with known anchor/envelope, cache, and cheap pre-squeeze."""
    denom = h + theta
    # The first time a gated background label is queried competes with success
    # on any other label. A shared label terminates immediately; a private one
    # may recur from cache. The known anchor never incurs a read in this control.
    scores = h / denom + (n - h) / (denom + 1)
    return {
        "p_to_q_samples": str(2 * n / denom),
        "q_to_p_samples": str((n * n + theta) / denom),
        "cached_background_scores_either_direction": str(scores),
    }


def audit(n, h, theta):
    copies = ceil(theta)
    M = n + copies
    H = h + copies
    pairs, masses, states = common_law(M, H)
    acceptance = F(h + theta, H)
    raw = [x / acceptance for x in masses[:h]]
    anchor = sum(masses[h:]) * theta / copies / acceptance if copies else F(0)
    assert all(x == 1 / (h + theta) for x in raw) and anchor == theta / (h + theta)
    q_background = F(n * n, n * n + theta)
    calibration_samples = 1 / q_background if copies else F(0)
    score_calls = 2 if copies else 1
    real_rate = F(n, M)
    p_samples = 2 * pairs * real_rate / acceptance
    q_samples = calibration_samples + pairs * real_rate / q_background / acceptance
    # Grant h, theta and one entire background support to the strong conditional
    # membership/enumeration comparison. The final remaining positive can be inferred.
    search = F(n + 1, h + 1) - F(1, comb(n, h))
    real_mass = h / (h + theta)
    efficient_membership_score_lower = real_mass * search
    direct = two_directions(n, h, theta)
    poisson = None
    if theta:
        s = 1 / (1 + theta)
        per_attempt = F(1, 2) * (1 - s) ** h * (1 + h / theta)
        # Floating point is used only to report expected runtime of the independent
        # Poisson construction. Its exact output proof uses the rational s and odds.
        mean_bg = -n * log(1 - sqrt(float(s)))
        poisson = {
            "s": str(s),
            "attempt_return": str(per_attempt),
            "exact_output_anchor": str(F(1, 2) * (1 - s) ** h / per_attempt),
            "real_draws_as_mean": float(calibration_samples)
            + mean_bg * (2 + 1 / float(q_background)) / float(per_attempt),
        }
        assert F(poisson["exact_output_anchor"]) == anchor
    return {
        "theta": str(theta),
        "virtual_labels": copies,
        "enumerated_absorbing_states": states,
        "virtual_pairs_per_attempt": str(pairs),
        "attempt_acceptance": str(acceptance),
        "exact_output": {
            "anchor": str(anchor),
            "per_common_background": list(map(str, raw)),
        },
        "hybrid": {
            "p_samples": str(p_samples),
            "q_samples": str(q_samples),
            "score_reads": score_calls,
            "samples_approx": float(p_samples + q_samples),
        },
        "directions_with_free_envelope_and_anchor": direct,
        "strong_conditional_score_lower": str(efficient_membership_score_lower),
        "independent_pair_rejection_draws": str(4 * (n * n + theta) / (theta + h)),
        "poisson_single_hit_control": poisson,
    }


class FiniteInstance:
    """Only the verifier sees supports and scores. The sampler gets four callables."""

    def __init__(self, n, h, theta, p_scale, q_scale, seed):
        self.n = n
        self.theta = theta
        self.left = tuple(range(n))
        self.right = tuple(range(n - h, 2 * n - h))
        self.p_scale = p_scale
        self.q_scale = q_scale
        self.p_rng = random.Random(1000 + seed)
        self.q_rng = random.Random(2000 + seed)
        self.calls = Counter()
        self.cache = {}

    def p(self):
        self.calls["p"] += 1
        return (
            "anchor" if self.p_rng.randrange(2) == 0 else self.p_rng.choice(self.left)
        )

    def q(self):
        self.calls["q"] += 1
        prob = self.theta / (self.n * self.n + self.theta)
        return (
            "anchor"
            if self.q_rng.randrange(prob.denominator) < prob.numerator
            else self.q_rng.choice(self.right)
        )

    def score(self, x):
        if x not in self.cache:
            self.calls["q_score"] += 1
            self.cache[x] = self.q_scale * (
                self.theta / self.n if x == "anchor" else F(x in self.right)
            )
        return self.cache[x]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    a = ap.parse_args()
    if a.output.exists():
        ap.error("Use a fresh receipt")
    n, h = 8, 2
    rows = []
    for theta in map(F, (2, 3, 4, F(5, 2), 0)):
        row = audit(n, h, theta)
        trials = []
        for seed in range(8):
            first = FiniteInstance(n, h, theta, F(2), F(3, 7), seed)
            second = FiniteInstance(n, h, theta, F(9, 2), F(19, 5), seed)

            def actual(instance):
                return sample(
                    n,
                    "anchor",
                    instance.p,
                    instance.q,
                    instance.score,
                    random.Random(3000 + seed),
                )

            one, two = actual(first), actual(second)
            assert one == two and first.calls == second.calls
            assert one == "anchor" or one in set(first.left) & set(first.right)
            assert first.calls["q_score"] == (1 if not theta else 2)
            trials.append({"seed": seed, "output": one, "paid": dict(first.calls)})
        row["scale_smoke"] = trials
        rows.append(row)
    obj = {
        "n": n,
        "h_known_to_verifier_only": h,
        "public_universe": 4 * n,
        "scale_test": "q scores 3/7 vs 19/5; independent p, q and decision random streams",
        "rows": rows,
    }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("x") as out:
        json.dump(obj, out, indent=2)
        out.write("\n")
    print(
        json.dumps(
            [
                {
                    "theta": r["theta"],
                    "out": r["exact_output"],
                    "expected_draws": r["hybrid"]["samples_approx"],
                    "paid_scores": r["hybrid"]["score_reads"],
                }
                for r in rows
            ]
        )
    )


if __name__ == "__main__":
    main()
