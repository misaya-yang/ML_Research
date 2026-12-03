"""Unlabelled counting examples. Each row has one incumbent and four other sources."""

from collections import Counter
from fractions import Fraction


def assign_external_sources(degrees, totals):
    """Realize the four column totals with the requested number of successes per row."""
    remaining = list(totals)
    rows = []
    for degree in degrees:
        indices = sorted(range(4), key=remaining.__getitem__, reverse=True)[:degree]
        assert all(remaining[index] > 0 for index in indices)
        rows.append(set(indices))
        for index in indices:
            remaining[index] -= 1
    assert remaining == [0] * 4
    return rows


def anonymous_panel(high, external_totals, known_wide_only):
    # Uniform rows have five distinct patches. On mixed rows, duplicate wrong
    # patches only. Both the selected outcome and incumbent remain available.
    if high:
        all_right, all_wrong = 212 + known_wide_only, 90 + known_wide_only
        degrees = [2] * (162 - 2 * known_wide_only) + [1] * 23
        incumbents = [False] * (115 - known_wide_only) + [True] * (70 - known_wide_only)
        distinct = [4] * 36 + [5] * (149 - 2 * known_wide_only)
    else:
        all_right, all_wrong = 282, 160
        degrees = [2] * 22 + [1] * 23
        incumbents = [False] * 45
        distinct = [4] * 42 + [3] * 3

    columns = assign_external_sources(degrees, [n - all_right for n in external_totals])
    pairs = Counter({"11": all_right, "00": all_wrong})
    uniform = Fraction(all_right)
    good_columns = [all_right] * 4
    for incumbent, correct_external, size in zip(incumbents, columns, distinct):
        for index in correct_external:
            good_columns[index] += 1
        good = int(incumbent) + len(correct_external)
        assert 0 < good < size <= 5
        # Every merged slot was incorrect. The pool still offers both outcomes.
        selected = not incumbent
        pairs[f"{int(incumbent)}{int(selected)}"] += 1
        uniform += Fraction(good, size)
    assert good_columns == external_totals
    assert sum(pairs.values()) == 487
    assert pairs["11"] + pairs["10"] == 282
    assert pairs["11"] + pairs["01"] == 327
    assert uniform == 299
    oracle = all_right + len(degrees)
    return {
        "pairs_incumbent_selected": dict(sorted(pairs.items())),
        "all_right": all_right,
        "all_wrong": all_wrong,
        "mixed": len(degrees),
        "actual_pool_oracle": oracle,
        "actual_pool_errors_with_solution": oracle - 327,
        "uniform_distinct_expected_count": str(uniform),
    }


def extend_to_wide_oracle(panel, high, native_extra, external_only_extra, known_wide_only):
    # The wide-only positive in the known 13 must be counted at both endpoints.
    if high:
        # Native extras fit on incumbent-wrong rows that the selector solves.
        assert native_extra <= panel["pairs_incumbent_selected"]["01"]
        assert external_only_extra == 0
        added = 0
    else:
        added = native_extra + external_only_extra
        assert 0 <= external_only_extra and added <= panel["all_wrong"]
    return panel["actual_pool_oracle"] + 7 + known_wide_only + added
