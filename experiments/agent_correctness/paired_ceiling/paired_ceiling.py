"""Report task-paired recoverable errors from a single sealed, scored cohort."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path


MISSING = {"missing", "invalid"}
CELLS = {(True, True): "both_pass", (True, False): "left_only",
         (False, True): "right_only", (False, False): "both_fail"}
UNKNOWN_POOL = {(False, False, False)} | {(True, left, right) for left, right in product((False, True), repeat=2)}


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("A JSON object contains a duplicate key")
    return result


def read(path):
    data = path.read_bytes()
    return json.loads(data, object_pairs_hook=unique_object), sha256(data).hexdigest()


def index(rows):
    by_id = {row["id"]: row for row in rows}
    if not by_id or len(by_id) != len(rows):
        raise ValueError("Expected one row per distinct task ID in a nonempty cohort")
    return by_id


def possible_choices(aliases, grades, selections):
    """Complete only what the sealed labels and the closed candidate pool permit."""
    if grades is not None:
        options = [{grades[pick]} if pick is not None else set(grades.values()) for pick in selections]
        return {(any(grades.values()), left, right) for left, right in product(*options)}
    if not aliases:
        return UNKNOWN_POOL

    options = [(pick,) if pick is not None else aliases for pick in selections]
    states = set()
    for left_label, right_label in product(*options):
        for left, right in product((False, True), repeat=2):
            if left_label == right_label and left != right:
                continue
            states.add((left or right, left, right))
            if len({left_label, right_label}) < len(aliases):
                states.add((True, left, right))
    return states


def sum_bounds(states, metric):
    values = [[metric(*entry) for entry in task] for task in states]
    return [sum(map(min, values)), sum(map(max, values))]


def bounds(states, arms):
    # A fixed arm is used on the entire cohort. Retain the joint attainable counts.
    attainable = {(0, 0)}
    for task in states:
        increments = {(oracle - left, oracle - right) for oracle, left, right in task}
        attainable = {(left + add_left, right + add_right) for left, right in attainable
                      for add_left, add_right in increments}
    fixed = [min(pair) for pair in attainable]
    return {
        "oracle_pass": sum_bounds(states, lambda o, left, right: int(o)),
        "correct_by_arm": {arms[0]: sum_bounds(states, lambda o, left, right: int(left)),
                           arms[1]: sum_bounds(states, lambda o, left, right: int(right))},
        "right_minus_left": sum_bounds(states, lambda o, left, right: int(right) - int(left)),
        "recoverable_by_arm": {arms[0]: sum_bounds(states, lambda o, left, right: o - left),
                               arms[1]: sum_bounds(states, lambda o, left, right: o - right)},
        "at_least_one_arm_misses_solvable": sum_bounds(states, lambda o, left, right: o - (left and right)),
        "both_arms_miss_solvable": sum_bounds(states, lambda o, left, right: o - (left or right)),
        "gap_above_best_fixed_arm": [min(fixed), max(fixed)],
    }


def inspect_case(case, votes, score, arms):
    available = "unavailable" not in case
    aliases = tuple(case["candidate_sha256"]) if available else ()
    if available and not aliases:
        raise ValueError(f"Available reader has no candidates: {case['id']}")
    oracle, grades = score["oracle"], score["grades"]
    if oracle is None:
        if grades:
            raise ValueError(f"Unscored case contains candidate grades: {case['id']}")
        grades = None
    elif (not available or set(grades) != set(aliases) or not all(type(x) is bool for x in grades.values())
          or oracle is not any(grades.values())):
        raise ValueError(f"Candidate grades and oracle disagree with the fixed pool: {case['id']}")

    if set(votes) != set(arms) or set(score["choices"]) != {*arms, "historical"}:
        raise ValueError(f"Selector arms disagree across receipts: {case['id']}")
    statuses, picks, correct = [], [], []
    for arm in arms:
        status, label = votes[arm]["status"], votes[arm]["label"]
        if not available:
            valid = status == "unavailable" and label is None
        elif status == "selected":
            valid = label in aliases
        else:
            valid = status in MISSING and label is None
        choice = score["choices"][arm]
        legacy_grade = None if grades is None else grades.get(label, False)
        if not valid or choice["label"] != label or choice["correct"] is not legacy_grade:
            raise ValueError(f"Sealed vote and score disagree: {case['id']}/{arm}")
        statuses.append(status)
        picks.append(label)
        correct.append(legacy_grade if status == "selected" else None)

    historical = score["choices"]["historical"]
    if grades is None:
        history_ok = historical["label"] is None and historical["correct"] is None
    else:
        history_ok = historical["label"] in aliases and historical["correct"] is grades[historical["label"]]
    if not history_ok:
        raise ValueError(f"Historical score is inconsistent: {case['id']}")

    selection = possible_choices(aliases, grades, picks)
    delivery = {(o, left if statuses[0] not in MISSING else False, right if statuses[1] not in MISSING else False)
                for o, left, right in selection}
    return {"reader_available": available, "oracle": oracle, "candidate_count": len(aliases) if available else None,
            "passing_candidates": sum(grades.values()) if grades is not None else None,
            "arms": {arm: {"status": status, "label": pick, "scored_correct": outcome}
                     for arm, status, pick, outcome in zip(arms, statuses, picks, correct, strict=True)},
            "historical_scored_correct": historical["correct"]}, selection, delivery


def summarize(manifest, seal, scores, enrollment=None):
    if manifest["schema_version"] != 1 or seal["schema_version"] != 1:
        raise ValueError("Expected version 1 of the selector manifest and blind seal")
    arms = tuple(manifest["arms"])
    if len(arms) != 2 or "historical" in arms:
        raise ValueError("Expected exactly two prospective selection arms")
    cases = index(manifest["cases"])
    if set(cases) != set(seal["votes"]) or set(cases) != set(scores["cases"]):
        raise ValueError("The manifest, blind seal and score must have identical task IDs")
    if "sampling_frame_sha256" in manifest and enrollment is None:
        raise ValueError("Provide the signed enrollment for a sampled cohort")
    if enrollment is not None and (set(index(enrollment["entries"])) != set(cases)
                                   or enrollment["frame_sha256"] != manifest["sampling_frame_sha256"]):
        raise ValueError("The sampled manifest and signed enrollment must have identical task IDs and frame")

    table = {pool: dict.fromkeys(CELLS.values(), 0) for pool in ("solvable", "unsolvable")}
    status_counts = {arm: Counter({status: 0 for status in ("selected", "missing", "invalid", "unavailable")})
                     for arm in arms}
    known_passes, missed = dict.fromkeys(arms, 0), dict.fromkeys(arms, 0)
    either, both = 0, 0
    rows, selection, delivery = {}, [], []
    for ident, case in cases.items():
        row, completions, deliveries = inspect_case(case, seal["votes"][ident], scores["cases"][ident], arms)
        rows[ident] = row
        selection.append(completions)
        delivery.append(deliveries)
        outcomes = tuple(row["arms"][arm]["scored_correct"] for arm in arms)
        for arm, outcome in zip(arms, outcomes, strict=True):
            status_counts[arm][row["arms"][arm]["status"]] += 1
            known_passes[arm] += outcome is True
            missed[arm] += row["oracle"] is True and outcome is False
        if None not in outcomes:
            table["solvable" if row["oracle"] else "unsolvable"][CELLS[outcomes]] += 1
        if row["oracle"] is True:
            either += any(outcome is False for outcome in outcomes)
            both += all(outcome is False for outcome in outcomes)

    return {
        "tasks_enrolled": len(cases),
        "pair_order": {"left": arms[0], "right": arms[1]},
        "reader_unavailable": sum(not row["reader_available"] for row in rows.values()),
        "pool": {"solvable": sum(row["oracle"] is True for row in rows.values()),
                 "unsolvable": sum(row["oracle"] is False for row in rows.values()),
                 "unknown": sum(row["oracle"] is None for row in rows.values())},
        "vote_status_by_arm": status_counts,
        "both_votes_scored": sum(sum(cell.values()) for cell in table.values()),
        "paired_table_by_pool": table,
        "verified_delivered_passes": known_passes,
        "historical": {"pass": sum(row["historical_scored_correct"] is True for row in rows.values()),
                       "unknown": sum(row["historical_scored_correct"] is None for row in rows.values())},
        "observed_recoverable_valid_votes": {"by_arm": missed, "at_least_one": either, "both": both},
        "selection_completion_count_bounds": bounds(selection, arms),
        "sealed_delivery_count_bounds": bounds(delivery, arms),
        "cases": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "blind_seal", "scores", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--enrollment", type=Path)
    parser.add_argument("--enrollment-sha256")
    args = parser.parse_args()
    try:
        manifest, manifest_sha = read(args.manifest)
        seal, seal_sha = read(args.blind_seal)
        scores, score_sha = read(args.scores)
        if seal["manifest_sha256"] != manifest_sha or scores["blind_seal_sha256"] != seal_sha:
            raise ValueError("Manifest, seal and score SHA-256 chain does not match")
        enrollment, enrollment_sha = None, None
        if (args.enrollment is None) != (args.enrollment_sha256 is None):
            raise ValueError("Provide both the enrollment path and its frozen SHA-256")
        if args.enrollment is not None:
            enrollment, enrollment_sha = read(args.enrollment)
            if enrollment_sha != args.enrollment_sha256:
                raise ValueError("Enrollment SHA-256 does not match")
        result = summarize(manifest, seal, scores, enrollment)
        result["input_sha256"] = {"manifest": manifest_sha, "blind_seal": seal_sha, "scores": score_sha}
        if enrollment_sha is not None:
            result["input_sha256"]["enrollment"] = enrollment_sha
        data = (json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode()
        with args.output.open("xb") as writer:
            writer.write(data)
        print(f"{sha256(data).hexdigest()}  {args.output}")
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
