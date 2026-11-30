"""IID sampling with probabilities proportional to positive binary64 weights."""

from bisect import bisect_left, bisect_right
from itertools import accumulate

import numpy as np


class CDFTable:
    def __init__(self, probabilities):
        if not len(probabilities) or not np.all(np.isfinite(probabilities) & (probabilities >= 0)):
            raise ValueError("Need a nonnegative finite weight for every label")
        support = np.flatnonzero(probabilities)
        if not len(support):
            raise ValueError("An oracle requires at least one positive weight")
        self.labels = None if len(support) == len(probabilities) else support.tolist()
        fractions = [float(x).as_integer_ratio() for x in probabilities[support]]
        # Every denominator is a power of two. These integer weights preserve
        # the binary64 softmax probabilities up to a single normalizer.
        denominator = max(d for _, d in fractions)
        self.cumulative = list(accumulate(n * (denominator // d) for n, d in fractions))
        self.total = self.cumulative[-1]
        self.cuts = [(x << 64) // self.total for x in self.cumulative[:-1]]
        self.array = np.asarray(self.cuts, dtype=np.uint64)

    def refine(self, word, bitgen):
        # The uniform's first 64 bits share a cell with a CDF boundary.
        # Refine only until both endpoints imply the same label.
        numerator, denominator = int(word), 1 << 64
        while True:
            lo = numerator * self.total // denominator
            hi = ((numerator + 1) * self.total - 1) // denominator
            left = bisect_right(self.cumulative, lo)
            if left == bisect_right(self.cumulative, hi):
                return left
            numerator = (numerator << 64) | int(bitgen.random_raw())
            denominator <<= 64


class IIDLabels:
    def __init__(self, table, rng):
        self.table = table
        self.bitgen = rng.bit_generator
        self.queries = 0

    def one(self):
        word = int(self.bitgen.random_raw())
        index = bisect_left(self.table.cuts, word)
        if index < len(self.table.cuts) and self.table.cuts[index] == word:
            index = self.table.refine(word, self.bitgen)
        return index if self.table.labels is None else self.table.labels[index]

    def __call__(self, n=None):
        if n is None:
            self.queries += 1
            return self.one()
        self.queries += n
        if n <= 16:
            return [self.one() for _ in range(n)]
        words = self.bitgen.random_raw(n)
        index = np.searchsorted(self.table.array, words, side="left")
        if len(self.table.array):
            possible = self.table.array[np.minimum(index, len(self.table.array) - 1)] == words
            for k in np.flatnonzero(possible):
                index[k] = self.table.refine(words[k], self.bitgen)
        values = index.tolist()
        return values if self.table.labels is None else [self.table.labels[i] for i in values]
