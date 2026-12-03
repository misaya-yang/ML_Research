"""Exact fractional-weight anchor race using random bits and rational brackets.

The executable comparator favors clarity on small instances. The virtual-label
implementation in hybrid.py avoids algebraic comparisons on larger supports.
"""

from fractions import Fraction as F
from math import prod

from hybrid import background, calibrate


class UniformBits:
    """Nested dyadic intervals for one independent uniform on [0,1]."""

    def __init__(self, rng):
        self.rng = rng
        self.used = self.prefix = 0

    def interval(self, bits):
        if bits > self.used:
            extra = bits - self.used
            self.prefix = (self.prefix << extra) + self.rng.getrandbits(extra)
            self.used = bits
        return F(self.prefix, 1 << self.used), F(self.prefix + 1, 1 << self.used)


def root_bracket(value, theta, bits):
    """Enclose the root (z+z²-z³)^theta=value using integer powers."""
    target = value**theta.denominator
    low, high = F(0), F(1)
    for _ in range(bits):
        middle = (low + high) / 2
        g = middle + middle * middle * (1 - middle)
        if g**theta.numerator < target:
            low = middle
        else:
            high = middle
    return low, high


class AnchorClock:
    """Compare successive rate-3 arrival times with one calibrated priority."""

    def __init__(self, n, theta, rng):
        self.n, self.theta, self.rng = n, theta, rng
        self.anchor = UniformBits(rng)
        self.gaps = []
        self.thresholds = {}

    def threshold(self, bits):
        if bits not in self.thresholds:
            lower, upper = self.anchor.interval(bits)
            z_lower = root_bracket(lower, self.theta, bits)[0]
            z_upper = root_bracket(upper, self.theta, bits)[1]
            self.thresholds[bits] = (z_lower ** (3 * self.n), z_upper ** (3 * self.n))
        return self.thresholds[bits]

    def precedes_next_arrival(self):
        self.gaps.append(UniformBits(self.rng))
        bits = 8
        while True:
            lower, upper = self.threshold(bits)
            gaps = [gap.interval(bits) for gap in self.gaps]
            # The gap uniforms multiply to exp(-3*t) for the next arrival.
            if prod(hi for _, hi in gaps) < lower:
                return True
            if prod(lo for lo, _ in gaps) > upper:
                return False
            bits *= 2


def sample(n, anchor, draw_p, draw_q, score_q, rng):
    """Generate an exact product draw without virtual labels or fractional restarts."""
    if not isinstance(n, int) or n < 1:
        raise ValueError("Positive public background size required")
    theta, _ = calibrate(n, anchor, draw_q, score_q)
    clock = AnchorClock(n, theta, rng) if theta else None
    seen = (set(), set())
    while clock is None or not clock.precedes_next_arrival():
        side = 0 if rng.randrange(3) == 0 else 1
        x = background(draw_p if side == 0 else draw_q, anchor)
        if x in seen[1 - side]:
            return x
        seen[side].add(x)
    return anchor


def check(path):
    import json
    import random
    from check_hybrid import FiniteInstance

    rows = []
    for theta in (F(0), F(2), F(5, 2), F(3, 4)):
        for seed in range(4):
            executions = []
            for scale in (F(3, 7), F(19, 5)):
                src = FiniteInstance(8, 2, theta, F(3), scale, seed)
                output = sample(
                    8, "anchor", src.p, src.q, src.score, random.Random(seed + 4100)
                )
                assert (output == "anchor" and theta) or output in set(src.left) & set(
                    src.right
                )
                assert src.calls["q_score"] == (2 if theta else 1)
                executions.append((output, dict(src.calls)))
            assert executions[0] == executions[1]
            rows.append(
                {
                    "theta": str(theta),
                    "seed": seed,
                    "label": executions[0][0],
                    "paid_both_scales": executions[0][1],
                }
            )
    data = {
        "rate_p": 1,
        "rate_q": 2,
        "N": 8,
        "h_verifier_only": 2,
        "rng": "seeded traces exercise exact dyadic comparisons; probabilities are proved analytically",
        "traces": rows,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as out:
        json.dump(data, out, indent=2)
        out.write("\n")
    print(len(rows), "two-scale comparisons passed")


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    check(parser.parse_args().output)
