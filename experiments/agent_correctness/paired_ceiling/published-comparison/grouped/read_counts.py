"""Read only published count tables. Small cells are combined before leaving this process."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from urllib.request import Request, urlopen


AUTHOR = "Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a"
BOARD = "SWE-bench/experiments/aa7cbdcf9c4d907225cfd0a1f2fd2c2948e6ca52"
RUNS = {
    "codemonkeys": (AUTHOR, "20250126_codemonkeys"),
    "blackbox": (BOARD, "20250110_blackboxai_agent_v1.1"),
    "codestory": (BOARD, "20241221_codestory_midwit_claude-3-5-sonnet_swe-search"),
    "interact": (BOARD, "20250110_learn_by_interact_claude3.5"),
    "devlo": (BOARD, "20241213_devlo"),
}
EXPECTED = dict(zip(RUNS, [287, 314, 311, 301, 291]))
FILE = {"repo": "resolved_by_repo.json", "year": "resolved_by_time.json"}


def read_table(item):
    source, axis = item
    rev, run = RUNS[source]
    url = f"https://raw.githubusercontent.com/{rev}/evaluation/verified/{run}/results/{FILE[axis]}"
    with urlopen(Request(url, headers={"User-Agent": "published-group-counts"}), timeout=25) as reply:
        data = reply.read()
    cells = json.loads(data)
    assert all(set(c) == {"resolved", "total"} for c in cells.values())
    assert all(type(c["resolved"]) is int and type(c["total"]) is int and 0 <= c["resolved"] <= c["total"]
               for c in cells.values())
    assert sum(c["total"] for c in cells.values()) == 500
    assert sum(c["resolved"] for c in cells.values()) == EXPECTED[source], (axis, source)
    return axis, source, url, sha256(data).hexdigest(), cells


def merge_small(tables):
    sizes = {name: row["total"] for name, row in tables["codemonkeys"].items()}
    for table in tables.values():
        assert {name: row["total"] for name, row in table.items()} == sizes
    small = {name for name, n in sizes.items() if n < 5}
    for name in sorted(set(sizes)-small, key=lambda k: (sizes[k], k)):
        if not small or sum(sizes[k] for k in small) >= 5:
            break
        small.add(name)
    merged = {}
    for name, n in sizes.items():
        group = "pooled_small" if name in small else name
        row = merged.setdefault(group, {"total": 0, "sources": {s: 0 for s in RUNS}})
        row["total"] += n
        for source, table in tables.items():
            row["sources"][source] += table[name]["resolved"]
    assert all(c["total"] >= 5 for c in merged.values())
    return merged


def read_counts():
    inputs, tables = {}, {axis: {} for axis in FILE}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for axis, source, url, digest, cells in pool.map(read_table, [(s, a) for a in FILE for s in RUNS]):
            inputs[f"{source}/{axis}"] = {"url": url, "sha256": digest}
            tables[axis][source] = cells
    return {"inputs": inputs, "grouped": {axis: merge_small(tables[axis]) for axis in FILE},
            "source_order": list(RUNS), "total_correct": EXPECTED, "frame_size": 500}


if __name__ == "__main__":
    print(json.dumps(read_counts(), indent=2, sort_keys=True))
