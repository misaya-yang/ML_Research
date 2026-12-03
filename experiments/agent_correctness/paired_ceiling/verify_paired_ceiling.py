"""Check frozen old results and small missing-data counterexamples on CPU."""

from itertools import product
import json
from math import comb
from pathlib import Path

from paired_ceiling import possible_choices, summarize, unique_object


HERE = Path(__file__).resolve().parent
PREP = HERE.parent / "selector_replay"
ARMS = ("free", "active")


def fixture(ident, aliases, grades, picks):
    case = {"id": ident}
    if aliases:
        case["candidate_sha256"] = dict.fromkeys(aliases, "fixture")
    else:
        case["unavailable"] = "Synthetic unavailable reader"
    votes = {arm: {"status": "selected" if pick else ("missing" if aliases else "unavailable"), "label": pick}
             for arm, pick in zip(ARMS, picks, strict=True)}
    score = {"grades": grades or {}, "oracle": any(grades.values()) if grades is not None else None,
             "choices": {arm: {"label": pick, "correct": grades.get(pick, False) if grades is not None else None}
                         for arm, pick in zip(ARMS, picks, strict=True)}}
    history_pick = aliases[0] if grades is not None else None
    score["choices"]["historical"] = {"label": history_pick, "correct": grades[history_pick] if history_pick else None}
    return case, votes, score


def inputs(*fixtures):
    manifest = {"schema_version": 1, "arms": dict.fromkeys(ARMS), "cases": [case for case, _, _ in fixtures]}
    seal = {"schema_version": 1, "votes": {case["id"]: votes for case, votes, _ in fixtures}}
    scores = {"cases": {case["id"]: score for case, _, score in fixtures}}
    return manifest, seal, scores


def check_refusal(action, expected):
    try:
        action()
    except ValueError as error:
        assert expected in str(error)
    else:
        raise AssertionError(f"Expected a rejection containing {expected}")


def main():
    old = json.loads((HERE / "known-four.json").read_bytes())
    assert old["tasks_enrolled"] == old["both_votes_scored"] == 4
    assert old["verified_delivered_passes"] == {"free": 2, "active": 2}
    assert old["historical"] == {"pass": 1, "unknown": 0}
    assert old["pool"] == {"solvable": 2, "unsolvable": 2, "unknown": 0}
    assert sum(row["candidate_count"] for row in old["cases"].values()) == 20
    assert sum(row["passing_candidates"] for row in old["cases"].values()) == 9
    assert old["paired_table_by_pool"]["solvable"]["both_pass"] == 2
    assert old["paired_table_by_pool"]["unsolvable"]["both_fail"] == 2
    assert old["observed_recoverable_valid_votes"] == {"by_arm": {"free": 0, "active": 0}, "at_least_one": 0, "both": 0}

    missing = fixture("missing", "AB", {"A": True, "B": True}, (None, "A"))
    result = summarize(*inputs(missing))
    assert missing[2]["choices"]["free"]["correct"] is False
    assert result["observed_recoverable_valid_votes"]["by_arm"]["free"] == 0
    assert result["selection_completion_count_bounds"]["recoverable_by_arm"]["free"] == [0, 0]
    assert result["sealed_delivery_count_bounds"]["recoverable_by_arm"]["free"] == [1, 1]

    unavailable = fixture("unavailable", "", None, (None, None))
    unknown = summarize(*inputs(unavailable))
    assert unknown["tasks_enrolled"] == unknown["pool"]["unknown"] == unknown["reader_unavailable"] == 1
    assert unknown["selection_completion_count_bounds"]["oracle_pass"] == [0, 1]
    assert unknown["selection_completion_count_bounds"]["both_arms_miss_solvable"] == [0, 1]

    alias_one = fixture("same", "AB", None, ("A", "A"))
    assert summarize(*inputs(alias_one))["selection_completion_count_bounds"]["right_minus_left"] == [0, 0]
    alias_two = fixture("distinct", "AB", None, ("A", "B"))
    distinct = summarize(*inputs(alias_two))["selection_completion_count_bounds"]
    assert distinct["recoverable_by_arm"] == {"free": [0, 1], "active": [0, 1]}
    assert distinct["both_arms_miss_solvable"] == distinct["gap_above_best_fixed_arm"] == [0, 0]
    doubled = fixture("distinct_again", "AB", None, ("A", "B"))
    assert summarize(*inputs(alias_two, doubled))["selection_completion_count_bounds"]["gap_above_best_fixed_arm"] == [0, 1]

    bad = inputs(missing, missing)
    check_refusal(lambda: summarize(*bad), "distinct task ID")
    check_refusal(lambda: json.loads('{"case": 1, "case": 2}', object_pairs_hook=unique_object), "duplicate key")
    manifest, seal, scores = inputs(missing)
    manifest["sampling_frame_sha256"] = "fixture"
    dropped = {"frame_sha256": "fixture", "entries": [{"id": "missing"}, {"id": "another_enrolled_case"}]}
    check_refusal(lambda: summarize(manifest, seal, scores, dropped), "identical task IDs")

    checked = 0
    for n in range(1, 5):
        aliases = tuple("ABCD"[:n])
        for picks in product((None, *aliases), repeat=2):
            expected = set()
            for assignment in product((False, True), repeat=n):
                grades = dict(zip(aliases, assignment, strict=True))
                a = [picks[0]] if picks[0] is not None else aliases
                b = [picks[1]] if picks[1] is not None else aliases
                expected.update((any(assignment), grades[left], grades[right]) for left, right in product(a, b))
            assert possible_choices(aliases, None, picks) == expected
            checked += 1

    population = len({row["id"] for row in json.loads((PREP / "public-trajectory-frame.json").read_bytes())["entries"]}
                     - set(json.loads((PREP / "seen-known.json").read_bytes())))
    assert population == 487
    denominator = comb(population, 40)
    upper = max(count for count in range(population + 1) if 20 * comb(population - count, 40) >= denominator)
    assert upper == 33
    print(json.dumps({
        "four_old_tasks_consistent": True,
        "all_pass_pool_with_missing_free_vote": {
            "legacy_free_correct": False, "observed_free_selection_error": 0,
            "hypothetical_free_selection_miss_bounds": [0, 0], "free_sealed_delivery_miss_bounds": [1, 1]},
        "missing_reader": {"enrolled_tasks": 1, "graded_tasks": 0, "population_oracle_pass_bounds": [0, 1]},
        "ungraded_distinct_votes_two_candidates": {"each_arm_miss_bounds": [0, 1], "both_miss_bounds": [0, 0]},
        "duplicate_and_enrollment_mismatch_rejected": True,
        "exhaustive_vote_completion_comparisons": checked,
        "zero_seen_in_hypothetical_sample": {
            "population": population, "sample_size": 40, "one_sided_95_percent_upper_count": upper,
            "one_sided_95_percent_upper_share": upper / population},
    }, indent=2))


if __name__ == "__main__":
    main()
