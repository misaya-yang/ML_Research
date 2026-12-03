"""Arithmetic and exact, solver-independent verification of anonymous completion certificates."""

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys


SOURCES = ("codemonkeys", "blackbox", "codestory", "interact", "devlo")
PATTERNS = tuple("".join(map(str, row)) for row in product(range(2), repeat=5))
AXES = ("repo", "year")


def residual(counts, old):
    groups = deepcopy(counts["grouped"])
    missing = []
    for task in old["known"]:
        index = {"repo": "astropy/astropy", "year": task["year"]}
        for axis, key in index.items():
            group = groups[axis][key]
            group["total"] -= 1
            for name in SOURCES:
                value = task["source_correct"][name]
                if value is None and axis == "repo":
                    missing.append((task["id"], name))
                # This gives upper bounds for residual source totals. Choosing
                # zero is also an explicit completion of the missing old grades.
                group["sources"][name] -= value or 0
    for rows in groups.values():
        assert sum(r["total"] for r in rows.values()) == 487
        assert all(0 <= v <= r["total"] for r in rows.values() for v in r["sources"].values())
    return groups, missing


def source_ceiling(groups, name):
    return {axis: sum((max(r["sources"].values()) if name is None else r["sources"][name])
                      for r in groups[axis].values()) for axis in AXES}


def arithmetic(counts, old):
    rest, missing = residual(counts, old)
    assert len(old["known"]) == 13 and sum(t["offered_any_correct"] for t in old["known"]) == 7
    assert sum(t["selected_correct"] for t in old["known"]) == 4
    assert all(name == "interact" for _, name in missing)
    best = {s: source_ceiling(rest, s)["repo"] for s in SOURCES}
    least = deepcopy(rest)
    for task in old["known"]:
        for name, value in task["source_correct"].items():
            if value is None:
                for axis, key in (("repo", "astropy/astropy"), ("year", task["year"])):
                    least[axis][key]["sources"][name] -= 1
    assert all(0 <= r["sources"][s] for axis in AXES for r in least[axis].values() for s in SOURCES)
    lower = {s: source_ceiling(least, s)["repo"] for s in SOURCES}
    assert max(lower.values()) == max(best.values())
    return {
        "full_best_direct_source_by_group": source_ceiling(counts["grouped"], None),
        "remaining_best_direct_source_by_group_upper": source_ceiling(rest, None),
        "remaining_best_direct_source_by_group_lower": source_ceiling(least, None),
        "remaining_direct_source_lower": lower, "remaining_direct_source_upper": best,
        "remaining_single_best": max(best.values()),
        "historical_selected_full": 331, "historical_selected_remaining": 327,
        "old_unknown_source_logs": missing,
    }


def check_certificate(counts, old, cert):
    assert cert["source_bit_order"] == list(SOURCES) and cert["type"] == "synthetic integer counts"
    groups, _ = residual(counts, old)
    frequencies = {}
    for axis in AXES:
        assert set(cert["patterns_by_group"][axis]) == set(groups[axis])
        total = {p: 0 for p in PATTERNS}
        for key, records in cert["patterns_by_group"][axis].items():
            assert set(records) <= set(PATTERNS) and all(type(v) is int and v >= 0 for v in records.values())
            g = groups[axis][key]
            assert sum(records.values()) == g["total"]
            for j, name in enumerate(SOURCES):
                assert sum(n for p, n in records.items() if p[j] == "1") == g["sources"][name]
            for p, n in records.items():
                total[p] += n
        frequencies[axis] = total
    hist = frequencies["repo"]
    assert hist == frequencies["year"] and sum(hist.values()) == 487
    coverage = 487 - hist["00000"]
    assert coverage == cert["remaining_actual_oracle"]
    errors = coverage-327
    # Historical errors can all be placed on mixed rows where the incumbent
    # succeeded. The remaining covered rows can all deliver a positive patch.
    mixed_right = sum(n for p, n in hist.items() if p[0] == "1" and "0" in p)
    assert 0 <= errors <= mixed_right
    assert sum(n for p, n in hist.items() if p[0] == "1") == 282
    known_uniform = sum(Fraction(t["offered_correct_count"], t["distinct_offered"]) for t in old["known"])
    expected = known_uniform + sum(Fraction(p.count("1")*n, 5) for p, n in hist.items())
    for ks, number in cert["merge_two_wrong_slots"].items():
        k = int(ks)
        assert 1 <= k <= 3 and type(number) is int and 0 <= number <= sum(n for p, n in hist.items() if p.count("1") == k)
        expected += number * (Fraction(k, 4) - Fraction(k, 5))
    assert expected == Fraction(1522, 5) # 304.4 / 500, reported to one decimal percent
    # The native ten-terminal union has 62 positive tasks beyond its incumbent.
    # One of the already-known tasks, 14369, is only positive in the wider union.
    new_positive_wide = 404 - (coverage+7) - 1
    native_on_new = min(62, new_positive_wide)
    native_inside = 62 - native_on_new
    assert 0 <= new_positive_wide <= hist["00000"] and native_inside <= coverage-282
    # Any residual wide-only positives can be carried by an excluded source.
    assert 0 <= new_positive_wide-native_on_new
    return {"remaining_coverage": coverage, "remaining_historical_recoverable_errors": errors,
            "historical_loss_vs_incumbent_possible": errors, "known_and_remaining_actual_coverage": coverage+7,
            "distinct_uniform_expected_correct_full": str(expected), "native_extra_on_new_wide_tasks": native_on_new,
            "native_extra_inside_offered_positive": native_inside,
            "additional_wide_only_by_excluded_external_in_remaining": new_positive_wide-native_on_new}


def check_population(population, old, cert):
    ns = deepcopy(population["cell_sizes"])
    assert population["returned_instance_rows"] == 0
    for t in old["known"]:
        ns["astropy/astropy"][t["year"]] -= 1
    by_cell = cert["patterns_by_cell"]
    assert set(by_cell) == set(ns)
    computed = {axis: {g: {} for g in groups} for axis, groups in cert["patterns_by_group"].items()}
    for r, years in ns.items():
        assert set(by_cell[r]) <= set(years)
        for y, n in years.items():
            records = by_cell[r].get(y, {})
            assert set(records) <= set(PATTERNS)
            assert all(type(v) is int and v >= 0 for v in records.values()) and sum(records.values()) == n
            for p, number in records.items():
                for a, g in (("repo",r),("year",y)):
                    hist = computed[a][g]
                    hist[p] = hist.get(p, 0)+number
    assert computed == cert["patterns_by_group"]
    return sum(sum(row.values()) for row in ns.values())


def availability_example(counts, old, cert):
    # Two complete worlds share truth, grouping, deduplicated patches, uniform
    # baseline and historical selection. Only availability of a failed primary
    # provider changes (valid duplicate versus missing).
    check_certificate(counts, old, cert)
    rest, _ = residual(counts, old)
    primary = {g: max(SOURCES, key=row["sources"].__getitem__) for g, row in counts["grouped"]["repo"].items()}
    direct = sum(rest["repo"][g]["sources"][s] for g, s in primary.items())
    merge_left = dict(cert["merge_two_wrong_slots"])
    examples = []
    for group, patterns in sorted(cert["patterns_by_group"]["repo"].items()):
        j = SOURCES.index(primary[group])
        for pattern, count in sorted(patterns.items()):
            k = pattern.count("1")
            if not (1 <= k <= 3 and pattern[0] == "1" and pattern[j] == "0"):
                continue
            for _ in range(min(count, merge_left[str(k)], 3-len(examples))):
                other_wrong = next(i for i in range(5) if i != j and pattern[i] == "0")
                a = [f"patch-{i}" for i in range(5)]
                a[j] = a[other_wrong]
                b = list(a)
                b[j] = None
                def distinct(slots):
                    return {p: pattern[i] for i, p in enumerate(slots) if p is not None}
                assert distinct(a) == distinct(b) and len(distinct(a)) == 4
                assert pattern[j] == "0" and pattern[0] == "1"
                examples.append({"group": group, "bits": pattern, "primary": primary[group],
                                 "other_failed_source_with_same_patch": SOURCES[other_wrong]})
                merge_left[str(k)] -= 1
    assert len(examples) == 3 and direct == 325
    return {"primary_map_from_full_group_counts": primary, "backup": SOURCES[0], "synthetic_changed_rows": examples,
            "remaining_when_primary_has_valid_duplicate": direct, "remaining_when_primary_is_missing": direct+len(examples),
            "historical_selected_in_both_worlds": 327}


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    counts, old = [json.loads((folder/f).read_text()) for f in ("counts.json", "known.json")]
    output = arithmetic(counts, old)
    output["checked_extremes"] = [
        check_certificate(counts, old, json.loads((folder/f"witness-{n}.json").read_text())) for n in (327, 396)]
    if (folder/"population.json").exists():
        population = json.loads((folder/"population.json").read_text())
        output["fixed_population_sizes_verified_on_remaining"] = [
            check_population(population, old, json.loads((folder/f"witness-{n}.json").read_text())) for n in (327,396)]
    output["missing_vs_duplicate_example"] = availability_example(counts, old, json.loads((folder/"witness-396.json").read_text()))
    output["archive_sha256"] = {f:sha256((folder/f).read_bytes()).hexdigest()
                                for f in ("counts.json","population.json","known.json","bindings.json","witness-327.json","witness-396.json")}
    print(json.dumps(output, indent=2, sort_keys=True))
