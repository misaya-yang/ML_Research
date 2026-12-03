"""Exact promise-window sampler for 1/2 <= h/theta <= 1, without knowing h."""

from fractions import Fraction
from math import factorial
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "experiments" / "a1_rescue"))
from clock_sampler import AnchorClock
from hybrid import background, calibrate, coin


def geometric(probability, rng):
    value = 1
    while not coin(probability, rng):
        value += 1
    return value


def amplified_coin(base_coin, rng):
    """Huber (2016), Section 2, with C=3/2 and success <= 3/4."""
    multiplier = Fraction(3, 2)
    slack = Fraction(1, 4)
    limit = Fraction(23, 5) / slack
    pending = 1
    while True:
        pending -= 1
        if not base_coin():
            pending += geometric((multiplier - 1) / multiplier, rng)
        if pending == 0:
            return True
        if pending >= limit:
            scale = 1 + slack / 2
            if not coin(scale ** (-pending), rng):
                return False
            multiplier *= scale
            slack /= 2
            limit *= 2


def half_rate_coin(base_coin, rng):
    """A geometric mixture of powers of 3p/2 has mean r/2 for p=r/(1+r)."""
    count = geometric(Fraction(1, 3), rng)
    return all(amplified_coin(base_coin, rng) for _ in range(count))


def correction(delta, base_coin, rng):
    """Return a coin with mean 1 - (1 - delta*r)*exp(delta*r)."""
    z = 2 * delta
    if not coin(z * z / (2 * (1 - z)), rng):
        return False
    count = 1 + geometric(1 - z, rng)
    keep = Fraction(2 * (count - 1), factorial(count))
    return coin(keep, rng) and all(half_rate_coin(base_coin, rng) for _ in range(count))


class DelayedUniform:
    """Enclose exp(-delta)*U exactly, with rational alternating Taylor bounds."""

    def __init__(self, uniform, delta):
        self.uniform = uniform
        self.delta = delta

    def interval(self, bits):
        total = Fraction(1)
        term = Fraction(1)
        degree = 0
        tolerance = Fraction(1, 1 << bits)
        while True:
            degree += 1
            term *= -self.delta / degree
            previous = total
            total += term
            if abs(term) <= tolerance:
                break
        lower, upper = self.uniform.interval(bits)
        return lower * min(previous, total), upper * max(previous, total)


def race(n, anchor, theta, draw_p, draw_q, rng, delay=Fraction(0), real_only=False):
    clock = None if real_only else AnchorClock(n, theta, rng)
    if clock is not None and delay:
        clock.anchor = DelayedUniform(clock.anchor, delay)
    seen = (set(), set())
    while clock is None or not clock.precedes_next_arrival():
        side = 0 if rng.randrange(3) == 0 else 1
        label = background(draw_p if side == 0 else draw_q, anchor)
        if label in seen[1 - side]:
            return label
        seen[side].add(label)
    return anchor


def sample(n, anchor, draw_p, draw_q, score_q, rng, delta=Fraction(1, 4_000_000)):
    """Oracle entry point. delta <= 1/4 ensures the rational residual envelope fits."""
    delta = Fraction(delta)
    if not 0 < delta <= Fraction(1, 4):
        raise ValueError("delta must lie in (0, 1/4]")
    theta, _ = calibrate(n, anchor, draw_q, score_q)
    if theta <= 0:
        raise ValueError("The window h <= theta <= 2h requires positive theta and h")
    if coin(delta / (1 + delta), rng):
        return anchor
    label = race(n, anchor, theta, draw_p, draw_q, rng, delay=delta)
    if label != anchor:
        return label

    def base_coin():
        return race(n, anchor, theta, draw_p, draw_q, rng) != anchor

    if correction(delta, base_coin, rng):
        return race(n, anchor, theta, draw_p, draw_q, rng, real_only=True)
    return anchor
