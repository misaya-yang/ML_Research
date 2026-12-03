"""Symmetric-polynomial audit of eight-leaf recursive agreement trees."""

import argparse
from collections import Counter
from functools import cache
import json
from math import factorial, prod
from pathlib import Path


@cache
def trees(n):
    if n == 1:
        return (1,)
    out = []
    for a in range(1, n // 2 + 1):
        b = n - a
        for i, left in enumerate(trees(a)):
            for j, right in enumerate(trees(b)):
                if a != b or i <= j:
                    out.append((left, right))
    return tuple(out)


@cache
def size(t):
    return 1 if t == 1 else size(t[0]) + size(t[1])


def larger_first(t):
    if t == 1:
        return t
    left, right = map(larger_first, t)
    return (left, right) if size(left) >= size(right) else (right, left)


@cache
def path_siblings(t):
    if t == 1:
        return ((),)
    a, b = t
    return tuple((size(b),) + p for p in path_siblings(a)) + tuple(
        (size(a),) + p for p in path_siblings(b)
    )


def partition(values):
    return tuple(sorted(values, reverse=True))


@cache
def merge(a, b):
    return partition(a + b)


def add_product(result, a, b, sign=1):
    for la, ca in a.items():
        for lb, cb in b.items():
            result[merge(la, lb)] += sign * ca * cb


def clean(c):
    return {key: value for key, value in c.items() if value}


@cache
def monomial_expansion(lam):
    """Power-sum product in ordinary monomial symmetric functions."""
    if not lam:
        return {(): 1}
    exponent = lam[0]
    result = Counter()
    for old, value in monomial_expansion(lam[1:]).items():
        result[merge(old, (exponent,))] += (old.count(exponent) + 1) * value
        for part in set(old):
            reduced = list(old)
            reduced.remove(part)
            new_part = exponent + part
            new = merge(tuple(reduced), (new_part,))
            result[new] += (old.count(new_part) + 1) * value
    return dict(result)


def to_monomials(poly):
    result = Counter()
    for lam, coefficient in poly.items():
        for key, value in monomial_expansion(lam).items():
            result[key] += coefficient * value
    return clean(result)


@cache
def denominator(t):
    # Source normalization is P_1=1; retain the formal P_1 in every grade.
    if t == 1:
        return ({(): 1},)
    left, right = t
    a, b = size(left), size(right)
    result = [Counter() for _ in range(a + b + 1)]
    for i, first in enumerate(denominator(left)):
        for j, second in enumerate(denominator(right)):
            add_product(result[i + j], first, second)
    result[a + b][(a + b,)] += 1
    result[a + b][merge((a,), (b,))] -= 1
    return tuple(clean(row) for row in result)


def success(t, extra):
    """CDF times P_1 padding, with its common P_8 factor removed."""
    den = denominator(t)
    mass = [{(): 1}]
    cumulative = {(): 1}
    for step in range(1, extra + 1):
        next_mass = Counter()
        for j in range(2, min(len(den) - 1, step) + 1):
            add_product(next_mass, den[j], mass[step - j], -1)
        mass.append(clean(next_mass))
        cumulative = Counter({merge(key, (1,)): val for key, val in cumulative.items()})
        cumulative.update(mass[-1])
    return cumulative


def rewind_edges(t, start, edges):
    if t == 1:
        return
    a, b = map(size, t)
    rewind_edges(t[0], start, edges)
    rewind_edges(t[1], start+a, edges)
    # A failed agreement on these children has unnormalized mass P_a P_b-P_(a+b).
    edges[start+a+b-1].append((start, {merge((a,), (b,)): 1, (a+b,): -1}))


def numerator(t, balanced):
    pulse = Counter()
    result = []
    for j in range(8):
        pulse = Counter({merge(key, (1,)): val for key, val in pulse.items()})
        pulse.update(denominator(t)[j])
        pulse.subtract(denominator(balanced)[j])
        pulse = Counter(clean(pulse))
        result.append(pulse.copy())
    return result


def certificate_rows(t, balanced):
    """Return every early exit and the eight surviving states after scan 12."""
    edges = [[] for _ in range(8)]
    rewind_edges(larger_first(t), 0, edges)
    impulses = numerator(t, balanced)
    highest = Counter(denominator(t)[8])
    highest.subtract(denominator(balanced)[8])
    highest.update({merge(key, (1,)): val for key, val in impulses[-1].items()})
    assert not clean(highest), "numerator is not a polynomial of degree at most seven"
    state = [Counter() for _ in edges]
    rows = {}
    for j in range(13):
        if j < len(impulses):
            state[0].update(impulses[j])
        if j == 12:
            break
        next_state = [Counter() for _ in edges]
        for i, poly in enumerate(state):
            poly = clean(poly)
            if i+1 < len(edges):
                next_state[i+1].update(poly)
            else:
                rows[f"exit_{j+1}"] = to_monomials(poly)
            for target, weight in edges[i]:
                add_product(next_state[target], poly, weight)
        state = next_state
    rows.update({f"state_{i}": to_monomials(clean(s)) for i,s in enumerate(state)})
    return rows


@cache
def dominates(lam, mu):
    if len(lam) != len(mu) or sum(lam) != sum(mu):
        return False
    return all(sum(lam[:j]) >= sum(mu[:j]) for j in range(1, len(lam)+1))


@cache
def by_unit_transfers(lam, mu):
    """Constructively check the pairwise symmetric AM-GM step for each witness."""
    if lam == mu:
        return True
    if not dominates(lam, mu):
        return False
    for i, x in enumerate(lam):
        for j in range(i+1, len(lam)):
            if x-lam[j] >= 2:
                neighbor = list(lam)
                neighbor[i] -= 1
                neighbor[j] += 1
                if by_unit_transfers(partition(neighbor), mu):
                    return True
    return False


@cache
def normalized_count(lam):
    return factorial(len(lam)) // prod(factorial(v) for v in Counter(lam).values())


def muirhead_transfers(row):
    # Transfer normalized coefficients from majorizing partitions to deficits.
    # Residual augmenting paths make the resulting bipartite flow exact.
    supply = {k: v*normalized_count(k) for k,v in row.items() if v > 0}
    demand = {k: -v*normalized_count(k) for k,v in row.items() if v < 0}
    if not demand:
        return []
    assert supply
    src, sink = "source", "sink"
    residual = {}
    def edge(a, b, capacity):
        residual.setdefault(a, {})[b] = capacity
        residual.setdefault(b, {})[a] = 0
    for a, capacity in supply.items():
        for b, required in demand.items():
            if dominates(a,b):
                edge(a,b,min(capacity,required))
        edge(src,a,capacity)
    for b, required in demand.items():
        edge(b,sink,required)
    remaining = sum(demand.values())
    while remaining:
        reached = {src: None}
        queue = [src]
        for a in queue:
            for b, capacity in residual[a].items():
                if capacity > 0 and b not in reached:
                    reached[b] = a
                    queue.append(b)
            if sink in reached:
                break
        if sink not in reached:
            raise AssertionError("normalized monomial deficit could not be covered")
        b = sink
        transfer = remaining
        while b != src:
            a = reached[b]
            transfer = min(transfer,residual[a][b])
            b = a
        b = sink
        while b != src:
            a = reached[b]
            residual[a][b] -= transfer
            residual[b][a] += transfer
            b = a
        remaining -= transfer
    return [(a,b,residual[b][a]) for a in sorted(supply) for b in sorted(demand)
            if residual[b].get(a,0) > 0]


def verify_transfers(row, transfers):
    """Verify a supplied witness independently of search or max-flow logic."""
    balance = {k: v*normalized_count(k) for k,v in row.items()}
    for larger, smaller, amount in transfers:
        a, b = tuple(larger), tuple(smaller)
        assert a != b and by_unit_transfers(a,b) and isinstance(amount,int) and amount > 0
        balance[a] -= amount
        balance[b] += amount
    assert all(value >= 0 for value in balance.values())


def describe(tree):
    if tree == 1:
        return "1"
    return "(" + describe(tree[0]) + "," + describe(tree[1]) + ")"


def run(path, generate, cap):
    universe = trees(8)
    balanced = universe[-1]
    assert len(universe) == 23 and path_siblings(balanced) == ((4,2,1),)*8
    reference_cost = Counter(partition(z) for z in path_siblings(balanced))
    reference_cdf = Counter(success(balanced, cap-8)) if cap else None
    saved = {} if generate else json.loads(path.read_text())
    for tree in universe[:-1]:
        name = describe(tree)
        cost = Counter(partition(z) for z in path_siblings(tree))
        cost.subtract(reference_cost)
        rows = certificate_rows(tree, balanced)
        rows["mean"] = to_monomials(clean(cost))
        if generate:
            saved[name] = {key: muirhead_transfers(row) for key,row in rows.items()
                           if any(value < 0 for value in row.values())}
        assert set(saved[name]) <= set(rows)
        for key,row in rows.items():
            verify_transfers(row, saved[name].get(key,[]))
        if cap:
            gap = reference_cdf.copy()
            gap.subtract(success(tree, cap-8))
            # The independent budget-32 check works even without majorization.
            assert all(value >= 0 for value in to_monomials(clean(gap)).values())
    assert set(saved) == {describe(t) for t in universe[:-1]}
    if generate:
        with path.open("x") as f:
            json.dump(saved, f, separators=(",",":"), sort_keys=True)
            f.write("\n")
    entries = sum(len(flow) for row in saved.values() for flow in row.values())
    print(f"22 trees, all budgets and means verified; {entries} majorization transfers")
    if cap:
        print(f"Budget {cap} also verified directly in monomial coefficients")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cap", type=int, choices=[32], help="also run the budget-32 check")
    parser.add_argument("--certificate", type=Path,
                        default=Path(__file__).with_name("certificate.json"))
    parser.add_argument("--generate", action="store_true", help="write to a new certificate file")
    args = parser.parse_args()
    run(args.certificate, args.generate, args.cap)
