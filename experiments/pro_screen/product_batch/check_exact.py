"""Enumerate a whole finite block using rationals, including the rejection mass."""

import argparse
import itertools
import json
from collections import Counter
from fractions import Fraction as F
from math import prod
from pathlib import Path

from sampler import removed_envelope


def count_laws(source, draws):
    law = Counter()
    for path in itertools.product(range(len(source)), repeat=draws):
        mass = prod(source[j] for j in path)
        if mass:
            counts = tuple(path.count(j) for j in range(len(source)))
            law[counts] += mass
    assert sum(law.values()) == 1
    return law


def enumerate_block(p, q, n, m):
    z = sum(x * y for x, y in zip(p, q))
    target = [x * y / z for x, y in zip(p, q)]
    laws = {key: [F(0)] * len(p) for key in ("joint", "generic_ers", "uncorrected")}
    blocks = 0
    for (a, pa), (b, qb) in itertools.product(count_laws(p, n).items(), count_laws(q, m).items()):
        blocks += 1
        collisions = sum(x * y for x, y in zip(a, b))
        if not collisions:
            continue
        block_total = {key: F(0) for key in laws}
        for i, (x, y) in enumerate(zip(a, b)):
            if not x * y:
                continue
            a_minus = tuple(v - int(j == i) for j, v in enumerate(a))
            b_minus = tuple(v - int(j == i) for j, v in enumerate(b))
            remaining = sum(v * w for v, w in zip(a_minus, b_minus))
            # Include a hypothetical unused label, as the support is unknown.
            largest_insertion = max([remaining + 1] + [
                remaining + v + w + 1 for v, w in zip(a_minus, b_minus)
            ])
            joint = removed_envelope(Counter(dict(enumerate(a))), Counter(dict(enumerate(b))), collisions, i)
            assert joint == largest_insertion and joint >= collisions
            bounds = {"joint": joint, "generic_ers": remaining + n + m - 1, "uncorrected": collisions}
            for key, bound in bounds.items():
                weight = F(x * y, bound)
                block_total[key] += weight
                laws[key][i] += pa * qb * weight
        assert all(value <= 1 for value in block_total.values())

    summary = {}
    for key, masses in laws.items():
        success = sum(masses)
        conditional = [mass / success for mass in masses]
        tv = sum(abs(x - y) for x, y in zip(conditional, target)) / 2
        summary[key] = {
            "one_block_success": str(success), "conditional_law": list(map(str, conditional)),
            "tv_to_product": str(tv), "expected_queries_repeating_this_size": str((n + m) / success),
        }
        if key != "uncorrected":
            assert tv == 0
    return {"p": list(map(str, p)), "q": list(map(str, q)), "n": n, "m": m,
            "count_vector_pairs": blocks, "target": list(map(str, target)), "methods": summary}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = [
        ([F(1, 2), F(1, 3), F(1, 6)], [F(1, 5), F(1, 5), F(3, 5)]),
        ([F(1, 2), F(1, 2), F(0)], [F(0), F(1, 3), F(2, 3)]),
        ([F(19, 20), F(1, 20), F(0)], [F(1, 100), F(4, 100), F(95, 100)]),
        ([F(1, 4)] * 4, [F(1, 2), F(1, 4), F(1, 4), F(0)]),
        ([F(1), F(0)], [F(3, 8), F(5, 8)]),
    ]
    rows = [enumerate_block(p, q, n, m) for p, q in cases for n, m in ((1, 1), (2, 3), (4, 4))]
    assert any(F(row["methods"]["uncorrected"]["tv_to_product"]) > 0 for row in rows)
    args.output.write_text(json.dumps(rows, indent=2) + "\n")
    print(f"{len(rows)} blocks/distributions; {sum(row['count_vector_pairs'] for row in rows)} count-vector pairs")


if __name__ == "__main__":
    main()
