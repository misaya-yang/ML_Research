"""Exact certification of a fixed-direction reversal from partial item totals."""

from decimal import Decimal
from fractions import Fraction
from numbers import Integral
from operator import index


def _fraction(value):
    if isinstance(value, Integral):
        return Fraction(int(value))
    if isinstance(value, (Fraction, str)):
        return Fraction(value)
    if isinstance(value, Decimal) and value.is_finite():
        return Fraction(value)
    raise TypeError("Use integers, fractions, or exact decimal strings/Decimals; floats are ambiguous")


def _weighted(means, weights):
    return sum(weight * mean for weight, mean in zip(weights, means))


def _maximizer(lower, upper, weights):
    """Maximize the weighted gap under sum(means) <= 0."""
    budget = -sum(lower)
    if budget < 0:
        return None
    means = list(lower)
    for task in sorted(range(len(weights)), key=weights.__getitem__, reverse=True):
        increase = min(budget, upper[task] - lower[task])
        means[task] += increase
        budget -= increase
        if budget == 0:
            break
    return tuple(means)


def _witness(means, totals, missing, sums, weights):
    if means is None:
        return None
    return {
        "task_means": means,
        "unverified_fill": tuple(
            (n * mean - recorded) / rest if rest else None
            for n, rest, recorded, mean in zip(totals, missing, sums, means)
        ),
        "uniform_gap": sum(means) / len(means),
        "weighted_gap": _weighted(means, weights),
    }


def certify(total_counts, verified_counts, verified_sums, weights):
    """Classify U < 0 < W over all independent-box completions.

    Task order aligns the four inputs. The sums are already in the chosen
    direction. Scores and weights must be exact rationals, finite Decimals,
    or strings giving exact decimals or ratios. Each task has a positive
    total count. U uses uniform weights and W uses the supplied normalized
    weights in [1/(2T), 3/(2T)].

    A witness fills every unverified item in a task with that task's
    unverified_fill value. None means that the task has no unverified items.
    """
    totals = tuple(map(index, total_counts))
    observed = tuple(map(index, verified_counts))
    sums = tuple(map(_fraction, verified_sums))
    weights = tuple(map(_fraction, weights))
    tasks = len(totals)
    if not tasks or not (tasks == len(observed) == len(sums) == len(weights)):
        raise ValueError("Give four nonempty sequences on the same task axis")
    if any(n < 1 or not 0 <= k <= n for n, k in zip(totals, observed)):
        raise ValueError("Require positive totals and verified counts between zero and total")
    if any(abs(value) > count for value, count in zip(sums, observed)):
        raise ValueError("A verified difference sum must be between minus count and count")
    weight_min, weight_max = Fraction(1, 2 * tasks), Fraction(3, 2 * tasks)
    if sum(weights) != 1 or any(not weight_min <= weight <= weight_max for weight in weights):
        raise ValueError("Weights must sum to one and satisfy the specified task bounds")

    missing = tuple(n - k for n, k in zip(totals, observed))
    lower = tuple((value - gap) / n for value, gap, n in zip(sums, missing, totals))
    upper = tuple((value + gap) / n for value, gap, n in zip(sums, missing, totals))
    uniform_lower, uniform_upper = sum(lower) / tasks, sum(upper) / tasks
    weighted_lower, weighted_upper = _weighted(lower, weights), _weighted(upper, weights)

    closed_maximizer = _maximizer(lower, upper, weights)
    closed_max = None if closed_maximizer is None else _weighted(closed_maximizer, weights)
    reversal_means = None
    if uniform_lower < 0 and closed_max is not None and closed_max > 0:
        reversal_means = closed_maximizer
        if sum(reversal_means) == 0:
            # Move toward lower, which has strict negative uniform gap.
            portion = closed_max / (2 * (closed_max + abs(weighted_lower)))
            reversal_means = tuple(
                (1 - portion) * best + portion * low
                for best, low in zip(reversal_means, lower)
            )

    nonreversal_means = None
    if uniform_upper >= 0:
        nonreversal_means = upper
    elif weighted_lower <= 0:
        nonreversal_means = lower

    if reversal_means is None:
        status = "excluded"
    elif nonreversal_means is None:
        status = "certified"
    else:
        status = "undetermined"
    return {
        "status": status,
        "uniform_bounds": (uniform_lower, uniform_upper),
        "weighted_bounds": (weighted_lower, weighted_upper),
        "max_weighted_at_nonpositive_uniform": closed_max,
        "reversal_witness": _witness(reversal_means, totals, missing, sums, weights),
        "nonreversal_witness": _witness(nonreversal_means, totals, missing, sums, weights),
    }


def _check_witness(result, totals, observed, sums, weights):
    for key, must_reverse in (("reversal_witness", True), ("nonreversal_witness", False)):
        witness = result[key]
        if witness is None:
            assert result["status"] == ("excluded" if must_reverse else "certified")
            continue
        for n, k, s, mean, fill in zip(
            totals, observed, sums, witness["task_means"], witness["unverified_fill"]
        ):
            s = _fraction(s)
            if k == n:
                assert fill is None and mean * n == s
            else:
                assert -1 <= fill <= 1 and mean * n == s + (n - k) * fill
        means = witness["task_means"]
        assert witness["uniform_gap"] == sum(means) / len(means)
        assert witness["weighted_gap"] == _weighted(means, tuple(map(_fraction, weights)))
        assert (witness["uniform_gap"] < 0 < witness["weighted_gap"]) == must_reverse


def _selfcheck():
    from random import Random

    from scipy.optimize import linprog

    w = (Fraction(3, 4), Fraction(1, 4))
    tiny = Fraction(1, 10**60)
    near_sums = (Fraction(100, 8), Fraction(-3 * 83, 8))
    cases = [
        ((1, 1), (0, 0), (0, 0), w, "undetermined"),
        ((1, 1), (0, 0), (0, 0), ("1/2", "1/2"), "excluded"),
        ((1, 10), (1, 9), ("0.6", -9), w, "certified"),
        ((1, 5), (1, 4), ("0.6", -4), w, "undetermined"),
        ((1, 1), (1, 1), (1, -1), w, "excluded"),
        ((1, 1), (1, 1), ("1/3", -1), w, "excluded"),
        ((1, 1), (1, 1), (tiny, -2 * tiny), w, "certified"),
        ((101, 83), (100, 83), near_sums, w, "undetermined"),
        ((101, 83), (101, 83), (near_sums[0] + Fraction(1, 4), near_sums[1]), w, "certified"),
        ((101, 83), (101, 83), near_sums, w, "excluded"),
        ((1, 1), (1, 0), ("-1/4", 0), w, "excluded"),
        ((2, 1), (1, 0), (-1, 0), w, "excluded"),
    ]
    for totals, observed, sums, weights, status in cases:
        result = certify(totals, observed, sums, weights)
        assert result["status"] == status
        _check_witness(result, totals, observed, sums, weights)
    assert certify(*cases[-2][:4])["weighted_bounds"][1] > 0
    assert certify(*cases[-1][:4])["max_weighted_at_nonpositive_uniform"] == 0

    rng = Random(20261129)
    checks = 128
    for _ in range(checks):
        tasks = rng.randint(2, 8)
        totals = [rng.randint(1, 7) for _ in range(tasks)]
        observed = [rng.randint(0, n) for n in totals]
        sums = [sum(Fraction(rng.randint(-4, 4), 4) for _ in range(k)) for k in observed]
        weights = [Fraction(1, tasks)] * tasks
        order = rng.sample(range(tasks), tasks)
        for a, b in zip(order[::2], order[1::2]):
            step = Fraction(rng.randint(0, 4), 8 * tasks)
            weights[a] += step
            weights[b] -= step
        result = certify(totals, observed, sums, weights)
        _check_witness(result, totals, observed, sums, weights)

        # Independent LP maximizes slack in both strict inequalities.
        box = [
            ((float(s) - (n - k)) / n, (float(s) + (n - k)) / n)
            for n, k, s in zip(totals, observed, sums)
        ]
        u = [1 / tasks] * tasks
        w_float = list(map(float, weights))
        slack = linprog(
            [0] * tasks + [-1],
            A_ub=[u + [1], [-x for x in w_float] + [1]],
            b_ub=[0, 0],
            bounds=box + [(None, None)],
            method="highs",
        )
        upper_u = linprog([-v for v in u], bounds=box, method="highs")
        lower_w = linprog(w_float, bounds=box, method="highs")
        assert slack.success and upper_u.success and lower_w.success
        if slack.x[-1] <= 1e-9:
            expected = "excluded"
        elif -upper_u.fun < -1e-9 and lower_w.fun > 1e-9:
            expected = "certified"
        else:
            expected = "undetermined"
        assert result["status"] == expected, (result, expected)
    print(f"Passed {len(cases)} exact edge cases and {checks} synthetic LP comparisons.")


def _main():
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "input_json", nargs="?",
        help="JSON object with total_counts, verified_counts, verified_sums and weights. Omit for selfcheck.",
    )
    args = parser.parse_args()
    if args.input_json is None:
        _selfcheck()
        return
    try:
        with open(args.input_json, encoding="utf-8") as source:
            inputs = json.load(source, parse_float=Decimal)
        result = certify(**inputs)
    except (OSError, TypeError, ValueError, ZeroDivisionError) as error:
        parser.error(str(error))
    print(json.dumps(result, default=str, indent=2, allow_nan=False))


if __name__ == "__main__":
    _main()
