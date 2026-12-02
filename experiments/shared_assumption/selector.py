"""A two-candidate decision from a signed self-check margin and a fallible witness."""

import argparse
import json
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Policy:
    advantage: float
    slope: float

    def probability_positive(self, signed_margin, witness):
        if not -1 <= signed_margin <= 1 or witness not in (-1, 1):
            raise ValueError("expected a margin in [-1,1] and a witness in {-1,1}")
        weight = 0.0 if signed_margin == 0 else min(1.0, self.slope * abs(signed_margin))
        return weight * (signed_margin > 0) + (1 - weight) * (witness > 0)


def moment_envelope(w, b, c):
    second = w + (1 - w) * c * c
    if b <= second:
        return math.sqrt(b * second)
    return w + c * math.sqrt((1 - w) * (b - w))


def calibrated_policy(a, b, c):
    """Population moments a,b of the actual margin and conditional witness quality c."""
    if not (0 < a <= 1 and a*a <= b + 1e-15 and 0 < b <= 1 and 0 <= c < 1):
        raise ValueError("need 0<a<=1, a^2<=b<=1, 0<=c<1")
    if a*a >= b:
        return Policy(1.0, math.inf)
    if a <= c * math.sqrt(b):
        return Policy(c, 0.0)
    if b == 1:
        return Policy(a, 1.0)
    if c == 0:
        # The second source may be replaced by a fair independent coin here.
        return Policy(max(a, a*a/b), 1.0 if b >= a else 2*a/b)
    if a >= b:
        return Policy((a*a/b + c)/(1+c), 2*a/((1+c)*b))

    lo, hi = 0.0, 1.0
    for _ in range(65):
        mid = (lo + hi)/2
        if moment_envelope(mid, b, c) < a:
            lo = mid
        else:
            hi = mid
    w = (lo + hi)/2
    low_radius = math.sqrt((b - w)/(1 - w))
    derivative = 1 - c*(low_radius + 1/low_radius)/2
    return Policy(c + (1-c)*w, (1-c)/derivative)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("a", "b", "c", "margin"):
        parser.add_argument("--" + field, type=float, required=True)
    parser.add_argument("--witness", type=int, choices=(-1, 1), required=True)
    args = parser.parse_args()
    policy = calibrated_policy(args.a, args.b, args.c)
    print(json.dumps({"minimax_accuracy": (1 + policy.advantage)/2,
                      "probability_of_selecting_positive": policy.probability_positive(args.margin, args.witness)}))
