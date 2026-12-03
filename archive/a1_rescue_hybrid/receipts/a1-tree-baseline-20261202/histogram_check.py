"""Check the stronger histogram-conditioned ordering through the planned raw cap."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
import json
from pathlib import Path

from tree_audit import trees, clean, success, to_monomials, describe


def realize(tree, tape):
    stream = iter(tape)
    used = 0

    def draw(node):
        nonlocal used
        if node == 1:
            value = next(stream)
            used += 1
            return value
        while True:
            left = draw(node[0])
            right = draw(node[1])
            if left == right:
                return left

    try:
        return draw(tree), used
    except StopIteration:
        return None, used


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    path = p.parse_args().out
    universe = trees(8)
    balanced = universe[-1]
    negative = []
    checks = []
    for budget in range(8, 33):
        common = success(balanced, budget - 8)
        good = 0
        largest = 0
        for t in universe[:-1]:
            gap = Counter(common)
            gap.subtract(success(t, budget - 8))
            coeff = to_monomials(clean(gap))
            bad = [(key, v) for key, v in coeff.items() if v < 0]
            if bad:
                negative.append(
                    {"budget": budget, "tree": describe(t), "witness": list(bad[0])}
                )
            else:
                good += 1
            largest = max(largest, len(coeff))
        checks.append(
            {
                "valid_labels": budget,
                "trees_with_coefficientwise_dominance": good,
                "max_nonzero_monomial_shapes": largest,
            }
        )
    tape = tuple(map(int, "00000011000"))
    comb = 1
    for _ in range(7):
        comb = (1, comb)
    assert realize(comb, tape) == (0, 11) and realize(balanced, tape) == (None, 11)
    # Directly tally all orderings of the small witness's multiset.
    counts = Counter()
    for bits in product((0, 1), repeat=11):
        if sum(bits) == sum(tape):
            counts["permutations"] += 1
            for t, n in ((comb, "comb"), (balanced, "balanced")):
                if realize(t, bits)[0] == 0:
                    counts[n] += 1
    out = {
        "subset": "8 leaves, every integer budget through 32",
        "checks": checks,
        "negative_coefficients": negative,
        "fixed_tape_example": {
            "tape": "00000011000",
            "comb_returns": 0,
            "balanced_censored": True,
            "uniform_same_histogram": dict(counts),
        },
    }
    with path.open("x") as file:
        json.dump(out, file, indent=2)
        file.write("\n")
    print(
        "failed coefficients",
        len(negative),
        "first",
        negative[:2],
        "same histogram",
        counts,
    )


if __name__ == "__main__":
    main()
