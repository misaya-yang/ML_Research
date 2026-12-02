"""Check the moment game by optimizing the probabilities of raw observations."""

import json
from math import isclose, sqrt

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix


CASES = [
    ("self_random_vote", 0.4, 0.625, 0.0),
    ("self_clipped", 0.5, 0.4, 0.0),
    ("self_kink", 0.5, 0.5, 0.0),
    ("external_only", 0.25, 0.36, 0.5),
    ("external_threshold", 0.3, 0.36, 0.5),
    ("two_interior_radii", 0.5, 0.4, 0.5),
    ("radius_saturates", 0.58, 0.616, 0.5),
    ("radius_transition", 0.55, 0.55, 0.5),
    ("copy_counterexample", 0.5, 0.625, 0.5),
    ("constant_self_margin", 0.6, 0.36, 0.5),
    ("unit_radius", 0.55, 1.0, 0.4),
    ("unguided_grid", 0.438, 0.321, 0.23),
]


def prediction(a, b, c, radius):
    """Return theorem accuracy and probability of following the self sign."""
    if a <= c * sqrt(b):
        return (1 + c) / 2, np.zeros_like(radius)
    if isclose(a * a, b):
        return 1.0, (radius > 0).astype(float)
    if b == 1:
        return (1 + a) / 2, np.ones_like(radius)
    if a >= b:
        advantage = (a * a / b + c) / (1 + c)
        slope = 2 * a / ((1 + c) * b)
    elif c == 0:
        advantage, slope = a, 1.0
    else:
        discriminant = 4 * (1 - a) * (b - a) + c * c * (1 - b) ** 2
        weight = (2 * a - c * c * (1 + b) - c * sqrt(discriminant)) / (2 * (1 - c * c))
        advantage = c + (1 - c) * weight
        small_radius = sqrt((b - weight) / (1 - weight))
        slope = (1 - c) / (1 - c * (1 + small_radius ** 2) / (2 * small_radius))
    return (1 + advantage) / 2, np.minimum(slope * radius, 1.0)


def solve_grid(a, b, c, n, mode, fixed_rule=False):
    """Minimize Bayes accuracy over signed-margin masses indexed by t (and v).

    At each observed (x,w) the epigraph variable exceeds both joint masses
    P(H=h,X=x,W=w). Their maximum is the contribution to Bayes accuracy.
    A second LP can instead minimize the actual accuracy of a specified rule.
    """
    grid = np.arange(-n, n + 1) / n
    independent = mode == "independent"
    states = [(i, v) for i in range(len(grid)) for v in ((0,) if independent else (-1, 1))]
    n_states = len(states)
    n_outputs = 2 * len(grid)
    dimension = n_states if fixed_rule else n_states + n_outputs
    _, trust_self = prediction(a, b, c, np.abs(grid))
    equalities = np.zeros((3 if independent else 4, dimension))
    objective = np.zeros(dimension)
    rows, cols, values, bounds = [], [], [], []

    def coefficient(row, col, value):
        rows.append(row)
        cols.append(col)
        values.append(value)

    for column, (i, fixed_v) in enumerate(states):
        t = grid[i]
        equalities[:3, column] = [1, t, t * t]
        if not independent:
            equalities[3, column] = fixed_v
        for h in (-1, 1):
            x_index = i if h == 1 else len(grid) - 1 - i
            for v in ((-1, 1) if independent else (fixed_v,)):
                w = h * v
                mass = (1 + v * c) / 4 if independent else 0.5
                if fixed_rule:
                    self_hit = 0.5 if t == 0 else float(t > 0)
                    chance = trust_self[i] * self_hit + (1 - trust_self[i]) * (w == h)
                    objective[column] += mass * chance
                else:
                    observation = x_index * 2 + int(w == 1)
                    row = observation * 2 + int(h == 1)
                    coefficient(row, column, mass)

    if not fixed_rule:
        objective[n_states:] = 1
        for observation in range(n_outputs):
            for which_h in range(2):
                coefficient(2 * observation + which_h, n_states + observation, -1)
        bounds = [0.0] * (2 * n_outputs)

    if mode == "covariance":
        row = len(bounds)
        for column, (i, v) in enumerate(states):
            coefficient(row, column, trust_self[i] * (v - c))
        bounds.append(0.0)
    matrix = None
    if bounds:
        matrix = coo_matrix((values, (rows, cols)), shape=(len(bounds), dimension)).tocsr()
    solution = linprog(objective, A_eq=equalities, b_eq=[1, a, b] if independent else [1, a, b, c],
                       A_ub=matrix, b_ub=bounds or None, method="highs")
    if not solution.success:
        raise RuntimeError(solution.message)
    return float(solution.fun)


def main():
    checks = []
    for name, a, b, c in CASES:
        target, _ = prediction(a, b, c, np.array([0.0]))
        marginal_target = (1 + max(a, a * a / b, c)) / 2
        item = {"name": name, "a": a, "b": b, "c": c, "formula": target,
                "marginal_formula": marginal_target, "grids": []}
        for n in (50, 100):
            row = {"signed_margin_points": 2 * n + 1}
            for mode in ("independent", "covariance", "marginals_only"):
                row[mode] = solve_grid(a, b, c, n, mode)
            row["fixed_rule_covariance"] = solve_grid(a, b, c, n, "covariance", fixed_rule=True)
            item["grids"].append(row)
        checks.append(item)

    errors = {}
    for mode in ("independent", "covariance", "marginals_only", "fixed_rule_covariance"):
        key = "marginal_formula" if mode == "marginals_only" else "formula"
        differences = [case["grids"][-1][mode] - case[key] for case in checks]
        errors[mode] = {"min_signed": min(differences), "max_absolute": max(map(abs, differences))}
        assert min(differences) >= -1e-7 and max(differences) <= 1e-3
    print(json.dumps({"method": "raw finite-alphabet observation LP", "cases": checks,
                      "finest_grid_errors": errors}, indent=2))


if __name__ == "__main__":
    main()
