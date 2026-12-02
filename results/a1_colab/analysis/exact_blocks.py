"""Exact finite-block kernels and a prefix that can finish the original block early."""

from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from math import comb, lcm, prod


def pattern(rows):
    return tuple(sorted(row for row in rows if any(row)))


def weight(row, powers):
    return prod(comb(count, power) for count, power in zip(row, powers))


def residual(full, index, powers):
    remaining = list(full)
    remaining[index] = tuple(count - power for count, power in zip(full[index], powers))
    return pattern(remaining)


def original_weight(rest, powers):
    witnesses = sum(weight(row, powers) for row in rest)
    largest_increase = 1
    for row in rest:
        inserted = tuple(count + power for count, power in zip(row, powers))
        largest_increase = max(largest_increase, weight(inserted, powers) - weight(row, powers))
    return Q(1, witnesses + largest_increase)


@lru_cache(maxsize=None)
def patterns(sizes):
    """All unordered multisets of nonzero count vectors with these column totals."""
    atoms = [row for row in product(*(range(size + 1) for size in sizes)) if any(row)]

    @lru_cache(maxsize=None)
    def extend(remaining, start):
        if not any(remaining):
            return ((),)
        solutions = []
        for index in range(start, len(atoms)):
            row = atoms[index]
            if all(x <= r for x, r in zip(row, remaining)):
                tail = tuple(r - x for x, r in zip(row, remaining))
                solutions.extend((row,) + suffix for suffix in extend(tail, index))
        return tuple(solutions)

    return extend(sizes, 0)


def compile_table(sizes, powers):
    """Start at the old envelope. Fill residual coordinates in fixed lexicographic order."""
    if len(sizes) != len(powers) or any(n < k or k <= 0 for n, k in zip(sizes, powers)):
        raise ValueError("sizes must cover the positive powers")
    rest_sizes = tuple(n - k for n, k in zip(sizes, powers))
    old = {rest: original_weight(rest, powers) for rest in patterns(rest_sizes)}
    rows = []
    incidence = {rest: [] for rest in old}
    for full in patterns(sizes):
        row = Counter()
        for index, atom in enumerate(full):
            count = weight(atom, powers)
            if count:
                row[residual(full, index, powers)] += count
        if row:
            for rest, count in row.items():
                incidence[rest].append((len(rows), count))
            rows.append(row)
    slack = [1 - sum(count * old[key] for key, count in row.items()) for row in rows]
    assert min(slack) >= 0
    improved = old.copy()
    for rest in sorted(old):
        touching = incidence[rest]
        gain = min(slack[index] / count for index, count in touching)
        improved[rest] += gain
        for index, count in touching:
            slack[index] -= gain * count
    assert min(slack) >= 0
    assert all(any(slack[i] == 0 for i, _ in touching) for touching in incidence.values())
    return old, improved, rows


def full_masses(full, powers, coefficient):
    return [weight(row, powers) * coefficient(residual(full, i, powers))
            if weight(row, powers) else Q(0) for i, row in enumerate(full)]


def continuation(full, powers, sizes, coefficient):
    total_tuples = weight(sizes, powers)
    hits = [Q(weight(row, powers), total_tuples) for row in full]
    survival = 1 - sum(hits)
    if survival <= 0:
        raise ValueError("first tuple cannot have failed on this histogram")
    return [(goal - early) / survival
            for goal, early in zip(full_masses(full, powers, coefficient), hits)]


def draw_index(masses, rng):
    """One exact integer draw, including the rejection mass."""
    assert all(mass >= 0 for mass in masses) and sum(masses) <= 1
    denominator = lcm(*(mass.denominator for mass in masses))
    ticket = rng.randrange(denominator)
    for index, mass in enumerate(masses):
        ticket -= mass.numerator * (denominator // mass.denominator)
        if ticket < 0:
            return index
    return None


def sample_block(oracles, powers, sizes, rng, table=None):
    """Return (accepted, label, paid calls by source), with no support or density input."""
    if len(sizes) != len(powers) or len(oracles) != len(powers):
        raise ValueError("one size and power are needed for each oracle")
    if not powers or any(type(k) is not int or type(n) is not int or n < k or k < 1
                         for n, k in zip(sizes, powers)):
        raise ValueError("sizes must cover the positive integer powers")
    values, counts = [], []
    paid = [0] * len(oracles)

    def take(source):
        label = oracles[source]()
        paid[source] += 1
        for i, previous in enumerate(values):
            if previous == label:
                break
        else:
            i = len(values)
            values.append(label)
            counts.append([0] * len(oracles))
        counts[i][source] += 1
        return i

    first = None
    all_equal = True
    minimal = tuple(sizes) == tuple(powers)
    for j, k in enumerate(powers):
        for _ in range(k):
            i = take(j)
            if first is None:
                first = i
            elif i != first:
                all_equal = False
                if minimal:
                    return False, None, tuple(paid)
    if all_equal:
        return True, values[first], tuple(paid)
    for j, (n, k) in enumerate(zip(sizes, powers)):
        for _ in range(n - k):
            take(j)
    full = tuple(map(tuple, counts))
    coefficient = (lambda rest: original_weight(rest, powers)) if table is None else table.__getitem__
    index = draw_index(continuation(full, powers, sizes, coefficient), rng)
    return index is not None, None if index is None else values[index], tuple(paid)
