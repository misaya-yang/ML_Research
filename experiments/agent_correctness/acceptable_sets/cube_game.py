"""Exact maximin submission on a binary contract. Stdlib, small finite games only."""

import argparse
from fractions import Fraction as F
from itertools import combinations
import json
from math import comb, lcm
from random import Random

from check import bayes_accuracy, tolerance_loss


def solve_linear(equations):
    """Gauss-Jordan elimination of a square augmented matrix over rationals."""
    a = [list(map(F, row)) for row in equations]
    n = len(a)
    for j in range(n):
        pivot = next((i for i in range(j, n) if a[i][j]), None)
        if pivot is None:
            return None
        a[j], a[pivot] = a[pivot], a[j]
        a[j] = [x / a[j][j] for x in a[j]]
        for i in range(n):
            if i != j and a[i][j]:
                a[i] = [x - a[i][j] * y for x, y in zip(a[i], a[j])]
    return [row[-1] for row in a]


def maxmin(payoffs):
    """Maximize the smallest expected column payoff; enumerate simplex vertices."""
    n, m = len(payoffs), len(payoffs[0])
    best = None
    for size in range(1, min(n, m) + 1):
        for support in combinations(range(n), size):
            for tight in combinations(range(m), size):
                eq = [[1] * size + [0, 1]]
                eq.extend([payoffs[i][j] for i in support] + [-1, 0] for j in tight)
                solution = solve_linear(eq)
                if solution is None or min(solution[:-1]) < 0:
                    continue
                value = solution[-1]
                if best is not None and value <= best[0]:
                    continue
                weights = [F(0)] * n
                for i, w in zip(support, solution[:-1]):
                    weights[i] = w
                if all(sum(p * row[j] for p, row in zip(weights, payoffs)) >= value
                       for j in range(m)):
                    best = value, weights
    if best is None:
        raise ArithmeticError("No feasible vertex found")
    return best


def fault_laws(d, limit, hard):
    """Extreme laws on the number of faults: support bound or first-moment bound."""
    laws = []
    for e in range(d + 1):
        if e <= limit:
            laws.append(tuple(F(j == e) for j in range(d + 1)))
    if not hard:
        for lo in range(d + 1):
            for hi in range(lo + 1, d + 1):
                if lo < limit < hi:
                    high_mass = F(limit - lo, hi - lo)
                    laws.append(tuple((1 - high_mass) * (j == lo) + high_mass * (j == hi)
                                      for j in range(d + 1)))
    return laws


def solve_game(d, t, radius, limit, hard, tree=False):
    laws = fault_laws(d, limit, hard)
    success = [[1 - tolerance_loss(d, t, e, flips, radius) for e in range(d + 1)]
               for flips in range(t + 1)]
    game = [[sum(p * v for p, v in zip(law, row)) for law in laws] for row in success]
    value, policy = maxmin(game)
    opposite, mixing = maxmin([[-v for v in col] for col in zip(*game)])
    assert value == -opposite
    worst = [sum(w * law[e] for w, law in zip(mixing, laws)) for e in range(d + 1)]
    result = dict(d=d, t=t, acceptable_radius=radius,
                  fault_contract="hard" if hard else "conditional_marginals",
                  maximum_errors=str(limit) if hard else None,
                  maximum_source_error=None if hard else str(limit / d),
                  optimal_success=str(value), flip_count_policy=list(map(str, policy)),
                  least_favourable_fault_count=list(map(str, worst)))
    if tree:
        # The baseline sees only the paid coordinates at decision time. The
        # prior, including its nuisance noise, is supplied to its offline planner.
        answers = [{a for a in range(1 << d) if (a ^ g).bit_count() <= radius}
                   for g in range(1 << d)]
        atoms = [(g, tuple(((g ^ mask) >> j) & 1 for j in range(d)),
                  worst[mask.bit_count()] / (2**d * comb(d, mask.bit_count())))
                 for g in range(1 << d) for mask in range(1 << d) if worst[mask.bit_count()]]
        benchmark = bayes_accuracy(answers, atoms, [1] * d, t)
        assert benchmark == value
        result["full_adaptive_tree_success_on_least_favourable_prior"] = str(benchmark)
    return result


def choose_candidate(d, t, flip_count_policy, read_source, rng):
    """Submit an integer bit vector, using only t distinct paid read_source(i) calls."""
    weights = list(map(F, flip_count_policy))
    if not (0 <= t <= d and len(weights) == t + 1 and min(weights) >= 0 and sum(weights) == 1):
        raise ValueError("Invalid budget or flip-count distribution")
    unit = lcm(*(w.denominator for w in weights))
    ticket = rng.randrange(unit)
    for flips, w in enumerate(weights):
        ticket -= int(unit * w)
        if ticket < 0:
            break
    seen = rng.sample(range(d), t)
    invert = set(rng.sample(seen, flips))
    candidate = rng.getrandbits(d)
    for i in seen:
        answer = read_source(i)
        if answer not in (0, 1):
            raise ValueError("A queried family must return a bit")
        bit = answer ^ (i in invert)
        candidate = (candidate & ~(1 << i)) | (bit << i)
    return candidate


def full_strict(d, alpha):
    """Exact saddle strategies for a single correct candidate, all d sources read."""
    if d < 1 or not 0 <= alpha <= 1:
        raise ValueError("Invalid source dimension or marginal")
    mu = d * F(alpha)
    shells = [comb(d, h) for h in range(d + 1)]
    value, slope = F(1, 2**d), None
    for j in range(1, d + 1):
        norm = sum((j - h) * shells[h] for h in range(j))
        bound = (j - mu) / norm
        if bound > value:
            value, slope = bound, j
    if slope is None:
        policy = [F(n, 2**d) for n in shells]
    else:
        mass = [max(0, slope - h) * n for h, n in enumerate(shells)]
        policy = [F(x, sum(mass)) for x in mass]
    # Least costly contract noise subject to at most 'value' per individual
    # mask. Exchangeability within each shell gives every source the same risk.
    left = F(1)
    worst = []
    for n in shells:
        w = min(left, value * n)
        worst.append(w)
        left -= w
    assert left == 0 and sum(w * h for h, w in enumerate(worst)) <= mu
    assert max(w / n for w, n in zip(worst, shells)) == value
    assert sum(p * w / n for p, w, n in zip(policy, worst, shells)) == value
    return {"d": d, "maximum_source_error": str(alpha), "optimal_success": str(value),
            "flip_count_policy": list(map(str, policy)), "least_favourable_fault_count": list(map(str, worst))}


def checks():
    cases = []
    for radius in (0, 1, 2):
        for t in range(4):
            for hard in (True, False):
                case = solve_game(3, t, radius, F(1), hard, tree=True)
                value = F(case["optimal_success"])
                if radius == 2:
                    expected = (F(7, 8), F(11, 12), F(1), F(1)) if hard else (
                        F(7, 8), F(11, 12), F(11, 12), F(11, 12))
                    assert value == expected[t]
                if radius == 0 and t == 3:
                    assert value == (F(1, 4) if hard else F(1, 5))
                if hard:
                    assert (value == 1) == (radius >= 3 - t + min(1, t))
                cases.append(case)
    cases.extend([solve_game(3, 1, 2, F(2), True),
                  solve_game(6, 2, 5, F(2), True),
                  solve_game(6, 2, 5, F(2), False)])
    assert [F(1) - F(x["optimal_success"]) for x in cases[-3:]] == [F(1, 8), F(1, 240), F(1, 96)]
    # Every seed is a valid submission, even on a fixed, nonexchangeable fault.
    # This check exercises the online action, not a Monte Carlo value estimator.
    rng = Random(416)
    for g in range(8):
        for error in (0, 1, 2, 4):
            for _ in range(4):
                seen = []
                def read(i):
                    seen.append(i)
                    return ((g ^ error) >> i) & 1
                submitted = choose_candidate(3, 2, [1, 0, 0], read, rng)
                assert len(seen) == len(set(seen)) == 2 and (submitted ^ g).bit_count() <= 2
    strict = [full_strict(d, alpha) for d in range(1, 7)
              for alpha in sorted({F(0), F(1, 2*d), F(1, d), F(1, 3), F(1, 2), F(2, 3)})]
    for row in strict:
        d = row["d"]
        if d <= 3:
            general = solve_game(d, d, 0, d * F(row["maximum_source_error"]), False)
            assert row["optimal_success"] == general["optimal_success"]
    hard_paths = []
    for d in range(2, 6):
        path = []
        for t in range(d + 1):
            predicted = F(d - t, d * 2**(d - t)) if t < d else F(1, d + 1)
            assert F(solve_game(d, t, 0, F(1), True)["optimal_success"]) == predicted
            path.append(str(predicted))
        hard_paths.append({"d": d, "success_at_each_budget": path})
    return {"cases": cases, "full_tree_cross_checks": 24, "integer_policy_checks": 128,
            "single_correct_hard_one_fault": hard_paths, "single_correct_full_budget_marginals": strict}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", help="Optional new JSON file; defaults to stdout")
    args = parser.parse_args()
    data = json.dumps(checks(), indent=2) + "\n"
    if args.out:
        with open(args.out, "x") as out:
            out.write(data)
    else:
        print(data, end="")
