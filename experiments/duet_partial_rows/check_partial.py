"""Independent cell-vertex checks of the partial-row solver and receipt validator."""

import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import random

from partial_bounds import exact_interval, extreme, knots, response, toy_cases
from score_observations import probability_interval, score


def vertices(row, known, cap):
    missing = [t for t in row["coeff"] if t not in known]
    neutral = row["vocab"] - len(known) - len(missing)
    levels = {t: knots(row, t, F(0), cap) for t in missing}
    if neutral:
        levels[None] = [F(0), neutral * cap]
    fixed = sum(response(row, t, v) for t, v in known.items() if t in row["coeff"])
    rem = 1 - sum(known.values())
    values = []
    for free in levels:
        order = [t for t in levels if t != free]
        for xs in product(*(levels[t] for t in order)):
            x = rem - sum(xs)
            if min(levels[free]) <= x <= max(levels[free]):
                z = {**dict(zip(order, xs)), free: x}
                values.append(
                    fixed
                    + sum(response(row, t, v) for t, v in z.items() if t is not None)
                )
    return (min(values), max(values)) if values else None


def disjoint(weights, goal):
    W = sum(weights)
    b = F(1, 2)
    a = F(21, 20) * b
    U = [F(w, 11 * W) for w in weights]
    terms = {i: (b * x, b * x) for i, x in enumerate(U)}
    terms[len(U)] = (F(0), a - b)
    row = {"vocab": len(U) + 3, "kappa": F(21, 20), "b": b, "A": a, "coeff": terms}
    R = F(goal, 11 * W)
    known = {len(U) + 1: 1 - R}
    lo, hi = exact_interval(row, known, 1 - R)
    want = -(a - b) * R
    exists = any(
        sum(w * t for w, t in zip(weights, z)) == goal
        for z in product((0, 1), repeat=len(U))
    )
    assert (lo == want) == exists
    return {
        "weights": weights,
        "goal": goal,
        "target_lower": str(want),
        "attained_lower": str(lo),
        "yes": exists,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    rng = random.Random(20261202)
    attempts = 0
    feasible = 0
    for _ in range(50):
        row = {
            "vocab": 4,
            "b": F(2, 5),
            "A": F(3, 5),
            "kappa": F(21, 20),
            "coeff": {
                i: (F(rng.randrange(0, 7), 48), F(rng.randrange(7, 14), 48))
                for i in range(3)
            },
        }
        cap = F(rng.randint(1, 6), 8)
        known = {3: F(rng.randint(0, 7), 8)}
        oracle = vertices(row, known, cap)
        attempts += 1
        if oracle:
            g = exact_interval(row, known, cap)
            assert g == oracle
            feasible += 1
            for sign in (1, -1):
                inner, outer = extreme(row, known, cap, sign)
                assert inner <= (g[1] if sign > 0 else -g[0]) <= outer
        else:
            try:
                exact_interval(row, known, cap)
            except ValueError:
                continue
            raise AssertionError("Infeasible completion unexpectedly accepted")
    # Every possible probability in a two-entry tail gives the same row score.
    row = {
        "vocab": 3,
        "b": F(1, 4),
        "A": F(1, 2),
        "kappa": F(21, 20),
        "coeff": {0: (F(0), F(1, 8)), 1: (F(0), F(1, 8))},
    }
    assert extreme(row, {}, F(3, 4), 1, bounded={2: (F(3, 4), F(7, 8))})[1] == F(1, 8)
    for test in (
        {"logp": "-0.693", "abs_logp_error": "0.001"},
        {"probability_interval": [".499", ".501"]},
    ):
        lo, hi = probability_interval(test)
        assert lo < F(1, 2) < hi
    # Exercise a genuine parent *schema* with fabricated values. No successor call.
    import gzip

    folder = Path(__file__).resolve().parent
    with gzip.open(folder / "rows.jsonl.gz", "rt") as src:
        selected = next(
            r for r in map(json.loads, src) if r["target"] == "gpt2" and r["rank"] == 1
        )
    lock = json.loads(
        (args.root / "results/pro_screen/a1_cross/frozen_inputs.json").read_text()
    )
    rec = {
        "source": lock["per_source"]["p"]["source"],
        "doc": selected["doc"],
        "parent_native_id": selected["u"],
        "history_sha256": selected["appended_native_ids_sha256"],
        "mode": "named",
        "entries": [{"id": selected["children"][0][0], "probability": "1/4"}],
    }
    s = score(args.root, "gpt2", [rec])
    assert s["observed_rows"] == s["observed_entries"] == 1
    for bad in (
        {**rec, "source": "wrong revision"},
        {**rec, "history_sha256": "wrong prefix"},
    ):
        try:
            score(args.root, "gpt2", [bad])
        except ValueError:
            continue
        raise AssertionError("Foreign native history accepted")
    output = {
        "row_examples": toy_cases(),
        "eligible_vertex_checks": feasible,
        "total_generated_feasibility_cases": attempts,
        "disjoint_native_lower": [disjoint((2, 4, 6), 5), disjoint((2, 3, 6), 5)],
        "synthetic_input_only": rec,
        "synthetic_readout": s,
        "actual_model_calls": 0,
    }
    with args.output.open("x") as f:
        json.dump(output, f, indent=2)
        f.write("\n")
    print(feasible, output["disjoint_native_lower"], s["panel_outer"])


if __name__ == "__main__":
    main()
