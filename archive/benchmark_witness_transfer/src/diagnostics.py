"""Development-only baselines and fixed-witness transfer diagnostics."""

from collections.abc import Mapping
from fractions import Fraction
from hashlib import sha256

import numpy as np

from statistics_core import optimize, pair_gains


BOOTSTRAP_REPLICATES = 256


def _axes(A, B, fit, left, right, pi):
    a, b = np.asarray(A), np.asarray(B)
    if (a.ndim != 3 or b.ndim != 3 or not all(a.shape) or not all(b.shape)
            or (a.shape[0], a.shape[2]) != (b.shape[0], b.shape[2])):
        raise ValueError("A and B must be nonempty and share task and model axes")
    left, right = np.asarray(left), np.asarray(right)
    pi = np.asarray(pi, dtype=np.float64)
    if left.ndim != 1 or not len(left) or left.shape != right.shape or left.shape != pi.shape:
        raise ValueError("Pair indices and probabilities must be aligned vectors")
    if (left.dtype.kind not in "iu" or right.dtype.kind not in "iu"
            or np.any((left < 0) | (right < 0) | (left >= a.shape[2]) | (right >= a.shape[2]))):
        raise ValueError("Pair indices must refer to the model axis")
    if not np.all(np.isfinite(pi) & (pi > 0)) or not np.isclose(pi.sum(), 1, rtol=0, atol=1e-12):
        raise ValueError("Pair probabilities must be positive and sum to one")

    matrices = {}
    for key in ("weights_a", "weights_b", "weights_pooled", "gap_a", "gap_b"):
        matrix = np.asarray(fit[key], dtype=np.float64)
        if matrix.shape != (len(left), a.shape[0]) or not np.all(np.isfinite(matrix)):
            raise ValueError(f"{key} must be a finite (pair, task) matrix")
        matrices[key] = matrix
    return a, b, matrices, left, right, pi


def _gaps(counts, sizes, left, right):
    # The integer difference keeps equal task gaps tied when re-fitting.
    return (counts[:, left] - counts[:, right]).T / sizes


def _bootstrap_panel(panel, original_gaps, apparent, left, right, pi, rng):
    tasks, items, models = panel.shape
    bag = np.empty((tasks, models), dtype=np.int64)
    oob = np.empty_like(bag)
    oob_sizes = np.empty(tasks, dtype=np.int64)
    records = []
    draws_digest = sha256()
    for _ in range(BOOTSTRAP_REPLICATES):
        redraws = 0
        for task, task_scores in enumerate(panel):
            draw = rng.integers(items, size=items, dtype=np.int64)
            missing = np.bincount(draw, minlength=items) == 0
            while not missing.any():
                redraws += 1
                draw = rng.integers(items, size=items, dtype=np.int64)
                missing = np.bincount(draw, minlength=items) == 0
            draws_digest.update(draw.astype("<i8", copy=False).tobytes())
            # All pairs share this item draw and its complement.
            bag[task] = task_scores[draw].sum(axis=0, dtype=np.int64)
            oob[task] = task_scores[missing].sum(axis=0, dtype=np.int64)
            oob_sizes[task] = missing.sum()

        bag_gaps = _gaps(bag, items, left, right)
        oob_gaps = _gaps(oob, oob_sizes, left, right)
        weights = optimize(bag_gaps)
        gain_bag = float(pi @ pair_gains(weights, bag_gaps))
        gain_original = float(pi @ pair_gains(weights, original_gaps))
        records.append({
            "bootstrap": gain_bag,
            "original": gain_original,
            "optimism": gain_bag - gain_original,
            "oob": float(pi @ pair_gains(weights, oob_gaps)),
            "empty_oob_redraws": redraws,
        })

    optimism = sum(row["optimism"] for row in records) / len(records)
    return {
        "apparent": apparent,
        "optimism": optimism,
        "efron_corrected": apparent - optimism,
        "oob": sum(row["oob"] for row in records) / len(records),
        "empty_oob_redraws": sum(row["empty_oob_redraws"] for row in records),
        "accepted_draws_sha256": draws_digest.hexdigest(),
        "replicates": records,
    }


def development_outputs(A, B, fit, left, right, pi, seed):
    """Estimate transfer from A/B only. Task columns use the frozen alphabetical order."""
    a, b, matrices, left, right, pi = _axes(A, B, fit, left, right, pi)
    for panel in (a, b):
        if panel.shape[1] < 2 or not np.all((panel == 0) | (panel == 1)):
            raise ValueError("Bootstrap requires at least two binary observations per task")
    apparent = float(fit["apparent"])
    if not np.isfinite(apparent):
        raise ValueError("Apparent gain must be finite")
    wa, wb = matrices["weights_a"], matrices["weights_b"]
    ga, gb = matrices["gap_a"], matrices["gap_b"]
    shift = a.shape[0] // 2
    a_to_b = float(pi @ pair_gains(wa, gb))
    b_to_a = float(pi @ pair_gains(wb, ga))
    cyclic_a = float(pi @ pair_gains(np.roll(wa, shift, axis=1), ga))
    cyclic_b = float(pi @ pair_gains(np.roll(wb, shift, axis=1), gb))
    n_a, n_b = a.shape[1], b.shape[1]
    pooled_gaps = (n_a * ga + n_b * gb) / (n_a + n_b)

    rng = np.random.default_rng(seed)
    boot_a = _bootstrap_panel(a, ga, float(pi @ pair_gains(wa, ga)), left, right, pi, rng)
    boot_b = _bootstrap_panel(b, gb, float(pi @ pair_gains(wb, gb)), left, right, pi, rng)
    optimism = (boot_a["optimism"] + boot_b["optimism"]) / 2
    return {
        "apparent": apparent,
        "baselines": {
            "uniform": 0.0,
            "cyclic_derangement": (cyclic_a + cyclic_b) / 2,
            "cross_exchange": (a_to_b + b_to_a) / 2,
            "bootstrap_efron": apparent - optimism,
            "bootstrap_oob": (boot_a["oob"] + boot_b["oob"]) / 2,
            "pooled": float(pi @ pair_gains(matrices["weights_pooled"], pooled_gaps)),
        },
        "cross_exchange": {"a_to_b": a_to_b, "b_to_a": b_to_a},
        "cyclic_derangement": {"shift": shift, "a": cyclic_a, "b": cyclic_b},
        "pooled": {"items_per_task": n_a + n_b},
        "bootstrap": {
            "seed": int(seed),
            "bit_generator": type(rng.bit_generator).__name__,
            "replicates_per_panel": BOOTSTRAP_REPLICATES,
            "efron_optimism": optimism,
            "a": boot_a,
            "b": boot_b,
        },
    }


def _task_totals(panel, tasks, models):
    """Return one item count and one vector of model totals per task."""
    if len(panel) != tasks:
        raise ValueError("Evaluation panels must use the same task axis")
    totals = np.empty((tasks, models), dtype=np.int64)
    sizes = np.empty(tasks, dtype=np.int64)
    for t, task_scores in enumerate(panel):
        scores = np.asarray(task_scores)
        if scores.ndim != 2 or not scores.shape[0] or scores.shape[1] != models:
            raise ValueError("Each task must be a nonempty (item, model) matrix")
        if not np.all((scores == 0) | (scores == 1)):
            raise ValueError("Evaluation scores must be binary")
        totals[t] = scores.sum(axis=0, dtype=np.int64)
        sizes[t] = scores.shape[0]
    return totals, sizes


def _rank_snapshot(paired_counts, sizes, weights):
    gaps = [Fraction(int(count), int(size)) for count, size in zip(paired_counts, sizes)]
    uniform = sum(gaps) / len(gaps)
    forward = sum(weight * gap for weight, gap in zip(weights, gaps))
    reflected = 2 * uniform - forward
    return {
        "uniform_gap": float(uniform),
        "w_gap": float(forward),
        "reflected_gap": float(reflected),
        "w_increment": float(forward - uniform),
        "reflected_increment": float(reflected - uniform),
        "w_reversed": uniform * forward < 0,
        "reflected_reversed": uniform * reflected < 0,
    }


def _reversals(discovery, confirmation, matrices, left, right, pi, names):
    tasks = matrices["weights_a"].shape[1]
    holdout_counts, holdout_sizes = confirmation
    holdout_gaps = (holdout_counts[:, left] - holdout_counts[:, right]).T
    records = []
    for panel, (totals, sizes) in discovery.items():
        discovery_gaps = (totals[:, left] - totals[:, right]).T
        for pair, weight in enumerate(matrices[f"weights_{panel}"]):
            # A rank block is the average of at most T weights in integer units
            # of 1/(2T). Recover these rationals so exact zero gaps stay ties.
            exact = [Fraction(float(w)).limit_denominator(2 * tasks * tasks) for w in weight]
            if sum(exact) != 1:
                raise ValueError("Frozen rank weights cannot be recovered as a probability mixture")
            source = _rank_snapshot(discovery_gaps[pair], sizes, exact)
            target = _rank_snapshot(holdout_gaps[pair], holdout_sizes, exact)
            same_direction = source["uniform_gap"] * target["uniform_gap"] > 0
            records.append({
                "pair_index": pair,
                "left": names[left[pair]],
                "right": names[right[pair]],
                "discovery_panel": panel,
                "pair_weight": float(pi[pair]),
                "discovery": source,
                "confirmation": target,
                "paired": {
                    "w": source["w_reversed"] and target["w_reversed"],
                    "reflected": source["reflected_reversed"] and target["reflected_reversed"],
                    "same_uniform_direction": same_direction,
                },
            })

    def counts(side, forward, reflected):
        return {
            "w": sum(row[side][forward] for row in records),
            "reflected": sum(row[side][reflected] for row in records),
            "any": sum(row[side][forward] or row[side][reflected] for row in records),
        }

    return {
        "denominator_pair_panels": len(records),
        "discovery": counts("discovery", "w_reversed", "reflected_reversed"),
        "confirmation": counts("confirmation", "w_reversed", "reflected_reversed"),
        "paired_same_endpoint": counts("paired", "w", "reflected"),
        "paired_same_endpoint_and_direction": sum(
            (row["paired"]["w"] or row["paired"]["reflected"]) and row["paired"]["same_uniform_direction"]
            for row in records
        ),
        "records": records,
    }


def confirmation_outputs(A, B, H, fit, left, right, pi, model_names, groups):
    """Evaluate frozen witnesses on H or a possibly ragged exact residual population."""
    a, b, matrices, left, right, pi = _axes(A, B, fit, left, right, pi)
    tasks, _, models = a.shape
    names = tuple(model_names)
    labels = tuple(groups[name] for name in names) if isinstance(groups, Mapping) else tuple(groups)
    if len(names) != models or len(labels) != models:
        raise ValueError("Model names and group labels must align with the model axis")
    holdout = _task_totals(H, tasks, models)
    gaps = _gaps(*holdout, left, right)
    wa, wb = matrices["weights_a"], matrices["weights_b"]
    gain_a, gain_b = pair_gains(wa, gaps), pair_gains(wb, gaps)
    shift = tasks // 2
    cyclic_a = pair_gains(np.roll(wa, shift, axis=1), gaps)
    cyclic_b = pair_gains(np.roll(wb, shift, axis=1), gaps)
    pair_transfer = {
        "primary": (gain_a + gain_b) / 2,
        "a_to_h": gain_a,
        "b_to_h": gain_b,
        "uniform": np.zeros_like(gain_a),
        "cyclic_derangement": (cyclic_a + cyclic_b) / 2,
        "pooled": pair_gains(matrices["weights_pooled"], gaps),
    }
    labels = np.asarray(labels)
    leave_out = {}
    for group in sorted(set(labels.tolist())):
        remaining = (labels[left] != group) & (labels[right] != group)
        mass = float(pi[remaining].sum())
        transfer = None
        if mass > 0:
            probabilities = pi[remaining] / mass
            transfer = {key: float(probabilities @ gain[remaining]) for key, gain in pair_transfer.items()}
        leave_out[group] = {"pair_count": int(remaining.sum()), "original_pair_mass": mass, "transfer": transfer}

    discovery = {"a": _task_totals(a, tasks, models), "b": _task_totals(b, tasks, models)}
    return {
        "transfer": {key: float(pi @ gain) for key, gain in pair_transfer.items()},
        "leave_one_name_group_out": leave_out,
        "reversals": _reversals(discovery, holdout, matrices, left, right, pi, names),
    }
