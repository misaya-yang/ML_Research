"""Recompute query-cost contrasts excluding the two smallest source overlaps."""

import csv
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[3] / "results/pro_screen/a1_cross"


def main():
    with (OUT / "exhaustive_targets.csv").open() as handle:
        targets = sorted(csv.DictReader(handle), key=lambda row: float(row["z"]))
    excluded = targets[:2]
    retained = sorted(int(row["doc"]) for row in targets[2:])
    with (OUT / "per_document_methods.csv").open() as handle:
        costs = {(int(row["doc"]), row["method"]): float(row["mean_total_calls"]) for row in csv.DictReader(handle)}
    draws = np.random.default_rng(832377).integers(len(retained), size=(10000, len(retained)))
    newer = np.array([costs[d, "adaptive_block"] for d in retained])
    results = {}
    for method in ("pair", "marked_cftp"):
        base = np.array([costs[d, method] for d in retained])
        ratios = newer[draws].mean(1) / base[draws].mean(1)
        results[method] = {
            "mean_baseline_calls": float(base.mean()), "mean_adaptive_calls": float(newer.mean()),
            "adaptive_over_baseline": float(newer.mean() / base.mean()),
            "ratio_ci95_document_bootstrap": np.quantile(ratios, [.025, .975]).tolist(),
            "wins": int(np.sum(newer < base)), "ties": int(np.sum(newer == base)), "losses": int(np.sum(newer > base)),
        }
    shares = [float(row["paired_expected_calls"]) for row in targets]
    output = {
        "rule": "Remove the two documents with smallest exhaustive overlap Z, equivalently highest analytic paired cost 2/Z. All replicates remain for each retained document.",
        "excluded": [{"doc": int(row["doc"]), "title": row["title"], "z": float(row["z"]),
                      "paired_expected_calls": float(row["paired_expected_calls"])} for row in excluded],
        "excluded_fraction_of_full_expected_paired_calls": sum(shares[:2]) / sum(shares),
        "retained_documents": len(retained), "comparisons": results,
        "uncertainty": "10,000 paired percentile bootstrap resamples of the 62 retained document rows, seed 832377. The two exclusions remain fixed.",
    }
    (OUT / "overlap_sensitivity.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
