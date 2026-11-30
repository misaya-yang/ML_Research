"""CPU estimation for fixed task-mixture witnesses on disjoint survey panels."""

from collections import Counter
from collections.abc import Mapping
from itertools import combinations

import numpy as np
from scipy.stats import t as student_t


def optimize(d):
    """Maximize the incremental paired gain along the last axis of d."""
    differences = np.asarray(d, dtype=np.float64)
    if differences.ndim == 0 or differences.shape[-1] == 0:
        raise ValueError("At least one task is required")
    if not np.all(np.isfinite(differences)):
        raise ValueError("Task differences must be finite")

    tasks = differences.shape[-1]
    half = tasks // 2
    order = np.argsort(differences, axis=-1, kind="stable")
    ordered = np.take_along_axis(differences, order, axis=-1)
    changes = ordered[..., 1:] != ordered[..., :-1]
    ranks = np.arange(tasks)

    starts = np.ones(ordered.shape, dtype=bool)
    ends = np.ones(ordered.shape, dtype=bool)
    starts[..., 1:] = changes
    ends[..., :-1] = changes
    first = np.maximum.accumulate(np.where(starts, ranks, 0), axis=-1)
    last = np.minimum.accumulate(np.where(ends, ranks, tasks - 1)[..., ::-1], axis=-1)[..., ::-1]

    # Integer units of 1/(2T) give exact tie-block weight sums before division.
    units = np.full(tasks, 2, dtype=np.int64)
    units[:half] = 1
    units[tasks - half:] = 3
    cumulative = np.concatenate(([0], np.cumsum(units)))
    weight = (cumulative[last + 1] - cumulative[first]) / ((last - first + 1) * (2 * tasks))
    result = np.empty_like(differences)
    np.put_along_axis(result, order, weight, axis=-1)
    return result


def pair_design(models, groups):
    """Return original-axis indices and weights for oriented cross-group pairs.

    Groups can be labels in model-axis order or a mapping from model name to label.
    """
    names = tuple(models)
    labels = tuple(groups[name] for name in names) if isinstance(groups, Mapping) else tuple(groups)
    if len(labels) != len(names) or any(not isinstance(name, str) or not name for name in names):
        raise ValueError("Supply one group label per nonempty native model name")
    if len(set(names)) != len(names):
        raise ValueError("Native model names must be unique")

    pair_indices = []
    strata = []
    for i, j in combinations(sorted(range(len(names)), key=names.__getitem__), 2):
        if labels[i] != labels[j]:
            pair_indices.append((i, j))
            strata.append(frozenset((labels[i], labels[j])))
    if not pair_indices:
        raise ValueError("At least two distinct model groups are required")

    sizes = Counter(strata)
    weights = np.array([1.0 / (len(sizes) * sizes[stratum]) for stratum in strata])
    left, right = np.asarray(pair_indices, dtype=np.intp).T
    return left, right, weights


def _scores(values):
    scores = np.asarray(values)
    if scores.ndim != 3 or not all(scores.shape):
        raise ValueError("Scores must have nonempty (task, item, model) axes")
    if not np.all((scores == 0) | (scores == 1)):
        raise ValueError("Scores must be binary")
    return scores


def _pairs(left, right, pi, models):
    left, right = np.asarray(left), np.asarray(right)
    pi = np.asarray(pi, dtype=np.float64)
    if left.ndim != 1 or not left.size or left.shape != right.shape or left.shape != pi.shape:
        raise ValueError("Pair indices and weights must be aligned nonempty vectors")
    if left.dtype.kind not in "iu" or right.dtype.kind not in "iu":
        raise ValueError("Pair indices must be integers")
    if np.any((left < 0) | (left >= models) | (right < 0) | (right >= models) | (left == right)):
        raise ValueError("Pair indices must refer to distinct models on the score axis")
    if not np.all(np.isfinite(pi) & (pi > 0)) or not np.isclose(pi.sum(), 1, rtol=0, atol=1e-12):
        raise ValueError("Pair weights must be positive and sum to one")
    return left.astype(np.intp, copy=False), right.astype(np.intp, copy=False), pi


def _gap_from_counts(counts, n, left, right):
    # Subtract integers first so mathematically tied task gaps stay tied.
    return (counts[:, left] - counts[:, right]).T / n


def pair_gains(weights, gaps):
    """Return the per-pair gain over equal task weights, with broadcast batch axes."""
    weights, gaps = np.asarray(weights), np.asarray(gaps)
    return np.sum((weights - 1.0 / gaps.shape[-1]) * gaps, axis=-1)


def fit_suite(A, B, left, right, pi):
    """Fit and score the two discovery witnesses and the pooled witness."""
    A, B = _scores(A), _scores(B)
    if A.shape[0] != B.shape[0] or A.shape[2] != B.shape[2]:
        raise ValueError("The discovery panels must share task and model axes")
    left, right, pi = _pairs(left, right, pi, A.shape[2])
    n_a, n_b = A.shape[1], B.shape[1]
    counts_a, counts_b = A.sum(axis=1, dtype=np.int64), B.sum(axis=1, dtype=np.int64)
    gap_a = _gap_from_counts(counts_a, n_a, left, right)
    gap_b = _gap_from_counts(counts_b, n_b, left, right)
    gap_pooled = _gap_from_counts(counts_a + counts_b, n_a + n_b, left, right)
    weights_a, weights_b = optimize(gap_a), optimize(gap_b)
    weights_pooled = optimize(gap_pooled)

    pair_apparent_a, pair_apparent_b = pair_gains(weights_a, gap_a), pair_gains(weights_b, gap_b)
    apparent_a, apparent_b = float(pi @ pair_apparent_a), float(pi @ pair_apparent_b)
    return {
        "weights_a": weights_a,
        "weights_b": weights_b,
        "weights_pooled": weights_pooled,
        "gap_a": gap_a,
        "gap_b": gap_b,
        "gap_pooled": gap_pooled,
        "pair_apparent_a": pair_apparent_a,
        "pair_apparent_b": pair_apparent_b,
        "apparent_a": apparent_a,
        "apparent_b": apparent_b,
        "apparent": (apparent_a + apparent_b) / 2.0,
        "apparent_pooled": float(pi @ pair_gains(weights_pooled, gap_pooled)),
        "exchange_a_to_b": float(pi @ pair_gains(weights_a, gap_b)),
        "exchange_b_to_a": float(pi @ pair_gains(weights_b, gap_a)),
    }


def evaluate_suite(fit, H, remaining_sizes, left, right, pi, alpha=0.05, suites=2):
    """Evaluate only frozen weights, with a finite-population Welch band."""
    H = _scores(H)
    tasks, n, models = H.shape
    left, right, pi = _pairs(left, right, pi, models)
    if not 0 < alpha < 1 or not isinstance(suites, (int, np.integer)) or suites < 1:
        raise ValueError("Supply a family alpha in (0, 1) and a positive number of suites")
    sizes = np.broadcast_to(np.asarray(remaining_sizes, dtype=np.float64), (tasks,))
    if not np.all(np.isfinite(sizes) & (sizes >= n) & (sizes == np.floor(sizes))):
        raise ValueError("Remaining population sizes must be integers at least as large as H")
    census = bool(np.all(sizes == n))
    if n == 1 and not census:
        raise ValueError("Each noncensus sample requires at least two observations")

    weights_a = np.asarray(fit["weights_a"], dtype=np.float64)
    weights_b = np.asarray(fit["weights_b"], dtype=np.float64)
    for weights in (weights_a, weights_b):
        if weights.shape != (len(left), tasks) or not np.all(np.isfinite(weights)):
            raise ValueError("Frozen weights must be aligned finite (pair, task) matrices")
        in_bounds = (weights >= 0.5 / tasks - 1e-12) & (weights <= 1.5 / tasks + 1e-12)
        if not np.all(in_bounds) or not np.allclose(weights.sum(axis=1), 1, rtol=0, atol=1e-12):
            raise ValueError("Frozen weights must satisfy the registered mixture constraints")

    apparent = float(fit["apparent"])
    if not np.isfinite(apparent):
        raise ValueError("The frozen apparent gain must be finite")
    scores = H.astype(np.int8, copy=False)
    differences = scores[..., left] - scores[..., right]
    coefficients = pi[:, None] * ((weights_a + weights_b) / 2.0 - 1.0 / tasks)
    item_influence = np.einsum("tnp,pt->tn", differences, coefficients)
    contributions = item_influence.mean(axis=1)
    transfer = float(contributions.sum())
    optimism = apparent - transfer

    # Anchor each task at its first item so an exactly constant signal has zero variance.
    centered = item_influence - item_influence[:, :1]
    sample_variances = centered.var(axis=1, ddof=1) if n > 1 else np.zeros(tasks)
    variances = ((sizes - n) / sizes) * sample_variances / n
    variance = float(variances.sum())
    se = float(np.sqrt(variance))
    df = critical = low = high = None
    if census:
        low = high = transfer
        interval_status = "census"
    elif variance > 0:
        df = float((n - 1) / np.square(variances / variance).sum())
        critical = float(student_t.ppf(1.0 - alpha / (2 * suites), df))
        low, high = transfer - critical * se, transfer + critical * se
        interval_status = "finite_population_welch"
    else:
        interval_status = "zero_variance_uncensused"

    optimism_low = apparent - high if high is not None else None
    optimism_high = apparent - low if low is not None else None
    gap_h = _gap_from_counts(H.sum(axis=1, dtype=np.int64), n, left, right)
    pair_transfer_a, pair_transfer_b = pair_gains(weights_a, gap_h), pair_gains(weights_b, gap_h)
    return {
        "G_in": apparent,
        "G_out": transfer,
        "O": optimism,
        "transfer_lower": low,
        "transfer_upper": high,
        "optimism_lower": optimism_low,
        "optimism_upper": optimism_high,
        "lost_lower_fraction": optimism_low / apparent if optimism_low is not None and apparent > 0 else None,
        "standard_error": se,
        "welch_df": df,
        "critical_value": critical,
        "interval_identifiable": low is not None,
        "interval_status": interval_status,
        "task_contributions": contributions,
        "task_variances": variances,
        "task_sample_variances": sample_variances,
        "item_influence": item_influence,
        "gap_h": gap_h,
        "pair_transfer_a": pair_transfer_a,
        "pair_transfer_b": pair_transfer_b,
        "transfer_a": float(pi @ pair_transfer_a),
        "transfer_b": float(pi @ pair_transfer_b),
    }
