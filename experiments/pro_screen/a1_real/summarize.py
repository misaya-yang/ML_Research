"""Document-paired query comparisons and full-vocabulary target diagnostics."""

import csv
import json

import numpy as np


def write_csv(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def tails(x):
    quantiles = (.5, .9, .95, .99)
    values = np.quantile(x, quantiles, method="inverted_cdf")
    return {**{f"q{round(100 * p)}": int(v) for p, v in zip(quantiles, values)}, "max": int(np.max(x))}


def interval(samples):
    return np.quantile(samples, [.025, .975]).tolist()


def comparison(name, idx, names, costs, means, se, docs, boot):
    new = names.index("adaptive_block")
    b, a = means[idx, new], means[idx, names.index(name)]
    deltas = b - a
    boot_b, boot_a = b[boot].mean(1), a[boot].mean(1)
    err = np.hypot(se[idx, new], se[idx, names.index(name)])
    nontail = []
    for pos in idx:
        new95, base95 = [np.quantile(costs[pos, m], .95, method="inverted_cdf") for m in (new, names.index(name))]
        if new95 > base95:
            nontail.append(docs[pos]["title"])
    return {
        "adaptive_over_baseline_mean_ratio": float(b.mean() / a.mean()), "ratio_ci95": interval(boot_b / boot_a),
        "adaptive_minus_baseline_mean": float(np.mean(deltas)), "difference_ci95": interval(boot_b - boot_a),
        "document_mean_wins": int(np.sum(deltas < 0)), "document_mean_ties": int(np.sum(deltas == 0)),
        "document_mean_losses": [docs[i]["title"] for i, d in zip(idx, deltas) if d > 0],
        "document_mean_differences_within_1_96_mc_se": int(np.sum(np.abs(deltas) <= 1.96 * err)),
        "document_q95_losses": nontail,
    }


def summarize(out, draw_dir, docs, p, q, observed, signature):
    methods, reps = signature["methods"], signature["reps"]
    D, V = p.shape
    all_draws, times, setups = [], [], []
    for d in range(D):
        with np.load(draw_dir / f"doc-{d:03d}.npz") as stored:
            all_draws.append(stored["draws"])
            times.append(stored["method_seconds"])
            setups.append(float(stored["cdf_setup_seconds"]))
    draws = np.stack(all_draws)
    times = np.stack(times)
    costs = draws[:, :, :, 1] + draws[:, :, :, 2]
    means = costs.mean(axis=2)
    se = costs.std(axis=2, ddof=1) / np.sqrt(reps) if reps > 1 else np.full_like(means, np.inf)
    truths, rows = [], []
    diagnostics = {m: [] for m in methods}
    for d, ex in enumerate(docs):
        left, right = p[d] / np.sum(p[d]), q[d] / np.sum(q[d])
        z = float(np.sum(left * right))
        target = left * right / z
        order = np.argsort(-target, kind="stable")
        rank = np.empty(V, dtype=np.intp)
        rank[order] = np.arange(V)
        s2, s3 = np.sum(target**2), np.sum(target**3)
        top = {k: float(np.sum(target[order[:k]])) for k in (1, 5, 20)}
        support = target > 0
        truth = {
            "doc": d, "split": ex.get("split", ""), "title": ex["title"], "vocabulary": V,
            "p_support": int(np.count_nonzero(left)), "q_support": int(np.count_nonzero(right)),
            "product_support": int(np.sum(support)), "z": z, "p_argmax": int(np.argmax(left)),
            "q_argmax": int(np.argmax(right)), "target_argmax": int(order[0]), "target_inverse_simpson": float(1 / s2),
            "paired_expected_calls": 2 / z, "marked_expected_attempts": float(np.sum((left + right)**2) / (2 * z)),
            **{f"target_top{k}": t for k, t in top.items()},
        }
        if observed is not None:
            y = int(observed[d])
            truth.update({"observed_id": y, "p_observed": left[y], "q_observed": right[y], "target_observed": target[y]})
        truths.append(truth)
        for j, method in enumerate(methods):
            labels = draws[d, j, :, 0]
            valid_ids = (labels >= 0) & (labels < V)
            if not np.all(valid_ids):
                raise ValueError(f"Out-of-range output on {d=} {method=}")
            counts = np.bincount(labels, minlength=V).astype(np.float64)
            empirical = {k: float(np.mean(rank[labels] < k)) for k in top}
            # An unbiased estimate of ||law(output)-target||_2^2. Under the
            # exact target the order-2 U-statistic is degenerate with the
            # stated finite-sample null variance. Every vocabulary ID enters.
            if reps > 1:
                l2 = np.sum(counts * (counts - 1)) / (reps * (reps - 1)) - 2 * np.mean(target[labels]) + s2
                null_var = 2 * max(0., s2 - 2 * s3 + s2**2) / (reps * (reps - 1))
            else:
                l2, null_var = None, None
            diag = {
                "off_product_support": int(np.sum(~support[labels])),
                **{f"empirical_top{k}": mass for k, mass in empirical.items()},
                "full_l2_squared_unbiased": l2, "full_l2_null_variance": null_var,
            }
            diagnostics[method].append(diag)
            rows.append({
                "doc": d, "split": ex.get("split", ""), "title": ex["title"], "method": method,
                "replicates": reps, "mean_p_calls": draws[d, j, :, 1].mean(), "mean_q_calls": draws[d, j, :, 2].mean(),
                "mean_total_calls": means[d, j], "mc_se_total_calls": se[d, j], **tails(costs[d, j]),
                "mean_attempts": draws[d, j, :, 3].mean(), "mean_blocks": draws[d, j, :, 4].mean(),
                "sampler_seconds": times[d, j], **diag,
            })
    write_csv(out / "exhaustive_targets.csv", truths)
    write_csv(out / "per_document_methods.csv", rows)
    result = {
        "run": signature, "documents": D, "union_labels": V,
        "metric": "All requested source labels per completed output, including rejected pairs, maps, and both sides of every batch.",
        "method_seconds_definition": "Single-process sampling loops, including exact random label draws, wrapper accounting and trace storage. Excludes model inference, source table construction, I/O and summary computation.",
        "cdf_setup_seconds": sum(setups), "sampling_seconds": float(times.sum()), "methods": {}, "comparisons": {},
        "bootstrap": "10,000 paired resamples of document IDs, percentile 95% intervals, equal weight per document. The within-document estimates remain fixed in this bootstrap. Conditional Monte Carlo errors are separately reported. Seed 832377.",
    }
    for j, method in enumerate(methods):
        sub = diagnostics[method]
        item = {
            "outputs": D * reps, "total_source_labels": int(np.sum(costs[:, j])), "mean_calls": float(np.mean(costs[:, j])),
            "mean_p_calls": float(np.mean(draws[:, j, :, 1])), "mean_q_calls": float(np.mean(draws[:, j, :, 2])),
            **tails(costs[:, j]), "sampler_seconds": float(np.sum(times[:, j])),
            "off_product_support": sum(row["off_product_support"] for row in sub), "posterior_calibration": {},
        }
        for k in (1, 5, 20):
            truth_mass = np.array([r[f"target_top{k}"] for r in truths])
            empirical = np.array([r[f"empirical_top{k}"] for r in sub])
            err = float(np.sqrt(np.sum(truth_mass * (1 - truth_mass)) / reps) / D)
            item["posterior_calibration"][f"top{k}"] = {
                "expected": float(truth_mass.mean()), "observed": float(empirical.mean()), "null_mc_se": err,
                "max_document_absolute_error": float(np.max(np.abs(empirical - truth_mass))),
            }
        if reps > 1:
            l2 = float(np.mean([r["full_l2_squared_unbiased"] for r in sub]))
            err = float(np.sqrt(sum(r["full_l2_null_variance"] for r in sub)) / D)
            item["full_l2_unbiased"] = {"estimate": l2, "null_mc_se": err, "null_z": l2 / err if err else None}
        result["methods"][method] = item
    if observed is not None:
        result["observed_next_token"] = {}
        for name in ("p", "q", "target"):
            probs = np.asarray([t[f"{name}_observed"] for t in truths])
            result["observed_next_token"][name] = {
                "argmax_accuracy": float(np.mean([t[f"{name}_argmax"] == t["observed_id"] for t in truths])),
                "mean_nll_nats": float(-np.log(probs).mean()) if np.all(probs > 0) else None,
                "zero_probability_observations": int(np.sum(probs == 0)),
            }
    groups = {"all": np.arange(D)}
    test = np.array([d for d, ex in enumerate(docs) if ex.get("split") == "test"], dtype=int)
    if 0 < len(test) < D:
        groups["official_test_only"] = test
    agree = np.asarray([t["p_argmax"] == t["q_argmax"] for t in truths])
    for name, mask in (("top1_agrees", agree), ("top1_differs", ~agree)):
        if mask.any():
            groups[name] = np.flatnonzero(mask)
    rng = np.random.default_rng(832377)
    for group, idx in groups.items():
        boot = rng.integers(len(idx), size=(10000, len(idx)))
        result["comparisons"][group] = {"documents": len(idx), "vs": {
            method: comparison(method, idx, methods, costs, means, se, docs, boot) for method in methods if method != "adaptive_block"
        }}
    result["baseline_identities"] = {
        "pair_mean_calls_exhaustive": float(np.mean([t["paired_expected_calls"] for t in truths])),
        "paired_mean_calls_measured": float(means[:, methods.index("pair")].mean()),
        "marked_mean_attempts_exhaustive": float(np.mean([t["marked_expected_attempts"] for t in truths])),
        "marked_mean_attempts_measured": float(draws[:, methods.index("marked_cftp"), :, 3].mean()),
    }
    (out / "summary.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps({method: item["mean_calls"] for method, item in result["methods"].items()}), flush=True)
