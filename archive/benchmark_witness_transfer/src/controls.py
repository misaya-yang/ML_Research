"""Preregistered G0 controls constructed entirely from synthetic inputs."""

import json
from pathlib import Path
import warnings

import numpy as np
from scipy.optimize import OptimizeWarning, linprog
from scipy.stats import t as student_t

from statistics_core import evaluate_suite, fit_suite, optimize


TOLERANCE = 1e-10
LP_CASES = 256
SURVEY_REPEATS = 512
MIN_COVERAGE = 0.91
MIN_POSITIVE_TRANSFER = 0.02
MAX_NULL_TRANSFER = 0.005

# Four models in three groups, with equal total weight for each group pair.
LEFT = np.array([0, 0, 1, 1, 2])
RIGHT = np.array([2, 3, 2, 3, 3])
PAIR_WEIGHTS = np.array([1, 1, 1, 1, 2]) / 6
POSITIVE_SLOPES = (5, 3, -3, -5)
NULL_SLOPES = (0, 0, 0, 0)
RATE_DENOMINATOR = 32
REMAINING_SIZE_CYCLE = (96, 128, 160)
DISCOVERY_POOL_SIZE = 128


def _abs_max(values):
    return float(np.max(np.abs(values)))


def _lp_controls(rng):
    errors = dict(objective=0.0, feasibility=0.0, reflected_weights=0.0,
                  reflected_objective=0.0, equal_ties=0.0, exchange_identity=0.0,
                  exchange_nonnegativity=0.0)
    odd = tied = all_tied = split_tie = 0
    with warnings.catch_warnings():
        # SciPy passes this option to HiGHS and warns because it is not in its own list.
        warnings.filterwarnings("ignore", "Unrecognized options detected: .*threads",
                                category=OptimizeWarning)
        for case in range(LP_CASES):
            tasks = 2 + case % 23
            pattern = case // 23 % 4
            if pattern == 0:
                d = np.full(tasks, int(rng.integers(-4, 5)))
            elif pattern == 1:
                d = rng.permutation(np.arange(tasks) - tasks // 2)
            elif pattern == 2:
                d = rng.permutation(np.arange(tasks) // 3 - tasks // 6)
            else:
                d = rng.integers(-4, 5, size=tasks)
            e = rng.integers(-4, 5, size=tasks)
            u, lo, hi = 1 / tasks, 0.5 / tasks, 1.5 / tasks
            oracle = linprog(-d, A_eq=np.ones((1, tasks)), b_eq=[1],
                             bounds=(lo, hi), method="highs", options={"threads": 1})
            if not oracle.success:
                return dict(passed=False, checked=case, failed_case=case,
                            solver_status=int(oracle.status), solver_message=oracle.message)

            w, reflected, other = (np.asarray(optimize(x)) for x in (d, -d, e))
            if not all(weights.shape == d.shape and np.isfinite(weights).all()
                       for weights in (w, reflected, other)):
                return dict(passed=False, checked=case, failed_case=case,
                            reason="Optimizer weights have wrong shape or nonfinite entries")
            own = ((w - u) @ d + (other - u) @ e) / 2
            crossed = ((w - u) @ e + (other - u) @ d) / 2
            values = np.unique(d)
            ordered = np.sort(d)
            middle = tasks // 2
            boundary = (middle - 1, middle) if tasks % 2 else (middle - 1,)
            odd += tasks % 2
            tied += int(values.size < tasks)
            all_tied += int(values.size == 1)
            split_tie += int(any(ordered[i] == ordered[i + 1] for i in boundary))
            case_errors = dict(
                objective=abs((w - u) @ d - (-oracle.fun - u * d.sum())),
                feasibility=max(abs(w.sum() - 1), lo - w.min(), w.max() - hi),
                reflected_weights=_abs_max(w + reflected - 2 * u),
                reflected_objective=abs((w - u) @ d - (reflected - u) @ -d),
                equal_ties=max(np.ptp(w[d == value]) for value in values),
                exchange_identity=abs(own - crossed - (w - other) @ (d - e) / 2),
                exchange_nonnegativity=max(0.0, crossed - own),
            )
            for name, error in case_errors.items():
                errors[name] = max(errors[name], float(error))

    return dict(checked=LP_CASES, even=LP_CASES - odd, odd=odd, with_ties=tied,
                all_tied=all_tied, with_ties_at_split=split_tie, maximum_errors=errors,
                tolerance=TOLERANCE,
                passed=bool(odd and odd < LP_CASES and split_tie and max(errors.values()) <= TOLERANCE))


def _score_rows(rng, size, rate_numerators):
    # Use a shared item difficulty and model-specific noise, then impose exact marginals.
    difficulty = rng.standard_normal((size, 1))
    values = difficulty + rng.standard_normal((size, len(rate_numerators)))
    ranks = values.argsort(axis=0).argsort(axis=0)
    quotas = size * rate_numerators // RATE_DENOMINATOR
    return (ranks < quotas).astype(np.uint8)


def _population(rng, tasks, suite_index, slopes, n_a, n_b):
    a, b, remaining, rates = [], [], [], []
    for task in range(tasks):
        sign = 1 - 2 * (task % 2)
        numerators = 15 + task % 3 + sign * np.asarray(slopes)
        size = REMAINING_SIZE_CYCLE[(task + suite_index) % len(REMAINING_SIZE_CYCLE)]
        donor = _score_rows(rng, DISCOVERY_POOL_SIZE, numerators)
        discovery = rng.permutation(DISCOVERY_POOL_SIZE)
        a.append(donor[discovery[:n_a]])
        b.append(donor[discovery[n_a:n_a + n_b]])
        remaining.append(_score_rows(rng, size, numerators))
        rates.append(numerators / RATE_DENOMINATOR)
    return np.stack(a), np.stack(b), remaining, np.stack(rates)


def _gaps(counts, n):
    return (counts[:, LEFT] - counts[:, RIGHT]).T / n


def _fit_error(fit, a, b):
    a_counts, b_counts = a.sum(axis=1, dtype=int), b.sum(axis=1, dtype=int)
    gap_a = _gaps(a_counts, a.shape[1])
    gap_b = _gaps(b_counts, b.shape[1])
    gap_pooled = _gaps(a_counts + b_counts, a.shape[1] + b.shape[1])
    u = 1 / a.shape[0]
    wa, wb, wp = (fit[f"weights_{suffix}"] - u for suffix in ("a", "b", "pooled"))

    def gain(weights, gaps):
        return float(PAIR_WEIGHTS @ np.sum(weights * gaps, axis=1))

    apparent = (gain(wa, gap_a) + gain(wb, gap_b)) / 2
    exchange_a, exchange_b = gain(wa, gap_b), gain(wb, gap_a)
    exchange_deficit = apparent - (exchange_a + exchange_b) / 2
    return max(
        _abs_max(fit["gap_a"] - gap_a), _abs_max(fit["gap_b"] - gap_b),
        _abs_max(fit["gap_pooled"] - gap_pooled),
        abs(fit["apparent"] - apparent), abs(fit["apparent_pooled"] - gain(wp, gap_pooled)),
        abs(fit["exchange_a_to_b"] - exchange_a), abs(fit["exchange_b_to_a"] - exchange_b),
        abs(exchange_deficit - gain(wa - wb, gap_a - gap_b) / 2), max(0.0, -exchange_deficit),
    )


def _exact_zero_controls(a, b, holdout, sizes):
    tasks = a.shape[0]
    u = 1 / tasks
    uniform_weights = np.full((LEFT.size, tasks), u)
    uniform = dict(weights_a=uniform_weights, weights_b=uniform_weights, apparent=0.0)
    uniform_eval = evaluate_suite(uniform, holdout, sizes, LEFT, RIGHT, PAIR_WEIGHTS)

    def identical(scores):
        return np.repeat(scores[:, :, :1], scores.shape[2], axis=2)

    same = fit_suite(identical(a), identical(b), LEFT, RIGHT, PAIR_WEIGHTS)
    same_eval = evaluate_suite(same, identical(holdout), sizes, LEFT, RIGHT, PAIR_WEIGHTS)
    census = evaluate_suite(same, identical(holdout), holdout.shape[1], LEFT, RIGHT, PAIR_WEIGHTS)
    outcomes = ("G_in", "G_out", "O", "standard_error")
    uniform_max = max(abs(uniform_eval[key]) for key in outcomes)
    same_max = max(
        *(abs(same_eval[key]) for key in outcomes),
        *(_abs_max(same[f"gap_{suffix}"]) for suffix in ("a", "b", "pooled")),
        *(_abs_max(same[f"weights_{suffix}"] - u) for suffix in ("a", "b", "pooled")),
    )
    noncensus_unidentifiable = not (uniform_eval["interval_identifiable"]
                                   or same_eval["interval_identifiable"])
    census_exact = census["transfer_lower"] == census["transfer_upper"] == 0
    return dict(uniform_max_abs=uniform_max, identical_max_abs=same_max,
                noncensus_interval_unidentifiable=noncensus_unidentifiable,
                census_interval_exact=census_exact,
                passed=bool(uniform_max == same_max == 0 and noncensus_unidentifiable and census_exact))


def _survey_suite(rng, a, b, remaining, rates, n):
    fit = fit_suite(a, b, LEFT, RIGHT, PAIR_WEIGHTS)
    sizes = np.array([len(rows) for rows in remaining])
    tasks = len(remaining)
    excess = (fit["weights_a"] + fit["weights_b"]) / 2 - 1 / tasks
    pair_coefs = PAIR_WEIGHTS[:, None] * excess
    model_coefs = np.zeros_like(rates)
    for left, right, coef in zip(LEFT, RIGHT, pair_coefs, strict=True):
        model_coefs[:, left] += coef
        model_coefs[:, right] -= coef
    census_means = np.stack([rows.mean(axis=0) for rows in remaining])
    census_gaps = (census_means[:, LEFT] - census_means[:, RIGHT]).T
    known_gaps = (rates[:, LEFT] - rates[:, RIGHT]).T
    truth = float(np.sum(pair_coefs * census_gaps))
    expected_truth = float(np.sum(pair_coefs * known_gaps))
    oracle_gain = float((tasks // 2) / tasks * (PAIR_WEIGHTS @ abs(known_gaps[:, 0])))
    influence = [rows @ coef for rows, coef in zip(remaining, model_coefs, strict=True)]
    covered = np.zeros(SURVEY_REPEATS, dtype=bool)
    estimates = np.empty(SURVEY_REPEATS)
    interval_error, invalid_intervals = 0.0, 0
    for repeat in range(SURVEY_REPEATS):
        indices = [rng.choice(size, n, replace=False) for size in sizes]
        # Every model is observed on the same sampled item inside its task.
        holdout = np.stack([rows[i] for rows, i in zip(remaining, indices, strict=True)])
        expected = np.stack([z[i] for z, i in zip(influence, indices, strict=True)])
        estimate = evaluate_suite(fit, holdout, sizes, LEFT, RIGHT, PAIR_WEIGHTS)
        estimates[repeat] = estimate["G_out"]
        apparent = fit["apparent"]
        low, high = estimate["transfer_lower"], estimate["transfer_upper"]
        fields = [low, high, estimate["G_in"], estimate["G_out"], estimate["O"],
                  estimate["standard_error"], estimate["optimism_lower"], estimate["optimism_upper"]]
        if any(value is None for value in fields) or not np.isfinite(fields).all() or low > high:
            invalid_intervals += 1
            continue

        center = float(expected.mean(axis=1).sum())
        contributions = (1 - n / sizes) * expected.var(axis=1, ddof=1) / n
        total = contributions.sum()
        if not total > 0:
            invalid_intervals += 1
            continue
        df = float(total**2 / np.sum(contributions**2 / (n - 1)))
        se = float(np.sqrt(total))
        halfwidth = float(student_t.ppf(1 - 0.05 / (2 * 2), df) * se)
        covered[repeat] = low <= truth <= high
        interval_error = max(interval_error, abs(estimate["G_out"] - center),
                             abs(estimate["G_in"] - apparent), abs(estimate["standard_error"] - se),
                             abs(low - (center - halfwidth)), abs(high - (center + halfwidth)),
                             abs(estimate["O"] - (apparent - center)),
                             abs(estimate["optimism_lower"] - (apparent - center - halfwidth)),
                             abs(estimate["optimism_upper"] - (apparent - center + halfwidth)))

    transfer_mean = float(estimates.mean()) if np.isfinite(estimates).all() else None
    return dict(tasks=tasks, remaining_sizes=sizes.tolist(), apparent=fit["apparent"],
                true_transfer=truth, transfer_mean=transfer_mean, oracle_population_gain=oracle_gain,
                covered=int(covered.sum()), marginal_coverage=float(covered.mean()),
                invalid_intervals=invalid_intervals, max_welch_error=interval_error,
                fit_identity_error=_fit_error(fit, a, b),
                population_rate_error=_abs_max(census_means - rates),
                population_truth_error=abs(truth - expected_truth)), covered


def _survey_control(rng, suite_specs, panel_sizes, slopes, positive):
    n_a, n_b, n = panel_sizes
    by_suite, coverages, exact_zeros = {}, [], {}
    for index, (suite, tasks) in enumerate(suite_specs):
        a, b, remaining, rates = _population(rng, tasks, index, slopes, n_a, n_b)
        by_suite[suite], covered = _survey_suite(rng, a, b, remaining, rates, n)
        coverages.append(covered)
        if positive:
            first_rows = np.stack([rows[:n] for rows in remaining])
            exact_zeros[suite] = _exact_zero_controls(a, b, first_rows,
                                                      [len(rows) for rows in remaining])

    joint_count = int(np.logical_and.reduce(coverages).sum())
    joint_coverage = joint_count / SURVEY_REPEATS
    for suite in by_suite.values():
        mean = suite["transfer_mean"]
        if mean is None:
            signal = False
        elif positive:
            signal = min(suite["true_transfer"], mean) >= MIN_POSITIVE_TRANSFER
        else:
            signal = suite["true_transfer"] == 0 and abs(mean) <= MAX_NULL_TRANSFER
        suite["passed"] = (
            signal and suite["invalid_intervals"] == 0
            and max(suite["max_welch_error"], suite["fit_identity_error"],
                    suite["population_rate_error"], suite["population_truth_error"]) <= TOLERANCE
        )
    return dict(slopes=list(slopes), repeats=SURVEY_REPEATS, suites=by_suite,
                jointly_covered=joint_count, simultaneous_coverage=joint_coverage,
                passed=joint_coverage >= MIN_COVERAGE and all(s["passed"] for s in by_suite.values())), exact_zeros


def run_controls() -> dict:
    """Return JSON-compatible evidence and a pass/fail decision for the synthetic controls."""
    prereg = json.loads(Path(__file__).resolve().parents[1].joinpath("PREREG_GATES.json").read_text())
    split = prereg["split"]
    suite_specs = [(suite, split["minimum_tasks"][suite]) for suite in prereg["source"]["suites"]]
    seed = prereg["G0"]["synthetic_seed"]
    rng_lp, rng_positive, rng_null = (np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(3))
    sizes = (split["A"], split["B"], split["H"])
    lp = _lp_controls(rng_lp)
    positive, zero = _survey_control(rng_positive, suite_specs, sizes, POSITIVE_SLOPES, positive=True)
    null, _ = _survey_control(rng_null, suite_specs, sizes, NULL_SLOPES, positive=False)
    structure = dict(
        local_models=4, model_groups=[0, 0, 1, 2], pair_left=LEFT.tolist(),
        pair_right=RIGHT.tolist(), pair_weights=PAIR_WEIGHTS.tolist(),
        rate_denominator=RATE_DENOMINATOR,
        task_rates="(15 + task_index % 3 + (-1)**task_index * slopes[model]) / 32",
        remaining_size_cycle=list(REMAINING_SIZE_CYCLE),
        remaining_size_index="(task_index + suite_index) % 3",
        discovery_donor_size=DISCOVERY_POOL_SIZE, discovery_sizes=list(sizes[:2]),
        confirmation_size=sizes[2],
        rows="Lowest model-specific ranks of shared standard-normal item difficulty plus independent "
             "standard-normal model noise meet exact task/model correctness quotas.",
        design="A and B are disjoint samples from one donor per task and stay fixed across repeats. "
               "H samples without replacement from a separate fixed population per task, "
               "with shared item indices for every model and pair.",
    )
    passed = lp["passed"] and positive["passed"] and null["passed"] and all(s["passed"] for s in zero.values())
    return dict(seed=seed, fixture=structure, optimizer=lp, exact_zero=zero, positive=positive,
                null=null, thresholds=dict(minimum_simultaneous_coverage=MIN_COVERAGE,
                                           minimum_positive_transfer=MIN_POSITIVE_TRANSFER,
                                           maximum_abs_null_transfer=MAX_NULL_TRANSFER),
                passed=bool(passed))
