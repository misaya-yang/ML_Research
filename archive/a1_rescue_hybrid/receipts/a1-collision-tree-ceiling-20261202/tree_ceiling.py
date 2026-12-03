"""Sharpen the witness-clock ceiling using exact recursive-restart costs. Offline only."""

import argparse
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "experiments/a1_rescue"))
from evidence import moments_ceiling


@lru_cache(None)
def costs(weights):
    size = sum(weights)
    z = {j: sum(F(w, size)**j for w in weights) for j in range(1, 9)}
    best, balanced, splits = {1: F(1)}, {1: F(1)}, {}
    for k in range(2, 9):
        best[k], splits[k] = min(
            ((best[a] + best[k - a]) * z[a] * z[k - a] / z[k], a)
            for a in range(1, k // 2 + 1))
        a, b = k // 2, k - k // 2
        balanced[k] = (balanced[a] + balanced[b]) * z[a] * z[b] / z[k]
        assert best[k] <= balanced[k]
    assert balanced[8] == 8 * z[2] * z[4] / z[8]
    return best, balanced, splits


def audit(folder, name):
    packet = folder / f"{name}_receipt.json"
    file = folder / f"{name}_per_problem.json"
    receipt = json.loads(packet.read_bytes())
    qty = receipt["planned_tasks"]
    assert qty == receipt["verified_equal_depth_tasks"]
    assert receipt["raw"]["rows"] == receipt["scored"]["rows"] == qty * receipt["planned_depth"]
    assert receipt["scored_summary_available"]
    rows = json.loads(file.read_text())
    assert len(rows) == len({r["pid"] for r in rows}) == qty
    summary = {"name": name, "n": qty, "depth": receipt["planned_depth"],
               "raw_sha256": receipt["raw"]["prefix_sha256"], "scored_sha256": receipt["scored"]["prefix_sha256"],
               "source_counts_sha256": sha256(file.read_bytes()).hexdigest(),
               "source_receipt_sha256": sha256(packet.read_bytes()).hexdigest()}
    undefined = [r["pid"] for r in rows if not r["counts"]]
    if undefined:
        return {**summary, "undefined": undefined, "full_panel_gate": "undecided"}
    by_k = {k: [] for k in range(2, 9)}
    for row in rows:
        w = tuple(sorted(row["counts"]))
        assert sum(w) == row["valid"]
        best, balanced, splits = costs(w)
        for k, entries in by_k.items():
            early, clock, original = moments_ceiling(w, k)
            # The comb-shaped tree implements early unanimity: generate the
            # (k-1)-prefix first and then compare it with one fresh label.
            assert best[k] <= early
            stronger = min(early, best[k]) / clock
            assert 1 <= stronger <= original and abs(float(original) - row["k"][str(k)]["ceiling"]) < 1e-8
            entries.append((original, stronger, best[k] < early, splits[k], balanced[k] / clock))
    results = {}
    for k, entries in by_k.items():
        original = median(e[0] for e in entries)
        assert original == F(receipt["k"][str(k)]["median_exact"])
        restricted = [e[1] for e in entries]
        mid = median(restricted)
        fixed = [e[4] for e in entries]
        results[str(k)] = {"original_early_median": float(original), "median_ceiling": float(mid),
                           "median_ceiling_exact": str(mid), "below_1_5": sum(x < F(3, 2) for x in restricted),
                           "equal_1_5": sum(x == F(3, 2) for x in restricted),
                           "above_1_5": sum(x > F(3, 2) for x in restricted),
                           "excluded_at_1_5_median": mid < F(3, 2),
                           "single_balanced_tree_median": float(median(fixed)),
                           "single_balanced_tree_median_exact": str(median(fixed)),
                           "single_balanced_tree_below_1_5": sum(x < F(3, 2) for x in fixed),
                           "recursive_strictly_cheaper_tasks": sum(e[2] for e in entries),
                           "cheapest_tree_root_split_small_side": dict(sorted(Counter(e[3] for e in entries).items()))}
    return {**summary, "k": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("name")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = audit(args.folder, args.name)
    data = json.dumps(result, indent=2) + "\n"
    if args.out:
        with args.out.open("x") as f:
            f.write(data)
    else:
        print(data, end="")
