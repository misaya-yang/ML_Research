"""Exact finite-state checks of the variable-cost erased-history coupling."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
from functools import cache
from itertools import combinations, product
import json


@dataclass(frozen=True)
class Cylinder:
    indexes: tuple[int, ...]
    values: tuple[int, ...]
    weight: F

    def holds(self, assignment):
        return tuple(assignment[i] for i in self.indexes) == self.values


class FiniteModel:
    def __init__(self, probabilities, costs, good, cylinders):
        self.probabilities = tuple(probabilities)
        self.costs = tuple(costs)
        self.indexes = tuple(range(len(self.probabilities)))
        self.good = frozenset(good)
        self.states = tuple(product((0, 1), repeat=len(self.indexes)))
        self.cylinders = tuple(cylinders)
        for x in self.states:
            active = [c for c in self.cylinders if c.holds(x)]
            assert not (x in self.good and active)
            assert sum(c.weight for c in active) <= 1

    @cache
    def draw(self, indexes):
        out = []
        for values in product((0, 1), repeat=len(indexes)):
            p = F(1)
            cost = 0
            for i, bit in zip(indexes, values):
                p *= self.probabilities[i] if bit else 1 - self.probabilities[i]
                cost += self.costs[i][bit]
            out.append((values, p, cost))
        return tuple(out)

    def tags(self, x, naive=False):
        active = [c for c in self.cylinders if c.holds(x)]
        if naive and active:
            return [(c.indexes, F(1, len(active))) for c in active]
        choices = [(c.indexes, c.weight) for c in active if c.weight]
        remaining = 1 - sum(p for _, p in choices)
        if remaining:
            choices.append((self.indexes, remaining))
        return choices

    def operational(self, horizon, baseline=False):
        # Forward simulator of all random choices. Probabilities are exact rationals.
        pending = [defaultdict(F) for _ in range(horizon + 1)]
        delivered = defaultdict(F)
        for x, p, cost in self.draw(self.indexes):
            if cost <= horizon:
                pending[cost][x] += p
        for spent, states in enumerate(pending):
            for x, mass in states.items():
                if x in self.good:
                    delivered[spent, x] += mass
                    continue
                tags = [(self.indexes, F(1))] if baseline else self.tags(x)
                for indexes, weight in tags:
                    for fresh, p, cost in self.draw(indexes):
                        if spent + cost > horizon:
                            continue
                        next_x = list(x)
                        for i, value in zip(indexes, fresh):
                            next_x[i] = value
                        pending[spent + cost][tuple(next_x)] += mass * weight * p
        return delivered

    def compressed(self, horizon):
        # Independent derivation. Every virtual retry is a whole fresh product draw.
        # A partial failed row debits just the points that witnessed its tag.
        failure_costs = defaultdict(F)
        terminal = []
        for x, p, cost in self.draw(self.indexes):
            if x in self.good:
                terminal.append((x, p, cost))
                continue
            for indexes, weight in self.tags(x):
                debit = sum(self.costs[i][x[i]] for i in indexes)
                failure_costs[debit] += p * weight
        starts = [F(0) for _ in range(horizon + 1)]
        starts[0] = F(1)
        delivered = defaultdict(F)
        for spent, mass in enumerate(starts):
            if not mass:
                continue
            for x, p, cost in terminal:
                if spent + cost <= horizon:
                    delivered[spent + cost, x] += mass * p
            for cost, p in failure_costs.items():
                if spent + cost <= horizon:
                    starts[spent + cost] += mass * p
        return delivered

    def expected_saving(self):
        rows = self.draw(self.indexes)
        success = sum(p for x, p, _ in rows if x in self.good)
        mean_costs = [sum(p * cost for _, p, cost in self.draw((i,))) for i in self.indexes]
        per_trial = F(0)
        for cylinder in self.cylinders:
            chance = sum(p for x, p, _ in rows if cylinder.holds(x))
            retained = sum(c for i, c in enumerate(mean_costs) if i not in cylinder.indexes)
            per_trial += chance * cylinder.weight * retained
        full = sum(mean_costs) / success
        return full, full - per_trial / success


def verify_case(case, horizon):
    operational = case.operational(horizon)
    compressed = case.compressed(horizon)
    assert dict(operational) == dict(compressed)
    iid = case.operational(horizon, baseline=True)
    for good in case.good:
        original = improved = F(0)
        for deadline in range(horizon + 1):
            original += iid[deadline, good]
            improved += operational[deadline, good]
            assert improved >= original
    return len(case.good) * (horizon + 1)


def solve_linear(a, b):
    matrix = [row[:] + rhs[:] for row, rhs in zip(a, b)]
    n = len(matrix)
    for column in range(n):
        pivot = next(i for i in range(column, n) if matrix[i][column])
        matrix[column], matrix[pivot] = matrix[pivot], matrix[column]
        denominator = matrix[column][column]
        matrix[column] = [v / denominator for v in matrix[column]]
        for i in range(n):
            if i != column and matrix[i][column]:
                scale = matrix[i][column]
                matrix[i] = [x - scale*y for x, y in zip(matrix[i], matrix[column])]
    return [row[n:] for row in matrix]


def absorption(case, naive=False):
    # Independently solve the absorbing Markov chain for terminal probabilities and cost.
    bad = sorted(set(case.states) - case.good)
    good = sorted(case.good)
    left = [[F(i == j) for j in range(len(bad))] for i in range(len(bad))]
    right = [[F(0) for _ in range(len(good) + 1)] for _ in bad]
    for i, x in enumerate(bad):
        for indexes, weight in case.tags(x, naive=naive):
            for values, probability, cost in case.draw(indexes):
                nxt = list(x)
                for index, value in zip(indexes, values):
                    nxt[index] = value
                nxt = tuple(nxt)
                transition = probability * weight
                if nxt in case.good:
                    right[i][good.index(nxt)] += transition
                else:
                    left[i][bad.index(nxt)] -= transition
                right[i][-1] += transition * cost
    solved = solve_linear(left, right)
    output = [F(0) for _ in good]
    expected_cost = F(0)
    for x, probability, cost in case.draw(case.indexes):
        expected_cost += probability * cost
        if x in case.good:
            output[good.index(x)] += probability
        else:
            for i, p in enumerate(solved[bad.index(x)][:-1]):
                output[i] += probability * p
            expected_cost += probability * solved[bad.index(x)][-1]
    return output, expected_cost


def run():
    cube = tuple(product((0, 1), repeat=2))
    tested = cell_count = 0
    for size in range(1, len(cube) + 1):
        for good in combinations(cube, size):
            eligible = [((i,), (v,)) for i in range(2) for v in (0, 1) if all(x[i] != v for x in good)]
            for weights in product((F(0), F(1, 2), F(1)), repeat=len(eligible)):
                cylinders = tuple(Cylinder(index, value, weight) for (index, value), weight in zip(eligible, weights) if weight)
                if any(sum(c.weight for c in cylinders if c.holds(x)) > 1 for x in cube):
                    continue
                for probabilities, costs in (
                    ((F(1, 2), F(1, 2)), ((1, 4), (3, 1))),
                    ((F(1, 3), F(3, 4)), ((5, 1), (2, 6))),
                ):
                    model = FiniteModel(probabilities, costs, good, cylinders)
                    cell_count += verify_case(model, horizon=18)
                    observed, charged = absorption(model)
                    good_probabilities = {x: p for x, p, _ in model.draw(model.indexes) if x in model.good}
                    total = sum(good_probabilities.values())
                    assert observed == [good_probabilities[x]/total for x in sorted(model.good)]
                    assert charged == model.expected_saving()[1]
                    tested += 1
    bad3 = {(0, 0, 0), (0, 0, 1), (1, 0, 0)}
    good3 = set(product((0, 1), repeat=3)) - bad3
    overlap = FiniteModel((F(1, 2),) * 3, ((1, 4), (3, 2), (5, 1)), good3, (
        Cylinder((0, 1), (0, 0), F(1, 2)), Cylinder((1, 2), (0, 0), F(1, 2))))
    cell_count += verify_case(overlap, 32)
    naive, _ = absorption(overlap, naive=True)
    assert naive == [F(1, 6), F(7, 36), F(2, 9), F(7, 36), F(2, 9)]
    fair, charged = absorption(overlap)
    assert fair == [F(1, 5)] * 5 and charged == overlap.expected_saving()[1]
    nested = FiniteModel((F(1,2),) * 2, ((1, 1), (1, 1)), {(1, 0), (1, 1)}, (
        Cylinder((0,), (0,), F(1, 2)), Cylinder((0, 1), (0, 0), F(1, 2))))
    two_bit, _ = absorption(nested, naive=True)
    assert two_bit == [F(2, 5), F(3, 5)]
    receipt = {'two_coordinate_product_fixtures': tested, 'three_coordinate_overlapping_fixtures': 1,
        'fixed_deadline_singleton_cdf_checks': cell_count, 'all_operational_vs_erased_endpoint_and_cost_pmfs_equal': True,
        'all_checked_renewal_mean_costs_match_absorption_chain': True,
        'overlap_good_states_in_order': sorted(good3), 'overlap_naive_terminal': list(map(str, naive)),
        'overlap_correct_terminal': list(map(str, fair)), 'overlap_full_expected_cost': str(overlap.expected_saving()[0]),
        'overlap_recycled_expected_cost': str(charged), 'nested_two_bit_naive_terminal': list(map(str,two_bit))}
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    run()
