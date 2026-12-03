"""Paid-raw-call recursive-agreement control; optional 21-task evaluation after approval."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import random
import sys


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "a1-timing-handoff-20261202"))
import shadow_prefix as previous


def recursive_draw(draw, power):
    """Independent subdraws are required on every attempt, including retries."""
    if power == 1:
        return draw()
    half = power // 2
    while True:
        left = recursive_draw(draw, half)
        right = recursive_draw(draw, power - half)
        if left == right:
            return left


def recursive_method(draw, power, rng):
    if power < 1 or power & (power - 1):
        raise ValueError("The balanced comparison requires a power of two")
    return recursive_draw(draw, power)


def coefficients(masses, power, cap):
    """Generating function through the cap. Failed child computations also cost draws."""
    if power == 1:
        return [F(i == 1) for i in range(cap + 1)]
    j = power // 2
    a = sum(x**power for x in masses) / sum(x**j for x in masses) ** 2
    child = coefficients(masses, j, cap)
    pair = [sum(child[x] * child[n - x] for x in range(n + 1)) for n in range(cap + 1)]
    pmf = [F(0)] * (cap + 1)
    for n in range(1, cap + 1):
        pmf[n] = a * pair[n] + (1 - a) * sum(
            pair[x] * pmf[n - x] for x in range(1, n + 1)
        )
    return pmf


def weakest_margin(rows, repeats=5000, seed=20261202):
    names = ("dyadic", "early", "collision", "recursive")
    exact = [
        {
            name: tuple(map(F, values))
            for name, values in row["mean_return_and_correct"].items()
        }
        for row in rows
    ]
    n = len(exact)

    def delta(name, j):
        return [r["single_prefix"][j] - r[name][j] for r in exact]

    raw = {name: delta(name, 0) for name in names}
    gains = {name: sum(v) / n for name, v in raw.items()}
    worst = min(gains.values())
    hardest = [name for name, v in gains.items() if v == worst]
    correct = min(sum(delta(name, 1)) / n for name in names)
    positive = min(sum(x > 0 for x in raw[name]) for name in hardest)
    rng = random.Random(seed)
    per_task = [tuple(float(x) for x in t) for t in zip(*(raw[name] for name in names))]
    boot = []
    for _ in range(repeats):
        selected = rng.choices(per_task, k=n)
        boot.append(min(map(sum, zip(*selected))) / n)
    boot.sort()
    low, high = (
        boot[(25 * repeats + 999) // 1000 - 1],
        boot[(975 * repeats + 999) // 1000 - 1],
    )
    return {
        "controls": list(names),
        "strongest_fixed_return": hardest,
        "return_difference": str(worst),
        "correct_return_difference_vs_best_correct": str(correct),
        "positive_task_count": positive,
        "task_bootstrap_95": [low, high],
        "replicates": repeats,
        "seed": seed,
        "proposed_screen_passes": bool(low > 0 and correct >= 0 and positive >= 2),
    }


def prospective(root, run):
    # The sealed four-arm implementation checks the input/timing hashes and
    # excludes the three GPU tasks. Extend its task means with one fixed arm.
    result = previous.evaluate(root, run)
    rows = {row["pid"]: row for row in result["rows"]}
    tasks = defaultdict(dict)
    grades = defaultdict(dict)
    for line in (run / "pilot.raw.scored.jsonl").open():
        d = json.loads(line)
        pid = d["pid"]
        if pid not in rows:
            continue
        i, x = d["sample_idx"], d["extracted_answer"]
        assert i not in tasks[pid]
        tasks[pid][i] = x
        if x:
            assert grades[pid].setdefault(x, d["correct"]) == d["correct"]
    total = [F(0), F(0)]
    for pid, tapes in tasks.items():
        assert set(tapes) == set(range(64))
        task = [F(0), F(0)]
        for start in (0, 32):
            valid = [tapes[j] for j in range(start, start + 32) if tapes[j]]
            values = previous.deterministic(recursive_method, valid, grades[pid])
            for j, value in enumerate(values):
                task[j] += value / 2
        rows[pid]["mean_return_and_correct"]["recursive"] = list(map(str, task))
        for j, value in enumerate(task):
            total[j] += value / len(rows)
    result["primary_and_secondary"]["recursive"] = {
        "return": str(total[0]),
        "correct_return": str(total[1]),
    }
    result["development_comparison"] = weakest_margin(result["rows"])
    return result


def check():
    tests = []
    law = (F(2, 3), F(1, 3))
    for power, cap in ((2, 8), (4, 10), (8, 12)):
        actual = Counter()
        for tape in product(range(2), repeat=cap):
            paid = 0

            def draw():
                nonlocal paid
                if paid == cap:
                    raise previous.EndOfTape
                paid += 1
                return tape[paid - 1]

            try:
                x = recursive_draw(draw, power)
            except previous.EndOfTape:
                continue
            weight = law[0] ** tape.count(0) * law[1] ** tape.count(1)
            actual[x, paid] += weight
        pmf = coefficients(law, power, cap)
        z = sum(p**power for p in law)
        for paid, prob in enumerate(pmf):
            for label, p in enumerate(law):
                assert actual[label, paid] == prob * p**power / z
        tests.append(
            {
                "power": power,
                "cap": cap,
                "tapes": 2**cap,
                "returned": str(sum(pmf)),
                "joint_label_and_call_count": "every coefficient checked exactly",
            }
        )
    return {"source_law": list(map(str, law)), "tests": tests}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check_arg = sub.add_parser("check")
    check_arg.add_argument("output", type=Path)
    test = sub.add_parser("evaluate")
    test.add_argument("root", type=Path)
    test.add_argument("run", type=Path)
    test.add_argument("output", type=Path)
    args = parser.parse_args()
    result = check() if args.command == "check" else prospective(args.root, args.run)
    with args.output.open("x") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
    print(result.get("development_comparison", result))
