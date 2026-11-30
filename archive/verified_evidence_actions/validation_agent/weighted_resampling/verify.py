"""Exact finite-state checks for the sample-dependent resampling cost claim."""

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
from itertools import product
import argparse
import json
from math import prod
from pathlib import Path


@dataclass
class Event:
    scope: tuple
    weights: dict

    def view(self, state):
        return tuple(state[i] for i in self.scope)

    def holds(self, state):
        return self.view(state) in self.weights

    def weight(self, state):
        return self.weights.get(self.view(state), Q(0))


def atom(scope, assignment, weight):
    return Event(tuple(scope), {tuple(assignment): Q(weight)})


class Case:
    def __init__(self, name, probabilities, costs, events, extra_fail=()):
        self.name = name
        self.probabilities = [tuple(map(Q, row)) for row in probabilities]
        self.costs = list(map(tuple, costs))
        self.full = tuple(range(len(costs)))
        self.states = tuple(product(*(range(len(row)) for row in probabilities)))
        self.mass = {x: prod(row[x[i]] for i, row in enumerate(self.probabilities))
                     for x in self.states}
        self.events = events
        self.good = tuple(x for x in self.states if x not in extra_fail
                          and not any(event.holds(x) for event in events))
        assert all(sum(row) == 1 and min(row) > 0 for row in self.probabilities)
        assert all(len(p) == len(c) and min(c) > 0
                   for p, c in zip(self.probabilities, self.costs, strict=True))
        assert self.good and self.failure_mass < 1
        assert all(min(event.weights.values()) >= 0 for event in events)
        assert max(self.load(x) for x in self.states) <= 1

    def cost(self, state, scope):
        return sum(self.costs[i][state[i]] for i in scope)

    def load(self, state):
        return sum(event.weight(state) for event in self.events)

    @property
    def failure_mass(self):
        return 1 - sum(self.mass[x] for x in self.good)

    def description(self):
        return {
            'probabilities': [[str(v) for v in row] for row in self.probabilities],
            'costs': self.costs, 'good': list(map(list, self.good)),
            'events': [dict(scope=e.scope, local_weights={str(k):str(v) for k,v in e.weights.items()})
                       for e in self.events], 'max_active_load': str(max(map(self.load, self.states))),
            'sum_event_maxima': str(sum(max(e.weights.values()) for e in self.events)),
            'p_failure': str(self.failure_mass),
        }


def general_prs_scope(case, state):
    """Guo--Jerrum--Liu Algorithms 5--6 with the listed event order."""
    events = case.events
    resample = {i for i, event in enumerate(events) if event.holds(state)}
    assert resample, 'This control needs an event representation of every failure.'
    scope = set().union(*(events[i].scope for i in resample))
    marked = set(resample)
    while True:
        boundary = [i for i, event in enumerate(events)
                    if i not in marked and scope.intersection(event.scope)]
        if not boundary:
            return tuple(sorted(scope))
        for i in boundary:
            event = events[i]
            marked.add(i)
            if any(all(state[var] == values[k] for k, var in enumerate(event.scope) if var in scope)
                   for values in event.weights):
                scope.update(event.scope)


def choices(case, state, arm):
    if arm == 'iid':
        return {case.full: Q(1)}
    if arm == 'general_prs':
        return {general_prs_scope(case, state): Q(1)}
    if arm == 'retained_value_gate':
        return {(0,) if state[1] == 0 else case.full: Q(1)}
    assert arm == 'weighted'
    distribution = Counter()
    distribution[case.full] = 1 - case.load(state)
    for event in case.events:
        distribution[event.scope] += event.weight(state)
    return distribution


def forward(case, maximum, arm):
    """Actual next-draw Markov recurrence. It uses the already retained values."""
    transitions = {}
    for x in case.states:
        if x in case.good:
            continue
        moves = Counter()
        for scope, branch in choices(case, x, arm).items():
            if not branch:
                continue
            for values in product(*(range(len(case.probabilities[i])) for i in scope)):
                successor = list(x)
                weight = branch
                for i, value in zip(scope, values, strict=True):
                    successor[i] = value
                    weight *= case.probabilities[i][value]
                successor = tuple(successor)
                moves[case.cost(successor, scope), successor] += weight
        assert sum(moves.values()) == 1
        transitions[x] = moves

    def one_target(target):
        @cache
        def after_draw(x, remaining):
            if x in case.good:
                return Q(x == target)
            return sum((p * after_draw(y, remaining - charge) for (charge, y), p in transitions[x].items()
                        if charge <= remaining), Q(0))

        return [sum((p * after_draw(x, b - case.cost(x, case.full))
                     for x, p in case.mass.items() if case.cost(x, case.full) <= b), Q(0))
                for b in range(maximum + 1)]

    return {target:one_target(target) for target in case.good}


def renewal(case, maximum):
    """Independent backward-cost prediction using only a scalar failed-draw measure."""
    failure_cost = Counter()
    for x, p in case.mass.items():
        if x in case.good:
            continue
        failure_cost[case.cost(x, case.full)] += p * (1 - case.load(x))
        for event in case.events:
            failure_cost[case.cost(x, event.scope)] += p * event.weight(x)
    assert sum(failure_cost.values()) == case.failure_mass
    renewal_mass = [Q(1)]
    for t in range(1, maximum + 1):
        renewal_mass.append(sum(v * renewal_mass[t - d] for d, v in failure_cost.items() if d <= t))
    prefix = []
    running = Q(0)
    for value in renewal_mass:
        running += value
        prefix.append(running)
    out = {x:[case.mass[x] * prefix[b - case.cost(x, case.full)] if case.cost(x, case.full) <= b
              else Q(0) for b in range(maximum + 1)] for x in case.good}
    return out, failure_cost


def optimal_lazy(case, maximum, allow_live_restart):
    """Optimize order and optionally abandon viable partials, for the objective P(deliver any G)."""
    empty = (-1,) * len(case.full)

    @cache
    def value(remaining, partial):
        if remaining < 0:
            return Q(0)
        missing = [i for i in case.full if partial[i] == -1]
        compatible = any(all(partial[i] == -1 or partial[i] == x[i] for i in case.full) for x in case.good)
        if not compatible:
            return value(remaining, empty)
        if not missing:
            return Q(1)
        scores = [value(remaining, empty)] if allow_live_restart and partial != empty else [Q(0)]
        for i in missing:
            result = Q(0)
            for outcome, p in enumerate(case.probabilities[i]):
                next_partial = list(partial)
                next_partial[i] = outcome
                result += p * value(remaining - case.costs[i][outcome], tuple(next_partial))
            scores.append(result)
        return max(scores)

    return [value(b, empty) for b in range(maximum + 1)]


def preselected_lazy(case, maximum):
    """Actually read the prechosen scope first, discard on its gate, then read missing coordinates."""
    envelopes = [max(event.weights.values()) for event in case.events]
    assert sum(envelopes) <= 1
    empty = (-1,) * len(case.full)

    @cache
    def start(budget, target):
        return ((1 - sum(envelopes)) * finish(budget, empty, target)
                + sum(q * inspect(budget, empty, index, target) for index, q in enumerate(envelopes) if q))

    def reveal(budget, partial, i, callback):
        total = Q(0)
        for value, p in enumerate(case.probabilities[i]):
            if case.costs[i][value] <= budget:
                child = list(partial)
                child[i] = value
                total += p * callback(budget - case.costs[i][value], tuple(child))
        return total

    @cache
    def inspect(budget, partial, index, target):
        event = case.events[index]
        for i in event.scope:
            if partial[i] == -1:
                return reveal(budget, partial, i, lambda b, x: inspect(b, x, index, target))
        reject = event.weight(partial) / envelopes[index]
        return reject * start(budget, target) + (1 - reject) * finish(budget, partial, target)

    @cache
    def finish(budget, partial, target):
        if budget < 0:
            return Q(0)
        for i in case.full:
            if partial[i] == -1:
                return reveal(budget, partial, i, lambda b, x: finish(b, x, target))
        return Q(partial == target) if partial in case.good else start(budget, target)

    return {target:[start(b, target) for b in range(maximum + 1)] for target in case.good}


def sum_at(table, deadline):
    return sum(series[deadline] for series in table.values())


def digest(table):
    rows = [(x, [str(v) for v in series]) for x, series in sorted(table.items())]
    return sha256(json.dumps(rows, separators=(',', ':')).encode()).hexdigest()


def checks(case, maximum, deadline, controls=False):
    iid = forward(case, maximum, 'iid')
    weighted = forward(case, maximum, 'weighted')
    reverse, failed = renewal(case, maximum)
    assert reverse == weighted
    differences = [weighted[x][b] - iid[x][b] for x in case.good for b in range(maximum + 1)]
    assert min(differences) >= 0
    out = {
        'case':case.description(), 'maximum_deadline': maximum, 'atom_deadline_pairs': len(differences),
        'strict_pairs':sum(d > 0 for d in differences), 'violations':sum(d < 0 for d in differences),
        'forward_matches_reverse_all_atoms_deadlines': True,
        'iid_all_atom_deadlines_sha256': digest(iid), 'weighted_all_atom_deadlines_sha256': digest(weighted),
        'failed_cost_kernel': {str(d):str(v) for d, v in sorted(failed.items()) if v},
        'at_deadline':deadline, 'iid':str(sum_at(iid, deadline)), 'weighted':str(sum_at(weighted, deadline)),
        'atom_probabilities': {str(x):{'iid': str(iid[x][deadline]), 'weighted':str(weighted[x][deadline])}
                               for x in case.good},
    }
    if controls:
        prs = forward(case, maximum, 'general_prs')
        lazy = optimal_lazy(case, maximum, False)
        unrestricted = optimal_lazy(case, maximum, True)
        assert all(a <= b for a, b in zip(lazy, unrestricted, strict=True))
        out.update(general_prs=str(sum_at(prs, deadline)), optimal_sound_lazy=str(lazy[deadline]),
                   optimal_lazy_including_live_restarts=str(unrestricted[deadline]),
                   general_prs_all_atom_deadlines_sha256=digest(prs), general_prs_equals_weighted=(prs == weighted))
    if sum(max(e.weights.values()) for e in case.events) <= 1:
        lazy = preselected_lazy(case, maximum)
        assert lazy == weighted
        out.update(preselected_lazy_equals_weighted_all_atoms_deadlines=True,
                   preselected_lazy_all_atom_deadlines_sha256=digest(lazy))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    fair = ('1/2', '1/2')
    two = (1, 1)
    stress = Case('overlap_hidden_variable_costs', [('4/5','1/5'), ('1/3','2/3'), ('5/6','1/6')],
                  [(1,9), (7,1), (1,6)], [atom((0,1),(0,0),'3/5'), atom((0,2),(1,0),'4/5'),
                                          atom((1,2),(0,0),'1/5')], extra_fail=[(0,1,0)])
    local = Case('scope_measurable_weights', [('1/5','3/10','1/2'),fair], [(1,4,2),(7,1)],
                 [Event((0,), {(0,):Q(1,3),(1,):Q(2,3)}), atom((1,),(0,),'1/3')])
    lazy_case = Case('globally_preselectable', stress.probabilities, stress.costs,
                     [atom((0,1),(0,0),'1/2'), atom((1,2),(0,0),'1/3')], extra_fail=[(0,1,0)])
    triangle = [atom((0,1),(0,0),1), atom((1,2),(1,0),1), atom((2,0),(1,1),1)]
    tri = Case('extremal_triangle', [fair]*3, [two]*3, triangle)
    overlap = Case('nonextremal_triangle', [fair,fair,('9/20','9/20','1/10')], [two,two,(1,1,1)],
                   [atom((0,1),(0,0),'3/4'), *triangle[1:], atom((0,2),(0,2),'1/4')])
    repartition = Case('same_target_disjoint_presentation', overlap.probabilities, overlap.costs,
                       [*triangle, atom((0,1,2),(0,1,2),1)])
    assert repartition.good == overlap.good
    rows = {c.name:checks(c, max_time, deadline, controls) for c, max_time, deadline, controls in [
        (stress,55,30,False), (local,35,15,False), (lazy_case,35,23,False),
        (tri,12,5,True), (overlap,12,5,True),
        (repartition,12,5,True)]}
    biased = Case('illegal_retained_coordinate_gate', [fair]*2, [two]*2, [atom((0,),(0,),1)])
    iid, illegal = forward(biased, 4, 'iid'), forward(biased, 4, 'retained_value_gate')
    target = (1,1)
    rows[biased.name] = {'case':biased.description(), 'deadline':4, 'target':target,
                         'iid':str(iid[target][4]), 'illegal':str(illegal[target][4])}
    assert (iid[target][4], illegal[target][4]) == (Q(3,8), Q(5,16))
    assert rows[tri.name]['weighted'] == '7/16' and rows[tri.name]['general_prs'] == '7/16'
    assert rows[tri.name]['general_prs_equals_weighted'] and rows[repartition.name]['general_prs_equals_weighted']
    assert rows[tri.name]['optimal_lazy_including_live_restarts'] == '3/8'
    output = json.dumps(rows, indent=2, sort_keys=True) + '\n'
    if args.output:
        args.output.write_text(output)
    else:
        print(output, end='')


if __name__ == '__main__':
    main()
