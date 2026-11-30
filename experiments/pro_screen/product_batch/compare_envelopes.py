"""Compare two ERS envelopes on identical batches by integrating out the ticket."""

import argparse
import csv
import math
from pathlib import Path

import numpy as np


def block_probabilities(left, right, size, universe):
    a = np.bincount(left, minlength=universe)
    b = np.bincount(right, minlength=universe)
    edges = a * b
    labels = np.flatnonzero(edges)
    if not len(labels):
        return (0.0, 0.0, 0.0)
    collisions = edges.sum()
    totals = a + b
    rest = collisions - totals[labels] + 1
    highest = totals.max()
    # Removing both copies of a unique maximum may expose the runner-up.
    peak = np.full(len(labels), highest)
    maxima = np.flatnonzero(totals == highest)
    if len(maxima) == 1:
        pos = maxima[0]
        if np.any(labels == pos):
            second = np.max(np.delete(totals, pos), initial=0)
            peak[labels == pos] = max(highest - 2, second)
    joint = rest + 1 + peak
    generic = rest + 2 * size - 1
    assert np.all(generic >= joint) and np.all(joint >= collisions)
    return (1.0, np.sum(edges[labels] / generic), np.sum(edges[labels] / joint))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=2026112705)
    parser.add_argument("--replicates", type=int, default=2048)
    args = parser.parse_args()
    panels = [(n, k) for n in (32, 128, 512) for k in (1, round(math.sqrt(n)), n)]
    rows = []
    for (n, k), child in zip(panels, np.random.SeedSequence(args.seed).spawn(len(panels))):
        rng = np.random.default_rng(child)
        size = math.ceil(n / math.sqrt(k))
        probabilities = np.empty((args.replicates, 3))
        for i in range(args.replicates):
            left = rng.integers(n, size=size)
            right = rng.integers(n - k, 2 * n - k, size=size)
            probabilities[i] = block_probabilities(left, right, size, 2 * n - k)
        witness, generic, joint = probabilities.mean(axis=0)
        paired_difference = probabilities[:, 2] - probabilities[:, 1]
        rows.append({
            "support": n, "overlap": k, "draws_per_side": size, "replicates": args.replicates,
            "seed": args.seed, "has_witness": witness, "generic_success": generic,
            "joint_success": joint, "joint_minus_generic": joint - generic,
            "paired_standard_error": paired_difference.std(ddof=1) / math.sqrt(args.replicates),
            "joint_over_generic": joint / generic,
        })
    with args.output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
