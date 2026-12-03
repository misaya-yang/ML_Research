"""Extend a verified serial replay with recursive agreement; no new model calls."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from recursive_control import recursive_method

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "a1-serial-ready-20261202")
)
from replay import deterministic_events, read_marks, summarize


def extend(directory, scored):
    prior = (directory / "replay.json").read_bytes()
    result = json.loads(prior)
    raw = (directory / "serial.raw.jsonl").read_bytes()
    if sha256(raw).hexdigest() != result["raw_sha256"]:
        raise ValueError("The serial tape differs from the verified four-arm export")
    if (sha256(scored.read_bytes()).hexdigest() if scored else None) != result[
        "scored_sha256"
    ]:
        raise ValueError("All five arms must use the same scored or unscored export")
    grouped = defaultdict(list)
    for line in raw.splitlines():
        item = json.loads(line)
        assert item["kind"] == "research"
        grouped[item["pid"]].append(item)
    assert set(grouped) == set(result["ids"]) == set(result["per_task"])
    assert result["requests"] == 32 * len(grouped)
    marks = read_marks(scored, grouped)
    for pid, rows in grouped.items():
        assert [r["sample_idx"] for r in rows] == list(range(32))
        arms = result["per_task"][pid]
        if set(arms) != {"early", "collision", "dyadic", "single_prefix"}:
            raise ValueError("Expected the verified original four arms")
        arms["recursive"] = summarize(
            rows,
            deterministic_events(rows, recursive_method),
            None if marks is None else marks[pid],
        )
    result["source_four_arm_replay_sha256"] = sha256(prior).hexdigest()
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("export", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--scored", type=Path)
    a = p.parse_args()
    d = extend(a.export, a.scored)
    with a.output.open("x") as f:
        json.dump(d, f, indent=2)
        f.write("\n")
    print({"tasks": len(d["ids"]), "existing_raw": d["requests"], "new_raw_calls": 0})
