"""Finite-promise first-witness sampler with an exactly scheduled two-point cutoff."""

from fractions import Fraction as F
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "experiments/a1_rescue"))
from clock_sampler import UniformBits
from hybrid import background, calibrate, coin, virtual_collision


def sqrt_bracket(number, bits):
    scale = 1 << bits
    k = isqrt(number.numerator * scale * scale // number.denominator)
    lower = F(k, scale)
    return lower, lower if lower * lower == number else F(k + 1, scale)


def nth_root_bounds(value, n, bits):
    scale = 1 << bits
    low, high = 0, scale
    target = value.numerator * scale**n
    while high - low > 1:
        mid = (high + low) // 2
        if mid**n * value.denominator <= target:
            low = mid
        else:
            high = mid
    return F(low, scale), F(high, scale)


class SourceClock:
    """Arrival times for cumulative mean N log(1+d/price) in the order parameter d."""

    def __init__(self, n, price, reference_price, rng):
        self.n = n
        self.price = price
        self.reference_price = reference_price
        self.rng = rng
        self.gaps = []
        self.products = {}
        self.advance()

    def advance(self):
        self.gaps.append(UniformBits(self.rng))

    def level(self, bits):
        index, lo, hi = self.products.get(bits, (0, F(1), F(1)))
        for gap in self.gaps[index:]:
            left, right = gap.interval(bits)
            lo *= left
            hi *= right
        self.products[bits] = (len(self.gaps), lo, hi)
        zlo = nth_root_bounds(lo, self.n, bits)[0]
        zhi = nth_root_bounds(hi, self.n, bits)[1]
        b = self.reference_price

        def coordinate(z):
            return b * z / (b * z + self.price * (1 - z))

        return coordinate(zlo), coordinate(zhi)


def draw_two_moments(n, anchor, draw_p, draw_q, rng):
    # The caller has calibrated theta=2. Its only possible positive overlaps
    # under h<=theta<=2h are one and two.
    if coin(F(1, 3), rng):
        return anchor
    a, b = F(2), 1 + F(2, n * n)
    clocks = (SourceClock(n, a, b, rng), SourceClock(n, b, b, rng))
    seen = (set(), set())
    while True:
        bits = 8
        while True:
            slo, shi = sqrt_bracket((a + b) ** 2 + 4 * a * b, bits)
            end = (b / (b + (a + b + shi) / 2), b / (b + (a + b + slo) / 2))
            intervals = [clock.level(bits) for clock in clocks] + [end]
            first = [
                i
                for i, (left, _) in enumerate(intervals)
                if all(left > right for j, (_, right) in enumerate(intervals) if j != i)
            ]
            if first:
                break
            bits *= 2
        side = first[0]
        if side == 2:
            return anchor
        label = background(draw_p if side == 0 else draw_q, anchor)
        if label in seen[1 - side]:
            return label
        seen[side].add(label)
        clocks[side].advance()


def sample(n, anchor, draw_p, draw_q, score_q, rng):
    if not isinstance(n, int) or n < 1:
        raise ValueError("positive background size required")
    theta, _ = calibrate(n, anchor, draw_q, score_q)
    if theta == 2:
        return draw_two_moments(n, anchor, draw_p, draw_q, rng)
    return virtual_collision(n, anchor, theta, draw_p, draw_q, rng)
