"""Exact private-coin integration on one verified tape. Positions count all raw calls."""
from collections import defaultdict
from fractions import Fraction as F
import json
import random


def prefix_events(rows, dyadic, next_masses):
    groups = {}
    size = 8 if dyadic else 32
    inside = 0
    survive = F(1)
    for raw, row in enumerate(rows, 1):
        answer = row["answer"]
        if not answer:
            continue
        inside += 1
        groups[answer] = groups.get(answer, 0) + 1
        if inside >= 8:
            chances = next_masses(list(groups.values()), 8)
            if chances is None:
                raise ValueError("Zero-mass continuation in the frozen prefix kernel")
            for label, prob in zip(groups, chances, strict=True):
                if prob:
                    yield raw, label, survive * prob
            survive *= 1 - sum(chances)
            if not survive:
                return
        if inside == size or (size == 8 and len(groups) > 1):
            inside, groups, size = 0, {}, 2 * size


class EndOfTape(Exception):
    pass


def deterministic_events(rows, method):
    used = 0
    def draw():
        nonlocal used
        while used < len(rows):
            used += 1
            value = rows[used-1]["answer"]
            if value:
                return value
        raise EndOfTape
    try:
        label = method(draw, 8, random.Random(0))
    except EndOfTape:
        return
    yield used, label, F(1)


def summarize(rows, events, marks=None):
    from itertools import accumulate
    durations = list(accumulate(row["duration_ns"] for row in rows))
    tokens = list(accumulate(row["n_tokens"] for row in rows))
    one_session = len({r["session"] for r in rows}) == 1
    start = rows[0]["start"]["monotonic_ns"]
    mass = defaultdict(F)
    labels = defaultdict(F)
    for pos, label, prob in events:
        if prob < 0 or not 1 <= pos <= len(rows):
            raise ValueError("Invalid private stopping mass")
        mass[pos] += prob
        labels[label] += prob
    success = sum(mass.values(), F(0))
    if success > 1:
        raise ValueError("Total return mass exceeds one")
    used = dict(mass)
    n = len(rows)
    used[n] = used.get(n, F(0)) + 1 - success  # Censored paths also consume all 32.
    def expectation(field):
        return str(sum(prob * field[pos-1] for pos, prob in used.items()))
    return {"return_probability": str(success), "censored_probability": str(1-success),
            "correct_return_probability": (str(sum((v * marks[k] for k, v in labels.items()), F(0)))
                                           if marks is not None else None),
            "label_mass": {k: str(v) for k, v in labels.items()},
            "return_mass_by_raw_position": {str(k): str(v) for k, v in mass.items()},
            "expected_billed_raw_calls": expectation(range(1, n+1)),
            "expected_billed_generation_tokens": expectation(tokens),
            "expected_sum_request_duration_ns": expectation(durations),
            "expected_elapsed_from_first_request_ns": (
                expectation([r["end"]["monotonic_ns"] - start for r in rows]) if one_session else None)}


def read_marks(path, grouped):
    if path is None:
        return None
    remaining = {(pid, r["sample_idx"]): r for pid, seq in grouped.items() for r in seq}
    marks = defaultdict(dict)
    for line in path.read_bytes().splitlines():
        row = json.loads(line)
        key = (row["pid"], row["sample_idx"])
        if key not in remaining:
            raise ValueError("Foreign, extra or duplicate scoring key")
        original = remaining.pop(key)
        if (row["extracted_answer"] != original["answer"] or row["finish_reason"] != original["finish_reason"] or
                row["n_tokens"] != original["n_tokens"] or row["correct"] not in (0, 1)):
            raise ValueError("Scoring receipt does not match the generated row")
        label = row["extracted_answer"]
        if label:
            table = marks[row["pid"]]
            if table.setdefault(label, row["correct"]) != row["correct"]:
                raise ValueError("One label received conflicting grades")
    if remaining:
        raise ValueError("Incomplete scoring receipt")
    return marks


def analyze(grouped, marks):
    from live import collision, early
    from power_prefix import next_masses
    result = {}
    for pid, rows in grouped.items():
        controls = {"single_prefix": prefix_events(rows, False, next_masses),
                    "dyadic": prefix_events(rows, True, next_masses),
                    "early": deterministic_events(rows, early),
                    "collision": deterministic_events(rows, collision)}
        result[pid] = {name: summarize(rows, events, None if marks is None else marks[pid])
                       for name, events in controls.items()}
    return result
