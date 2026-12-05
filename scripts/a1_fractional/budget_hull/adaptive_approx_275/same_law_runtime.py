"""Same first-label law + seeded original exact result/paid path.

The first checkpoint distribution changes. This is distinct from
preserving the adaptive-only timing law, and is not an arm in 6k.
"""
from fractions import Fraction as F
from math import lcm
from random import SystemRandom

from joint_runtime import Request, early_prefix, pick, H, M
from verify_same_law import certificate


def sample(x, rng):
    den = lcm(*(z.denominator for z in x))
    weights = [v.numerator*(den//v.denominator) for v in x]
    b = pick(enumerate(weights), sum(weights), rng)
    if b is None:
        raise ArithmeticError("empty certified preview row")
    return b


class SameLawRequest(Request):
    def __init__(self, source, label, coins=None, prov=None):
        self.ex, early, late = certificate()
        self.source, self.label = source, label
        self.coins = SystemRandom() if coins is None else coins
        self.prov = SystemRandom() if prov is None else prov
        if self.coins is self.prov:
            raise ValueError("separate independent preview and exact streams are required")
        self.marks = ([], [])
        self.used = self.c = 0
        self.first = self.final = None
        self.advance(88)
        self.j = 2
        hit = self.check(88)
        if hit is not None:
            self.first = self.final = self.word(hit, self.coins)
        else:
            self.advance(192)
            self.j = 4
            hit = self.check(192)
            row = early[self.c]
            if hit is not None:
                self.final = self.word(hit, self.coins)
            if self.final is not None or self._elect(sum(row)):
                self.first = self.word(sample(row, self.prov), self.prov)
            else:
                self.advance(256)
                self.j = 5
                hit = self.check(256)
                if hit is not None:
                    self.final = self.word(hit, self.coins)
                self.first = self.word(sample(late[self.c], self.prov), self.prov)
        self.fc = ((self.used+63)//64)*64

    def _elect(self, total):
        exact = F(self.ex.sums[0][self.c], H)
        if total == exact:
            return False
        rem = 1-early_prefix(self.c,192)-exact
        u = (total-exact)/rem
        return self.prov.randrange(u.denominator) < u.numerator
