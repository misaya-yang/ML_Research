"""Retrospective minimum evidence for certifying U < 0 < W.

With fully known differences, omitting item i in task t lets its equal-weight
contribution rise by a_i = u_t (1 - d_i) / n_t and its weighted contribution
fall by b_i = w_t (1 + d_i) / n_t. Under the independent-box evidence model,
an omitted set S is certifiable iff sum_S a_i < -U and sum_S b_i < W.
Each item that violates either budget alone is mandatory. For any lambda
in [0, 1], a feasible k-item omission has scalar cost strictly below
lambda*(-U) + (1-lambda)*W. Sorting the lambda*a_i + (1-lambda)*b_i costs
of the remaining items makes the cheapest k-item scalar cost exact. Its
first equality or excess excludes that count and every larger count.

The lower bound on verified count holds for every item order, even an order
chosen using the full scores. A feasible omitted set gives an upper bound.
These are properties of the realized table and the box certificate, with no
sampling distribution or prospective interpretation.
"""

from fractions import Fraction
from numbers import Integral
from operator import index


def _exact(value):
    if isinstance(value, Fraction):
        return value
    if isinstance(value, Integral):
        return Fraction(int(value))
    raise TypeError("Item differences and weights must be exact integers or Fractions")


def _probe(costs, a_budget, b_budget, mix):
    complement = 1 - mix
    capacity = mix * a_budget + complement * b_budget
    ranked = sorted((mix * a + complement * b, i) for i, (a, b) in enumerate(costs))
    scalar_sum = Fraction(0)
    first_forbidden_cost = None
    omissions_upper = len(costs)
    for rank, (cost, _) in enumerate(ranked):
        scalar_sum += cost
        if scalar_sum >= capacity:
            omissions_upper = rank
            first_forbidden_cost = scalar_sum
            break

    order = [item for _, item in ranked]
    omitted = []
    a_used = b_used = Fraction(0)
    for item in order:
        a, b = costs[item]
        if a_used + a < a_budget and b_used + b < b_budget:
            omitted.append(item)
            a_used += a
            b_used += b
    proof = {
        "lambda": mix,
        "capacity": capacity,
        "omissions_upper": omissions_upper,
        "first_forbidden_min_cost": first_forbidden_cost,
    }
    return proof, order, tuple(omitted)


def _exact_omissions(costs, order, a_budget, b_budget, limit, incumbent):
    best = incumbent
    chosen = []

    def visit(position, a_used, b_used):
        nonlocal best
        if len(best) == limit or len(chosen) + len(order) - position <= len(best):
            return
        if len(chosen) > len(best):
            best = tuple(chosen)
        if position == len(order):
            return
        item = order[position]
        a, b = costs[item]
        if a_used + a < a_budget and b_used + b < b_budget:
            chosen.append(item)
            visit(position + 1, a_used + a, b_used + b)
            chosen.pop()
        visit(position + 1, a_used, b_used)

    visit(0, Fraction(0), Fraction(0))
    return best


def evidence_floor(task_differences, weights, *, exact_limit=18):
    """Bound the minimum verified count and return a witnessing verified subset.

    Inputs contain the complete oriented differences by task. Weights are
    frozen, sum to one, and lie in [1/(2T), 3/(2T)]. Require an actual strict
    reversal. Item coordinates in both witness sets are zero-based
    (task, item) pairs. Up to exact_limit eligible omissions are searched
    exactly if the dual and greedy bounds differ. Larger cases return their
    certified interval. All score calculations remain rational.
    """
    tasks = tuple(tuple(map(_exact, task)) for task in task_differences)
    weights = tuple(map(_exact, weights))
    exact_limit = index(exact_limit)
    if not tasks or not all(tasks) or len(weights) != len(tasks):
        raise ValueError("Provide nonempty task score lists and aligned weights")
    if exact_limit < 0:
        raise ValueError("exact_limit must be nonnegative")
    if any(not -1 <= score <= 1 for task in tasks for score in task):
        raise ValueError("Item differences must lie in [-1, 1]")
    uniform = Fraction(1, len(tasks))
    if sum(weights) != 1 or any(not uniform / 2 <= w <= 3 * uniform / 2 for w in weights):
        raise ValueError("Weights must sum to one and lie in the frozen task bounds")

    means = [sum(task) / len(task) for task in tasks]
    U = uniform * sum(means)
    W = sum(w * mean for w, mean in zip(weights, means))
    if not U < 0 < W:
        raise ValueError("The complete table must exhibit U < 0 < W")
    a_budget, b_budget = -U, W
    all_items = []
    eligible = []
    costs = []
    for t, (task, w) in enumerate(zip(tasks, weights)):
        scale_a, scale_b = uniform / len(task), w / len(task)
        for i, score in enumerate(task):
            all_items.append((t, i))
            a, b = scale_a * (1 - score), scale_b * (1 + score)
            if a < a_budget and b < b_budget:
                eligible.append((t, i))
                costs.append((a, b))

    # Nine probes evenly spaced in normalized budgets. Each mix below is
    # the equivalent coefficient for the original (unnormalized) costs.
    probes = (
        _probe(costs, a_budget, b_budget, j * b_budget / (j * b_budget + (8 - j) * a_budget))
        for j in range(9)
    )
    dual, order, omitted = next(probes)
    for proof, probe_order, candidate in probes:
        if proof["omissions_upper"] < dual["omissions_upper"]:
            dual, order = proof, probe_order
        if len(candidate) > len(omitted):
            omitted = candidate

    omissions_upper = dual["omissions_upper"]
    exact_search = len(omitted) < omissions_upper and len(eligible) <= exact_limit
    if exact_search:
        omitted = _exact_omissions(costs, order, a_budget, b_budget, omissions_upper, omitted)
        omissions_upper = len(omitted)
    a_omitted = sum((costs[i][0] for i in omitted), Fraction(0))
    b_omitted = sum((costs[i][1] for i in omitted), Fraction(0))
    worst_uniform, worst_weighted = U + a_omitted, W - b_omitted
    if not (a_omitted < a_budget and b_omitted < b_budget and worst_uniform < 0 < worst_weighted):
        raise AssertionError("Internal witness violates a strict certification threshold")
    omitted_items = {eligible[i] for i in omitted}
    lower, upper = len(all_items) - omissions_upper, len(all_items) - len(omitted_items)
    return {
        "min_verified_lower": lower,
        "min_verified_upper": upper,
        "exact": lower == upper,
        "verified_witness": tuple(item for item in all_items if item not in omitted_items),
        "omitted_witness": tuple(sorted(omitted_items)),
        "uniform_gap": U,
        "weighted_gap": W,
        "worst_uniform": worst_uniform,
        "worst_weighted": worst_weighted,
        "mandatory_item_count": len(all_items) - len(eligible),
        "dual": dual,
        "exact_search": exact_search,
    }


def _selfcheck():
    from itertools import combinations, product
    from random import Random

    def worst(tasks, weights, verified):
        upper = []
        lower = []
        for t, task in enumerate(tasks):
            seen = [score for i, score in enumerate(task) if (t, i) in verified]
            unread = len(task) - len(seen)
            upper.append(Fraction(sum(seen) + unread, len(task)))
            lower.append(Fraction(sum(seen) - unread, len(task)))
        return sum(upper) / len(tasks), sum(w * d for w, d in zip(weights, lower))

    def brute(tasks, weights):
        items = [(t, i) for t, task in enumerate(tasks) for i in range(len(task))]
        for size in range(len(items) + 1):
            for selected in combinations(items, size):
                u, w = worst(tasks, weights, set(selected))
                if u < 0 < w:
                    return size
        raise AssertionError("The fixture should reverse")

    w = (Fraction(3, 4), Fraction(1, 4))
    cases = [
        (((Fraction(1, 2),), (-1,) * 4), w),
        (((1,) * 5 + (0, 0), (-1, -1)), w),
        (((Fraction(1, 2),) * 2, (0,) * 3, (-1,) * 2), (Fraction(1, 2), Fraction(1, 3), Fraction(1, 6))),
    ]
    assert evidence_floor(*cases[0])["mandatory_item_count"] == 5
    relaxed = evidence_floor(*cases[1], exact_limit=0)
    exact = evidence_floor(*cases[1])
    assert (relaxed["min_verified_lower"], relaxed["min_verified_upper"]) == (7, 8)
    assert exact["exact_search"] and exact["min_verified_lower"] == 8
    rng = Random(20261129)
    for n_a, n_b in product(range(2, 6), repeat=2):
        for _ in range(8):
            tasks = (
                tuple(Fraction(rng.randint(1, 4), 4) for _ in range(n_a)),
                tuple(Fraction(rng.randint(-4, -1), 4) for _ in range(n_b)),
            )
            items = {(t, i) for t, task in enumerate(tasks) for i in range(len(task))}
            u, weighted = worst(tasks, w, items)
            if u < 0 < weighted:
                cases.append((tasks, w))
    assert len(cases) > 3
    for tasks, weights in cases:
        minimum = brute(tasks, weights)
        for exact_limit in (0, 18):
            result = evidence_floor(tasks, weights, exact_limit=exact_limit)
            assert result["min_verified_lower"] <= minimum <= result["min_verified_upper"]
            if exact_limit:
                assert result["min_verified_lower"] == result["min_verified_upper"] == minimum
            checked = set(result["verified_witness"])
            assert len(checked) == result["min_verified_upper"]
            got = worst(tasks, weights, checked)
            assert got == (result["worst_uniform"], result["worst_weighted"])
            assert got[0] < 0 < got[1]
            proof = result["dual"]
            if proof["first_forbidden_min_cost"] is not None:
                assert proof["first_forbidden_min_cost"] >= proof["capacity"]
    print(f"Passed exhaustive small-panel checks on {len(cases)} synthetic reversals.")


if __name__ == "__main__":
    _selfcheck()
