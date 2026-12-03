"""Proposed development-only comparison on the 21 existing non-timing tasks."""

import argparse
from collections import defaultdict
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

from trace_diagnosis import trace


class EndOfTape(Exception):
    pass


def deterministic(method, valid, marks):
    positions = iter(valid)
    end = object()

    def draw():
        x = next(positions, end)
        if x is end:
            raise EndOfTape
        return x

    try:
        output = method(draw, 8, random.Random(0))
    except EndOfTape:
        output = None
    return (F(output is not None), F(marks.get(output, 0)))


def comparison(rows, repeats=5000, seed=20261202):
    """Resample whole tasks and reselect the strongest fixed control each time."""
    controls = ("dyadic", "early", "collision")
    names = ("single_prefix", *controls)
    exact = [
        {name: tuple(map(F, r["mean_return_and_correct"][name])) for name in names}
        for r in rows
    ]
    n = len(rows)
    means = {
        name: [sum(a[name][j] for a in exact) / n for j in (0, 1)] for name in names
    }
    best = [
        name
        for name in controls
        if means[name][0] == max(means[s][0] for s in controls)
    ]
    positives = min(
        sum(a["single_prefix"][0] > a[name][0] for a in exact) for name in best
    )
    gains = [
        means["single_prefix"][j] - max(means[name][j] for name in controls)
        for j in (0, 1)
    ]
    deltas = [
        [float(a["single_prefix"][0] - a[name][0]) for name in controls] for a in exact
    ]
    generator = random.Random(seed)
    samples = []
    for _ in range(repeats):
        drawn = generator.choices(deltas, k=n)
        samples.append(min(map(sum, zip(*drawn))) / n)
    samples.sort()
    low = samples[max(0, (repeats * 25 + 999) // 1000 - 1)]
    high = samples[(repeats * 975 + 999) // 1000 - 1]
    return {
        "best_fixed_return_controls": best,
        "return_difference": str(gains[0]),
        "correct_return_difference_vs_best_correct": str(gains[1]),
        "positive_tasks_vs_best_return_control_ties_conservative": positives,
        "paired_task_bootstrap_95_percentile": [low, high],
        "bootstrap_repeats": repeats,
        "bootstrap_seed": seed,
        "proposed_development_screen_passes": bool(
            low > 0 and gains[1] >= 0 and positives >= 2
        ),
    }


def evaluate(root, run):
    sys.path.insert(0, str(root / "results/a1_colab/analysis"))
    sys.path.insert(0, str(root / "experiments/a1_colab"))
    from power_prefix import next_masses
    from exact_blocks import draw_index
    from live import early, collision

    scorefile = run / "pilot.raw.scored.jsonl"
    pool_bytes = scorefile.read_bytes()
    assert (
        sha256(pool_bytes).hexdigest()
        == "d1f48ebefbb386b2866a9e01788e732df4e3f66368d1039d314500726d7ed89b"
    )
    timings = (run / "live-pilot.json").read_bytes()
    assert (
        sha256(timings).hexdigest()
        == "3555dc84a8774cf5cc7f989bf22764abc6073493ccf102b5cb1be545d291c57d"
    )
    omitted = set(json.loads(timings)["ids"])
    tasks = defaultdict(dict)
    labels = defaultdict(dict)
    for line in pool_bytes.splitlines():
        row = json.loads(line)
        pid, i, x = row["pid"], row["sample_idx"], row["extracted_answer"]
        if pid in omitted:
            continue
        assert i not in tasks[pid]
        tasks[pid][i] = x
        if x:
            assert labels[pid].setdefault(x, row["correct"]) == row["correct"]
    assert len(tasks) == 21
    totals = defaultdict(lambda: [F(0), F(0)])
    rows = []
    for pid, values in sorted(tasks.items()):
        assert set(values) == set(range(64))
        task = defaultdict(lambda: [F(0), F(0)])
        for start in (0, 32):
            valid = [values[j] for j in range(start, start + 32) if values[j]]
            for name, arm in (("single_prefix", False), ("dyadic", True)):
                result = trace(valid, arm, 0, next_masses, draw_index)
                masses = result["integrated_label_masses"]
                measures = (
                    F(result["return_chance_same_fixed_tape"]),
                    sum(F(v) * labels[pid][label] for label, v in masses.items()),
                )
                for i, x in enumerate(measures):
                    task[name][i] += x / 2
            for name, method in (("early", early), ("collision", collision)):
                for i, x in enumerate(deterministic(method, valid, labels[pid])):
                    task[name][i] += x / 2
        for name, ms in task.items():
            for i, x in enumerate(ms):
                totals[name][i] += x / len(tasks)
        rows.append(
            {
                "pid": pid,
                "mean_return_and_correct": {
                    n: list(map(str, x)) for n, x in task.items()
                },
            }
        )
    return {
        "input_sha256": sha256(pool_bytes).hexdigest(),
        "excluded": sorted(omitted),
        "tasks": len(tasks),
        "tapes_per_task": 2,
        "raw_calls_available_per_tape": 32,
        "unit": "task, equal-weight average of two fixed tapes",
        "primary_and_secondary": {
            n: {"return": str(ms[0]), "correct_return": str(ms[1])}
            for n, ms in totals.items()
        },
        "development_comparison": comparison(rows),
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="ICML_2027 source checkout")
    parser.add_argument("run", type=Path, help="a1-colab-premium-20261202")
    parser.add_argument("output", type=Path, help="new development-result file")
    args = parser.parse_args()
    result = evaluate(args.root, args.run)
    with args.output.open("x") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
    print(result["primary_and_secondary"])
