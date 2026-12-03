"""Exact rational or numerical bounds for partial successor rows in two-step BV."""

from fractions import Fraction as F
from itertools import product


def response(row, t, x):
    c, cp = row["coeff"].get(t, (0, 0))
    return min(cp, row["A"] * x) - row["kappa"] * min(c, row["b"] * x)


def knots(row, t, low, high):
    c, cp = row["coeff"][t]
    points = {low, high}
    if row["b"]:
        points.add(min(high, max(low, c / row["b"])))
    if row["A"]:
        points.add(min(high, max(low, cp / row["A"])))
    return sorted(points)


def upper_hull(points):
    out = []
    for p in points:
        while len(out) >= 2:
            (x0, y0), (x1, y1) = out[-2:]
            # Upper concave slopes must decrease. A tie is safe to combine.
            if (y1 - y0) * (p[0] - x1) > (p[1] - y1) * (x1 - x0):
                break
            out.pop()
        out.append(p)
    return out


def extreme(row, known, cap, sign=1, *, max_nodes=0, bounded=None):
    """Return feasible and outer bounds on max(sign * actual row).

    All coordinates in known, including neutral top IDs, have fixed probabilities.
    Every omitted probability is in [0,cap]. All remaining neutral IDs are one
    capacity variable. max_nodes=0 runs one LP only; None proves the extremum
    by recursively splitting chords at the underlying slope changes.
    """
    if (
        not (0 <= cap <= 1)
        or len(known) > row["vocab"]
        or any(x < 0 or x > 1 for x in known.values())
    ):
        raise ValueError("Invalid response or vocabulary size")
    bounded = bounded or {}
    if set(bounded) & set(known) or any(
        not 0 <= lo <= hi <= 1 for lo, hi in bounded.values()
    ):
        raise ValueError("Incompatible known and bounded probabilities")
    missing = [t for t in row["coeff"] if t not in known]
    unseen_neutral = (
        row["vocab"]
        - len(known)
        - len(missing)
        - sum(t not in row["coeff"] for t in bounded)
    )
    residual = 1 - sum(known.values())
    if unseen_neutral < 0 or residual < 0:
        raise ValueError("Infeasible reported probabilities or tail cap")
    fixed = sign * sum(
        response(row, t, x) for t, x in known.items() if t in row["coeff"]
    )
    limits = {t: bounded.get(t, (0, cap)) for t in missing}
    neutral = object()
    lo_zero = sum(lo for t, (lo, hi) in bounded.items() if t not in row["coeff"])
    hi_zero = (
        sum(hi for t, (lo, hi) in bounded.items() if t not in row["coeff"])
        + unseen_neutral * cap
    )
    if hi_zero:
        limits[neutral] = (lo_zero, hi_zero)

    def relax(box):
        left = residual - sum(lo for lo, _ in box.values())
        if left < 0 or left > sum(hi - lo for lo, hi in box.values()):
            return None
        mass = {t: lo for t, (lo, hi) in box.items()}
        edges = []
        outer = fixed
        for t, (lo, hi) in box.items():
            points = (
                [(lo, 0), (hi, 0)]
                if t is neutral and hi > lo
                else (
                    [(lo, 0)]
                    if t is neutral
                    else [
                        (x, sign * response(row, t, x)) for x in knots(row, t, lo, hi)
                    ]
                )
            )
            hull = upper_hull(points)
            outer += hull[0][1]
            for x, y in zip(hull, hull[1:]):
                size = y[0] - x[0]
                edges.append(((y[1] - x[1]) / size, size, t, x[0], y[0]))
        edges.sort(key=lambda e: -e[0])
        partial = None
        for slope, size, t, lo, hi in edges:
            if not left:
                break
            take = min(size, left)
            mass[t] += take
            outer += slope * take
            left -= take
            if 0 < take < size and t is not neutral:
                partial = (t, lo, hi)
        if left:
            raise ArithmeticError("LP did not exhaust the tail")
        feasible = fixed + sign * sum(
            response(row, t, x) for t, x in mass.items() if t is not neutral
        )
        if feasible == outer:
            return feasible, outer, None
        if partial is None:
            raise ArithmeticError("Missing relaxation chord")
        t, lo, hi = partial
        interior = [x for x in knots(row, t, lo, hi) if lo < x < hi]
        if not interior:
            raise ArithmeticError("Nonlinear interpolation without a breakpoint")
        return feasible, outer, (t, interior[len(interior) // 2])

    nodes = 0

    def search(box):
        nonlocal nodes
        sol = relax(box)
        if sol is None:
            return None
        feasible, outer, pivot = sol
        if pivot is None or (max_nodes is not None and nodes >= max_nodes):
            return feasible, outer
        nodes += 1
        t, mid = pivot
        lo, hi = box[t]
        children = [search({**box, t: (x, y)}) for x, y in [(lo, mid), (mid, hi)]]
        usable = [c for c in children if c is not None]
        return max([feasible] + [c[0] for c in usable]), max(c[1] for c in usable)

    result = search(limits)
    if result is None:
        raise ValueError("No feasible completion")
    return result


def exact_interval(row, known, cap):
    low = extreme(row, known, cap, -1, max_nodes=None)
    high = extreme(row, known, cap, 1, max_nodes=None)
    assert low[0] == low[1] and high[0] == high[1]
    return -low[1], high[1]


def toy_cases():
    row = {
        "vocab": 3,
        "b": F(1, 4),
        "A": F(1, 2),
        "kappa": F(21, 20),
        "coeff": {0: (F(0), F(1, 8)), 1: (F(0), F(1, 8))},
    }
    bounds = exact_interval(row, {2: F(3, 4)}, F(3, 4))
    assert bounds == (F(1, 8), F(1, 8))
    results = []
    for weights, goal in [((2, 4, 6), 5), ((2, 3, 6), 5), ((2, 3, 4, 6), 7)]:
        w = sum(weights)
        b = F(1, 2)
        A = F(21, 20) * b
        row = {
            "vocab": len(weights) + 2,
            "b": b,
            "A": A,
            "kappa": F(21, 20),
            "coeff": {
                i: (b * F(z, 22 * w), A * F(z, 11 * w)) for i, z in enumerate(weights)
            },
        }
        assert sum(d - c for c, d in row["coeff"].values()) == A - b
        rem = F(goal, 11 * w)
        known = {len(weights): 1 - rem}
        feasible, outer = extreme(row, known, 1 - rem, 1)
        lo, hi = exact_interval(row, known, 1 - rem)
        has = any(
            sum(x * y for x, y in zip(bits, weights)) == goal
            for bits in product(range(2), repeat=len(weights))
        )
        assert (hi == A * rem / 2) == has and outer == A * rem / 2 and feasible <= hi
        results.append(
            {
                "weights": weights,
                "goal": goal,
                "target": str(A * rem / 2),
                "lp_outer": str(outer),
                "attained_upper": str(hi),
                "attained_lower": str(lo),
                "subset_exists": has,
            }
        )
    return {
        "shared_budget_counterexample": list(map(str, bounds)),
        "subset_sum": results,
    }
