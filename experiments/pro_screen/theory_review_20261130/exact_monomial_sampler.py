"""Exact multi-source integer monomial sampler using only equality and IID draws."""

from collections import Counter
from dataclasses import dataclass
from math import comb, prod
from random import SystemRandom


@dataclass
class Sample:
    label: object
    calls_by_source: tuple
    batches: int

    @property
    def total_calls(self):
        return sum(self.calls_by_source)


def weight(counts, powers):
    return prod(comb(count, power) for count, power in zip(counts, powers))


def reinsertion(counts, powers):
    return prod(comb(count+power, power) for count, power in zip(counts, powers)) - weight(counts, powers)


def trial_from_counts(counts, powers, random):
    """Counts have one dictionary per source and nonnegative integer keys."""
    labels = sorted(set().union(*(row.keys() for row in counts)))
    vectors = {key: tuple(row.get(key, 0) for row in counts) for key in labels}
    weights = {key: weight(vector, powers) for key, vector in vectors.items()}
    count = sum(weights.values())
    if count == 0:
        return False, None
    rank = random.randrange(count)
    for key in labels:
        rank -= weights[key]
        if rank < 0:
            chosen = key
            break
    residual = tuple(x - power for x, power in zip(vectors[chosen], powers))
    vectors[chosen] = residual
    shift = reinsertion(residual, powers)
    largest = max(1, max(reinsertion(vector, powers) for vector in vectors.values()))
    denominator = count + (largest - shift)
    return random.randrange(denominator) < count, chosen


def sample_monomial(oracles, powers, random=None):
    """Use fresh draws for each batch and return the result and all query costs.

    The independent callables supply labels with an equality test. No hashing,
    ordering, encoding or list of the oracle labels is required. The optional
    random generator must supply unbiased randrange on arbitrary-size integers.
    """
    oracles, powers = tuple(oracles), tuple(powers)
    if not powers or len(powers) != len(oracles):
        raise ValueError('A positive power is required for every source.')
    if any(type(power) is not int or power < 1 for power in powers):
        raise ValueError('Powers must be positive integers.')
    if random is None:
        random = SystemRandom()
    calls = [0] * len(oracles)
    batches = 0
    multiplier = 1
    while True:
        labels = []
        counts = [Counter() for _ in oracles]
        for source, (oracle, power) in enumerate(zip(oracles, powers)):
            for _ in range(power * multiplier):
                label = oracle()
                calls[source] += 1
                for key, previous in enumerate(labels):
                    if previous == label:
                        break
                else:
                    key = len(labels)
                    labels.append(label)
                counts[source][key] += 1
        batches += 1
        accepted, key = trial_from_counts(counts, powers, random)
        if accepted:
            return Sample(labels[key],tuple(calls),batches)
        multiplier *= 2
