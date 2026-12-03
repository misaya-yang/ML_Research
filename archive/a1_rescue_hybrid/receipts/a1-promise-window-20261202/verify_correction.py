"""Check the exact correction identities and exercise their actual rare branch."""

import argparse
from fractions import Fraction as F
from math import factorial
import json
from pathlib import Path
import random

from promise_factory import correction, sample
from check_hybrid import FiniteInstance


def exp_enclosure(x, last=30):
    terms = [x**j / factorial(j) for j in range(last + 2)]
    lo = sum(terms[:-1])
    return lo, lo + terms[-1] / (1 - x / (last + 2))


def verify():
    rows = []
    for rate in (F(1, 2), F(2, 3), F(1)):
        delta = F(1, 4)
        v = rate * delta
        elo, ehi = exp_enclosure(v)
        expected = (1 - (1 - v) * ehi, 1 - (1 - v) * elo)
        series = sum((j - 1) * v**j / factorial(j) for j in range(2, 31))
        tail = (30 * v**31 / factorial(31)) / (1 - v / 30)
        assert series <= expected[1] and series + tail >= expected[0]
        # Multiplying the survival by 1-H cancels exp(v) exactly.
        anchor = (delta + (1 - v) / (1 + rate)) / (1 + delta)
        assert anchor == 1 / (1 + rate)
        rows.append(
            {
                "r": str(rate),
                "delta": str(delta),
                "anchor_mass": str(anchor),
                "residual_probability_bracket": list(map(str, expected)),
            }
        )
    # Exercise the correction separately at a non-tiny delta; select a seed
    # that actually enters the positive branch. This tests execution only.
    branch = None
    for seed in range(500):
        rng = random.Random(seed + 20261202)
        count = 0

        def base():
            nonlocal count
            count += 1
            return rng.randrange(2) == 0

        accepted = correction(F(1, 4), base, rng)
        if accepted and count:
            branch = {"seed": seed + 20261202, "base_calls": count, "returned": True}
            break
    assert branch
    outputs = []
    for h in (1, 2):
        for seed in (0, 1, 2):
            s = FiniteInstance(8, h, F(2), F(4), F(19, 11), seed)
            x = sample(
                8, "anchor", s.p, s.q, s.score, random.Random(seed + 502), delta=F(1, 4)
            )
            assert x == "anchor" or x in set(s.left) & set(s.right)
            assert s.calls["q_score"] == 2
            outputs.append({"h": h, "seed": seed, "output": x, "billed": dict(s.calls)})
    # The separation in the proof is an analytic bound on the leading coefficient.
    tiny = F(1, 4_000_000)
    upper_cost_gap = (F(66, 100) - 696 * F(1, 2000)) * tiny * F(1, 2000)
    assert upper_cost_gap == F(39, 10**12)
    # Independently enclose the constants in the two-alternative lower bound.
    # On u in [1/2,1], the integrand of d_(1/4) is at least
    # exp(-1)*(1-exp(-1/4)). This also bounds K_x without evaluating erfc.
    dx_lower = (1 - 1 / exp_enclosure(F(1, 4))[0]) / (2 * exp_enclosure(F(1))[1])
    assert dx_lower > F(1, 30)
    assert exp_enclosure(F(1, 32))[1] < F(1033, 1000)
    assert exp_enclosure(F(25, 8))[1] < 32
    assert exp_enclosure(F(23, 10) ** 2 - F(25, 8))[0] > 8
    eps_lower = (F(2, 3) - F(1033, 2000) - F(1, 16)) / (32 * (64 + 5))
    assert eps_lower > F(1, 30000)
    return {
        "formula_checks": rows,
        "forced_by_seed_branch": branch,
        "interface_smokes": outputs,
        "normalized_leading_saving_lower": str(upper_cost_gap),
        "two_world_numeric_step_lower": str(eps_lower),
        "minimum_large_family_gap_vs_free_h_lower_in_M_units": "1/30000",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    receipt = verify()
    with path.open("x") as f:
        json.dump(receipt, f, indent=2)
        f.write("\n")
    print(receipt["forced_by_seed_branch"], receipt["normalized_leading_saving_lower"])
