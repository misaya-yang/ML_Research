"""Exact finite reference for costly sources with persistent adversarial errors."""

from fractions import Fraction
from functools import cache
from itertools import combinations, product
from math import comb, inf


def distance(a, b):
    return sum(x != y for x, y in zip(a, b))


def subsets(items):
    items = tuple(items)
    for n in range(len(items) + 1):
        yield from combinations(items, n)


def radius(signatures):
    """Restrict each possible center letter to letters present in its column."""
    columns = [tuple(sorted(set(col))) for col in zip(*signatures)]
    return min(max(distance(y, v) for v in signatures) for y in product(*columns))


def minimal_conflicts(answers):
    universe = set.union(*map(set, answers))
    conflicts = []
    for family in subsets(range(len(answers))):
        if not family or any(f <= set(family) for f in conflicts):
            continue
        if not set.intersection(universe, *(set(answers[i]) for i in family)):
            conflicts.append(frozenset(family))
    return conflicts


def fixed_minimum(answers, tests, costs, s):
    conflicts = minimal_conflicts(answers)
    winners = []
    for queries in subsets(range(len(tests))):
        if all(radius([tuple(tests[q][h] for q in queries) for h in conflict]) > s
               for conflict in conflicts):
            winners.append((sum(costs[q] for q in queries), queries))
    return min(winners, default=(inf, ()))


def exact_adaptive_cost(answers, tests, costs, s):
    """Worst-case zero-error cost. The second return value is an optimal first query."""
    all_answers = set.union(*map(set, answers))

    @cache
    def solve(remaining, available):
        worlds = tuple(h for h, budget in enumerate(remaining) if budget >= 0)
        common = set.intersection(all_answers, *(set(answers[h]) for h in worlds))
        if common:
            return 0, None
        best = (inf, None)
        interchangeable = set()
        for idx, q in enumerate(available):
            key = tests[q], costs[q]
            if key in interchangeable:
                continue
            interchangeable.add(key)
            rest = available[:idx] + available[idx+1:]
            child = []
            for y in set(tests[q]):
                after = tuple(max(-1, left - (v != y)) for left, v in zip(remaining, tests[q]))
                if max(after) >= 0:
                    child.append(solve(after, rest)[0])
            # A letter occurring nowhere in the column can only remove more
            # possibilities than any listed response, so cannot be worst.
            cost = costs[q] + max(child)
            if cost < best[0]:
                best = (cost, q)
        return best

    return solve((s,) * len(answers), tuple(range(len(tests))))


def bayes_accuracy(answers, atoms, costs, budget):
    """Each atom is (world, full fixed report vector, prior mass)."""
    atoms = tuple((h, tuple(y), Fraction(w)) for h, y, w in atoms)
    choices = sorted(set.union(*map(set, answers)))

    @cache
    def solve(indices, available, remaining):
        best = max(sum(atoms[j][2] for j in indices if a in answers[atoms[j][0]])
                   for a in choices)
        for i, q in enumerate(available):
            if costs[q] > remaining:
                continue
            groups = {}
            for j in indices:
                groups.setdefault(atoms[j][1][q], []).append(j)
            rest = available[:i] + available[i+1:]
            value = sum(solve(tuple(group), rest, remaining-costs[q]) for group in groups.values())
            best = max(value, best)
        return best

    return solve(tuple(range(len(atoms))), tuple(range(len(costs))), budget) / sum(w for _, _, w in atoms)


def triple_radius(tests):
    minority = [0, 0, 0]
    distinct = 0
    for column in tests:
        if len(set(column)) == 3:
            distinct += 1
        elif len(set(column)) == 2:
            j = next(i for i, x in enumerate(column) if column.count(x) == 1)
            minority[j] += 1
    a,b,c = sorted(minority, reverse=True)
    return max((a+b+distinct+1)//2, (a+b+c+2*distinct+2)//3)


def choose(n, k):
    return comb(n, k) if 0 <= k <= n else 0


def cube_loss(d, t, e, ell):
    """Single forbidden vector, using its distance to observed coordinates."""
    return Fraction(choose(d-t, e-ell), 2**(d-t) * comb(d,e))


def tolerance_loss(d, t, e, flips, radius_allowed):
    """General Hamming tolerance. flips is the submitted candidate's edits."""
    numerator = 0
    for x in range(flips+1):
        for y in range(t-flips+1):
            count = (choose(flips,x) * choose(t-flips,y) *
                     choose(d-t,e-x-y))
            last = sum(choose(d-t,b) for b in range(d-t+1)
                       if flips-x+y+b > radius_allowed)
            numerator += count*last
    return Fraction(numerator, comb(d,e)*2**(d-t))


def excluding(n):
    return tuple(frozenset(range(n)) - {h} for h in range(n))


def checks():
    # Every pairwise distance is 2 on each side, but the joint radii differ.
    failed = [(1,0,0), (0,1,0), (0,0,1)]
    passed = [(0,0,0), (1,1,0), (2,2,0)]
    for code in (failed, passed):
        assert [distance(x,y) for x,y in combinations(code,2)] == [2,2,2]
    assert radius(failed) == 1 and radius(passed) == 2
    binary_four = [(0,0,0,0),(0,1,1,0),(1,0,1,0),(1,1,0,0)]
    binary_unit = [tuple(int(j==i) for j in range(4)) for i in range(4)]
    for code in (binary_four,binary_unit):
        assert all(distance(x,y)==2 for x,y in combinations(code,2))
    assert radius(binary_four)==2 and radius(binary_unit)==1

    kinds = [(1,0,0),(0,1,0),(0,0,1),(0,1,2)]
    triple_count = 0
    for abct in product(range(6),repeat=4):
        if sum(abct) > 5:
            continue
        tests = [abc for abc,n in zip(kinds,abct) for _ in range(n)]
        code = [tuple(col[h] for col in tests) for h in range(3)]
        assert triple_radius(tests) == radius(code)
        triple_count += 1
    assert triple_count == 126

    mixed = []
    for s in (1,2,3):
        tests = ((0,1,2),) + ((1,0,0),)*(2*s-1) + ((0,1,0),)*(2*s-1)
        costs = (1,)*len(tests)
        adaptive, first = exact_adaptive_cost(excluding(3),tests,costs,s)
        fixed = min(len(sub) for sub in subsets(range(len(tests)))
                    if triple_radius([tests[q] for q in sub]) > s)
        assert (adaptive, fixed) == (2*s,2*s+1)
        if s == 1:
            assert fixed_minimum(excluding(3),tests,costs,s)[0] == fixed
        mixed.append((s, fixed, adaptive, first))

    for k in range(2,6):
        for s in range(4):
            optimum = k*s//(k-1)+1
            for n in (optimum-1,optimum):
                assert ((k*max(0,n-s) <= n) == (n < optimum))

    # Exhaustive posterior counting for the vector problem, including zeros.
    cube_checks = 0
    for d in range(1,8):
        for t in range(d+1):
            for e in range(d+1):
                for ell in range(t+1):
                    exact = sum(1 for err in combinations(range(d),e)
                                if tuple(i for i in err if i<t)==tuple(range(ell)))
                    assert Fraction(exact,comb(d,e)*2**(d-t)) == cube_loss(d,t,e,ell)
                    cube_checks += 1
                if t <= e <= d//2:
                    assert min(cube_loss(d,t,e,j) for j in range(t+1)) == cube_loss(d,t,e,t)
    assert cube_loss(6,2,2,2) == Fraction(1,240)
    assert cube_loss(3,1,2,1) == Fraction(1,6)
    tolerance_checks = 0
    for d in (3,4,5):
        for t in range(d+1):
            for e in range(d+1):
                for flips in range(t+1):
                    for rad in {0,d//2,d-1}:
                        outcomes = []
                        for errors in combinations(range(d),e):
                            visible = [(j in errors) ^ (j<flips) for j in range(t)]
                            for fill in product((0,1),repeat=d-t):
                                outcomes.append(sum(visible)+sum(fill)>rad)
                        assert Fraction(sum(outcomes),len(outcomes)) == tolerance_loss(d,t,e,flips,rad)
                        tolerance_checks += 1
                    assert tolerance_loss(d,t,e,flips,d-1) == cube_loss(d,t,e,t-flips)

    # Check the Bayes implementation directly on a persistent full-report prior.
    prior = [(i,(i,i),Fraction(1,3)) for i in range(3)]
    assert bayes_accuracy(excluding(3),prior,(1,1),0) == Fraction(2,3)
    assert bayes_accuracy(excluding(3),prior,(1,1),1) == 1
    return {"three_world_column_configs":triple_count,
            "mixed_rows_s_fixed_adaptive_first":mixed,
            "posterior_comparisons":cube_checks, "general_tolerance_comparisons":tolerance_checks,
            "d6_s2_t2_random_loss":"1/240", "d6_s2_t2_fixed_loss":"1/64"}


if __name__ == "__main__":
    import json
    print(json.dumps(checks(), indent=2))
