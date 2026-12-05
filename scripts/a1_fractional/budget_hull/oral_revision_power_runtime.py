"""P-blind raw-first exact rational-power correction, with optional repair.

The first bit is delivered after one source call. Finalize exactly once
for the powered marginal. There is no timeout substitute for finalizing.
"""
from __future__ import annotations

from fractions import Fraction
from random import SystemRandom


def power_match(draw, b, power, rng):
    n, beta = divmod(power.numerator, power.denominator)
    for _ in range(n):
        if draw() != b:
            return False
    if not beta:
        return True
    j = 1
    while True:
        if draw() == b:
            return True
        if rng.randrange(j * power.denominator) < beta:
            return False
        j += 1


def powered_coin(draw, power, rng):
    if power == 1:
        return draw()
    if power == 2:
        while True:
            b = draw()
            if draw() == b:
                return b
    while True:
        b = rng.randrange(2)
        if power_match(draw, b, power, rng):
            return b


class Request:
    """One response now at raw temperature; one exact response later."""

    def __init__(self, source, alpha, boundary, rng=None):
        if not isinstance(alpha, (int, Fraction)):
            raise TypeError("use a rational exponent, not a binary float")
        alpha = Fraction(alpha)
        beta = alpha - 1
        start, den = beta.numerator, beta.denominator
        start_raw = (start + den - 1) // den
        if alpha <= 1 or type(boundary) is not int or boundary < start_raw:
            raise ValueError("requires alpha>1 and boundary>=ceil(alpha−1)")
        self.alpha = alpha
        self.start = start
        self.den = den
        self.start_raw = start_raw
        self.boundary = boundary
        self.rng = SystemRandom() if rng is None else rng
        self._source = source
        self.draws = 0
        self.first = self._draw()
        self.final = None

    def _draw(self):
        b = self._source()
        self.draws += 1
        if type(b) is not int or b not in (0,1):
            raise ValueError("sample supplier must return the integer label 0 or 1")
        return b

    def _excursion(self, initial, boundary, power):
        x = initial
        while x and abs(x)<boundary:
            x += 2*powered_coin(self._draw, power, self.rng)-1
        return x != 0

    def finalize(self):
        if self.final is None:
            first = self.first
            v = powered_coin(self._draw, self.alpha, self.rng)
            sign = 1 if v else -1
            changed = (
                first != v
                and self._excursion(sign*self.start, self.start_raw*self.den,
                                    Fraction(1, self.den))
                and self._excursion(sign*self.start_raw, self.boundary, Fraction(1))
            )
            self.final = v if changed else first
        return self.final
