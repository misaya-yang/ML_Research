"""Analyze nine archived raw streams; charge all raw positions and integrate private coins."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import random
import sys


def trace(valid, progressive, seed, next_masses, draw_index):
    start, size = 0, (8 if progressive else 32)
    rng = random.Random(seed)
    survival = F(1)
    delivered = defaultdict(F)
    blocks = []
    actual = None
    accepted_valid_position = None
    while start < len(valid) and survival:
        counts = {}
        block_mass = F(0)
        positive_steps = []
        initial = start
        for within in range(1, min(size, len(valid) - start) + 1):
            x = valid[start]
            start += 1
            counts[x] = counts.get(x, 0) + 1
            if within < 8:
                if size == 8 and len(counts) > 1:
                    break
                continue
            masses = next_masses(list(counts.values()), 8)
            if masses is None:
                assert not survival
                break
            if sum(masses):
                positive_steps.append(within)
            if actual is None:
                selection = draw_index(masses, rng)
                if selection is not None:
                    actual = list(counts)[selection]
                    accepted_valid_position = start
            for name, mass in zip(counts, masses, strict=True):
                delivered[name] += survival * mass
            block_mass += survival * sum(masses)
            survival *= 1 - sum(masses)
            if not survival:
                break
        blocks.append(
            {
                "limit": size,
                "valid_start": initial,
                "valid_draws": start - initial,
                "max_frequency": max(counts.values()),
                "positive_hazard_steps": positive_steps,
                "unconditional_return_mass": str(block_mass),
            }
        )
        size *= 2
    assert sum(delivered.values()) + survival == 1
    return {
        "blocks": blocks,
        "accepted_by_archived_seed": actual,
        "first_return_valid_position": accepted_valid_position,
        "integrated_label_masses": {k: str(v) for k, v in delivered.items() if v},
        "return_chance_same_fixed_tape": str(1 - survival),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("lock", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    frozen = args.root / "results/a1_colab/analysis"
    assert (
        sha256((frozen / "power_prefix.py").read_bytes()).hexdigest()
        == "8d9bda592a495790ace412ee90a2abbeba9f670845eae20f3719de0edeeadf6d"
    )
    assert (
        sha256((frozen / "exact_blocks.py").read_bytes()).hexdigest()
        == "7f6f7c250125dfb324ab3e0078e564500cf8f672905cb5c9c42d01538ad2038b"
    )
    sys.path.insert(0, str(frozen))
    from power_prefix import next_masses
    from exact_blocks import draw_index

    file = args.run / "live-pilot.json"
    raw = json.loads(file.read_text())
    locked = set(json.loads(args.lock.read_text())["prospective_tasks"])
    scores = defaultdict(dict)
    pool = defaultdict(Counter)
    for line in (args.run / "pilot.raw.scored.jsonl").open():
        row = json.loads(line)
        key = row["extracted_answer"]
        pool[row["pid"]][key] += 1
        if key:
            table = scores[row["pid"]]
            assert table.setdefault(key, row["correct"]) == row["correct"]
    results = []
    for rec in raw["records"]:
        if rec["method"] != "progressive":
            continue
        assert rec["calls"] == 32
        pid = rec["pid"]
        valid = [r["answer"] for r in rec["requests"] if r["answer"]]
        dyadic = trace(valid, True, rec["sampler_seed"], next_masses, draw_index)
        single = trace(valid, False, rec["sampler_seed"], next_masses, draw_index)
        assert dyadic["accepted_by_archived_seed"] == rec["label"]
        this = {
            "pid": pid,
            "rep": rec["replicate"],
            "prospective": pid in locked,
            "valid": len(valid),
        }
        for name, arm in (("dyadic", dyadic), ("single_prefix_posthoc", single)):
            raw_positions = [
                i for i, request in enumerate(rec["requests"], 1) if request["answer"]
            ]
            first = arm["first_return_valid_position"]
            arm["billed_raw_calls_on_this_seed"] = (
                raw_positions[first - 1] if first else rec["calls"]
            )
            d = arm["integrated_label_masses"]
            assert all(label in scores[pid] for label in d)
            arm["correct_return_chance_same_fixed_tape"] = str(
                sum(F(v) * scores[pid][k] for k, v in d.items())
            )
            this[name] = arm
        winner, count = Counter({k: v for k, v in pool[pid].items() if k}).most_common(
            1
        )[0]
        this["offline_leader"] = winner
        this["offline_leader_in_64"] = count
        this["online_leader_in_32"] = valid.count(winner)
        results.append(this)
    summary = {}
    for name in ("dyadic", "single_prefix_posthoc"):
        selected = [r[name] for r in results if r["prospective"]]
        probs = [F(r["return_chance_same_fixed_tape"]) for r in selected]
        miss = F(1)
        for p in probs:
            miss *= 1 - p
        summary[name] = {
            "only_private_draws_random": True,
            "six_with_positive_chance": sum(p > 0 for p in probs),
            "expected_deliveries": float(sum(probs)),
            "probability_zero": float(miss),
            "expected_correct_deliveries": float(
                sum(F(r["correct_return_chance_same_fixed_tape"]) for r in selected)
            ),
            "archived_seed_returned": sum(
                r["accepted_by_archived_seed"] is not None for r in selected
            ),
        }
    with args.output.open("x") as out:
        json.dump(
            {
                "raw_sha256": sha256(file.read_bytes()).hexdigest(),
                "locked_ids": sorted(locked),
                "summary": summary,
                "tapes": results,
            },
            out,
            indent=2,
        )
        out.write("\n")
    print(json.dumps(summary))
    for r in results:
        if r["prospective"]:
            print(
                r["pid"],
                r["rep"],
                r["valid"],
                [(b["valid_draws"], b["max_frequency"]) for b in r["dyadic"]["blocks"]],
                round(float(F(r["dyadic"]["return_chance_same_fixed_tape"])), 4),
            )


if __name__ == "__main__":
    main()
