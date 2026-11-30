"""Independent coordinate-based replay of every delivered planning witness.

Does not import any search, bitset, regression, or repair implementation.
The transition rules are transcribed from the pinned publisher's
solution-executor.ts, including the conditional same-color rule, bounds,
and stop-at-first-win semantics.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

DIRECTIONS = {"U": (0, -1), "D": (0, 1), "L": (-1, 0), "R": (1, 0)}
NAMES = dict(zip(("UP", "DOWN", "LEFT", "RIGHT"), "UDLR"))


def load_boards(raw: Path):
    by_name, by_id = {}, {}
    for level in json.loads((raw / "puzzles.json").read_text())["puzzles"]:
        item = {
            "width": level["width"],
            "floor": {(x, y) for y, row in enumerate(level["terrain"])
                      for x, cell in enumerate(row) if cell != "wall"},
            "goals": {(x, y) for y, row in enumerate(level["terrain"])
                      for x, cell in enumerate(row) if cell == "goal"},
            "player": (level["playerStart"]["x"], level["playerStart"]["y"]),
            "boxes": {(box["x"], box["y"]): box["color"] for box in level["boxStarts"]},
        }
        assert item["goals"] == {(g["x"], g["y"]) for g in level["goals"]}
        by_name[level["name"]] = by_id[level["id"]] = item
    text = (raw / "microbanLevels.ts").read_text().split("`", 2)[1]
    blocks = [b for b in re.split(r"^;\s*\d+\s*$", text, flags=re.M) if b.strip()]
    for number, block in enumerate(blocks[:10], 1):
        lines = block.strip().splitlines()
        # Publisher datasets.ts explicitly pads absent columns with floor.
        # Preserve that behavior; treating ragged missing columns as walls
        # changes the released task and breaks the source Microban #10 log.
        width = max(map(len, lines))
        cells = {(x, y): char for y, row in enumerate(lines)
                 for x, char in enumerate(row.ljust(width))}
        item = {
            "width": width,
            "floor": {point for point, char in cells.items() if char != "#"},
            "goals": {point for point, char in cells.items() if char in ".*+"},
            "player": next(point for point, char in cells.items() if char in "@+"),
            "boxes": {point: "orange" for point, char in cells.items() if char in "$*"},
        }
        by_name[f"Microban #{number}"] = by_id[f"microban-microban-{number}"] = item
    return by_name, by_id


def replay(board, tape):
    boxes, player = dict(board["boxes"]), board["player"]
    multi = len(set(boxes.values())) > 1
    for index, action in enumerate(tape):
        if action not in DIRECTIONS:
            return False, index, "unknown_action"
        dx, dy = DIRECTIONS[action]
        target = (player[0] + dx, player[1] + dy)
        if target not in board["floor"]:
            return False, index, "wall_or_bounds"
        if target in boxes:
            dest = (target[0] + dx, target[1] + dy)
            if dest not in board["floor"] or dest in boxes:
                return False, index, "push_obstacle"
            color = boxes[target]
            if multi and any(c == color and p != target and
                             abs(p[0] - dest[0]) + abs(p[1] - dest[1]) == 1
                             for p, c in boxes.items()):
                return False, index, "color_adjacency"
            del boxes[target]
            boxes[dest] = color
        player = target
        if set(boxes) <= board["goals"]:
            return True, index + 1, None
    return False, len(tape), "exhausted"


def witness_records(value, board=None):
    if isinstance(value, dict):
        board = value.get("puzzleName", value.get("board", value.get("id", board)))
        if value.get("witness") is not None:
            yield board, value["witness"], value
        for key, child in value.items():
            if key != "witness":
                yield from witness_records(child, board)
    elif isinstance(value, list):
        for child in value:
            yield from witness_records(child, board)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1] / "independent_agent")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    by_name, by_id = load_boards(args.source / "raw")
    archive_board_count = len(by_name)
    for task in json.loads((args.source / "boxoban_interface8.json").read_text())["tasks"]:
        cells = {(x, y): c for y, row in enumerate(task["board"]) for x, c in enumerate(row)}
        by_name[task["id"]] = {
            "width": len(task["board"][0]),
            "floor": {p for p, c in cells.items() if c != "#"},
            "goals": {p for p, c in cells.items() if c in ".*+"},
            "player": next(p for p, c in cells.items() if c in "@+"),
            "boxes": {p: "orange" for p, c in cells.items() if c in "$*"},
        }
    raw_count, native_success = 0, 0
    originals = {}
    for path in sorted((args.source / "raw").glob("20*.json")):
        for row in json.loads(path.read_text())["results"]:
            result = replay(by_id[row["puzzleId"]], "".join(NAMES[a] for a in row["moves"]))
            assert result[:2] == (row["solved"], row["stepsExecuted"]), (path, row, result)
            raw_count += 1
            native_success += result[0]
            originals[(row["puzzleName"], row["modelId"])] = row
    checks = []
    for path in sorted((args.source / "receipts").glob("*.json")):
        payload = json.loads(path.read_text())
        count = 0
        for board, tape, record in witness_records(payload):
            assert board in by_name, (path, board)
            result = replay(by_name[board], tape)
            assert result[0], (path.name, board, tape, result)
            if "status" in record:
                assert record["status"] == "solved", (path, board, record)
            count += 1
        checks.append({"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                       "delivered_witnesses_rechecked": count})
    contracts = 0
    for item in json.loads((args.source / "receipts/regression_census.json").read_text()):
        board = by_name[item["board"]]
        original = originals[(item["board"], item["model"])]
        assert not original["solved"]
        original_tape = "".join(NAMES[a] for a in original["moves"])
        colors = sorted(set(board["boxes"].values()))
        stride = board["width"] + 2
        def decode_position(value):
            return (value % stride - 1, value // stride - 1)
        for arm in ("real", "shuffled"):
            example = item[arm]["max_example"]
            if not example:
                continue
            assert len(example["boxes"]) == len(colors)
            boxes = {}
            for color, mask in zip(colors, example["boxes"]):
                for bit in range(int(mask).bit_length()):
                    if (int(mask) >> bit) & 1:
                        position = decode_position(bit)
                        assert position not in boxes and position in board["floor"]
                        boxes[position] = color
            player = decode_position(example["player"])
            assert player in board["floor"] and player not in boxes
            assert sorted(boxes.values()) == sorted(board["boxes"].values())
            state = {**board, "player": player, "boxes": boxes}
            assert replay(state, example["tail"])[0], (item, arm)
            if arm == "real":
                assert original_tape.endswith(example["tail"])
                # The first rejected action itself is unexecuted and is allowed.
                assert len(example["tail"]) <= len(original_tape) - original["stepsExecuted"]
            contracts += 1
    receipt = {"independent_implementation": "coordinate dictionaries, no search imports",
               "raw_replayed": raw_count, "native_success": native_success,
               "distinct_archive_boards": archive_board_count, "other_classical_boards": 8,
               "receipts": checks,
               "all_witnesses_rechecked": sum(c["delivered_witnesses_rechecked"] for c in checks),
               "concrete_suffix_contracts_rechecked": contracts,
               "suffix_scope": "begins at or after the first unexecuted action, including that action"}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
