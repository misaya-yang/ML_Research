"""Fetch pinned public inputs and construct cohort IDs without reading model outcomes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from functools import lru_cache
import hashlib
from http.client import IncompleteRead
import json
from pathlib import Path
import random
import time
from urllib.request import Request, urlopen

from run_state import guard, ledger

SALT = "resolution-law/weekend-v1/20261128"
ARCHIVES = guard.RUNS / "archives"
MATH = Path.home() / ".cache/huggingface/hub/datasets--HuggingFaceH4--MATH-500/snapshots/6e4ed1a2a79af7d8630a6b768ec859cb5af4d3be/test.jsonl"
TA_REV = "a3a2fe1eb6d52e6ef81860baff018a8df2eb8ae2"
MBPP_REV = "4bb6404fdc6cacfda99d4ac4205087b89d32030c"


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def stable_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n"


def put_once(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_text() != data:
            raise ValueError(f"Refusing to modify existing input {path}")
        return
    with path.open("x") as f:
        f.write(data)


def fetch(path, url, expected=None):
    if path.exists():
        if expected and guard.sha256_file(path) != expected:
            raise ValueError(f"Existing input hash disagrees: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": "resolution-law-public-data/1"})
            with urlopen(request, timeout=25) as response:
                raw = response.read()
            if expected and hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError(f"Pinned input hash disagrees: {path}")
            with path.open("xb") as f:
                f.write(raw)
            return
        except (IncompleteRead, TimeoutError, OSError):
            if attempt == 2:
                raise
            time.sleep(1 + attempt)


def thought_anchors(source_cache=None):
    prior = guard.REPO / "results/local_runs/restart-headroom-20261124"
    assert (prior / "dataset_revision.txt").read_text().strip() == TA_REV
    manifest = {}
    for line in (prior / "input_sha256.txt").read_text().splitlines():
        checksum, name = line.split(maxsplit=1)
        name = name.strip().removeprefix("./")
        if name.startswith("/") or ".." in Path(name).parts:
            raise ValueError("Unsafe archive member")
        manifest[name] = checksum
    root = ARCHIVES / "thought_anchors"
    def retrieve(item):
        name, checksum = item
        local = source_cache / name if source_cache else None
        if local and local.is_file() and not (root / name).exists():
            raw = local.read_bytes()
            if hashlib.sha256(raw).hexdigest() == checksum:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_bytes(raw)
        url = f"https://huggingface.co/datasets/uzaymacar/math-rollouts/resolve/{TA_REV}/{name}"
        fetch(root / name, url, checksum)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for _ in pool.map(retrieve, manifest.items()):
            pass
    put_once(root / "source.json", stable_json(dict(revision=TA_REV, files=manifest)))
    print("Verified Thought Anchors metadata", len(manifest))


@lru_cache(maxsize=18000)
def reachable(nums):
    if len(nums) == 1:
        return frozenset(nums)
    values = set()
    for i, a in enumerate(nums):
        for j in range(i + 1, len(nums)):
            b = nums[j]
            rest = [n for k, n in enumerate(nums) if k not in (i, j)]
            next_values = {a+b, a-b, b-a, a*b}
            if a:
                next_values.add(b/a)
            if b:
                next_values.add(a/b)
            for result in next_values:
                values.update(reachable(tuple(sorted([*rest, result]))))
    return frozenset(values)


def countdown():
    rng = random.Random(int(digest(SALT + "/countdown"), 16))
    rows = {}
    while len(rows) < 420:
        n = 3 + len(rows) % 2
        numbers = rng.sample(range(2, 26), n)
        targets = sorted(int(t) for t in reachable(tuple(sorted(map(Fraction, numbers))))
                         if t.denominator == 1 and 10 <= t <= 99 and t not in numbers)
        if targets:
            target = rng.choice(targets)
            key = "countdown/" + "-".join(map(str, sorted(numbers))) + "/" + str(target)
            rows.setdefault(key, dict(numbers=numbers, target=target))
    return rows


def cohorts():
    import pyarrow.parquet as pq

    mbpp_file = ARCHIVES / "mbpp/full_test.parquet"
    url = f"https://huggingface.co/datasets/google-research-datasets/mbpp/resolve/{MBPP_REV}/full/test-00000-of-00001.parquet"
    fetch(mbpp_file, url)
    mbpp = {f"mbpp/{r['task_id']}": r for r in pq.read_table(mbpp_file).to_pylist()}
    source_path = guard.REPO / "results/local_runs/native-firstpass-1qr7b1va/mbpp_source.json"
    for record in json.loads(source_path.read_text())["rows"]:
        row = record["row"]
        full = mbpp[f"mbpp/{row['task_id']}"]
        for field in ("text", "code", "test_list"):
            assert full[field] == row[field], (row["task_id"], field)
    math = {r["unique_id"]: {"problem": r["problem"], "answer": r["answer"]}
            for l in MATH.read_text().splitlines() if (r := json.loads(l))["level"] >= 3}
    cd = countdown()
    pools = {"math": math, "countdown": cd, "MBPP": mbpp,
             "cifar10": {f"cifar10/root/{i}" for i in range(3200)},
             "butterfly": {f"butterfly/root/{i}" for i in range(880)}}
    configs = {"L1": ("math", 80, 100), "L2": ("math", 24, 36), "L5": ("math", 40, 60),
               "L3": ("countdown", 120, 150), "L3b": ("countdown", 80, 120),
               "L4": ("MBPP", 80, 120), "D1": ("cifar10", 1024, 1024), "D2": ("butterfly", 256, 256)}
    hashed = {pool: {name: digest(name + "|" + SALT) for name in sorted(items)} for pool, items in pools.items()}
    cells = {}
    for cell, (pool, nd, nt) in configs.items():
        ordered = sorted(hashed[pool], key=hashed[pool].get)
        cells[cell] = {}
        for split, n in [("dev", nd), ("test", nt)]:
            ranked = [p for p in ordered if (int(hashed[pool][p][0], 16) < 8) == (split == "dev")]
            assert len(ranked) >= n
            cells[cell][split] = ranked[:n]
    for split in ("dev", "test"):
        assert set(cells["L2"][split]) <= set(cells["L5"][split]) <= set(cells["L1"][split])
    for pool, data in [("math", math), ("countdown", cd), ("MBPP", mbpp)]:
        put_once(ARCHIVES / f"{pool}_problems.json", stable_json(data))
    sources = {str(p): guard.sha256_file(p) for p in [MATH, mbpp_file, source_path,
               *(ARCHIVES / f"{s}_problems.json" for s in ("math", "countdown", "MBPP"))]}
    splits = dict(salt=SALT, rule="sha256(UTF8(id + '|' + salt)); first nibble < 8 dev; rank by hash within split",
                  source_sha256=sources, mbpp_revision=MBPP_REV, pools=hashed, cells=cells)
    dest = guard.WS / "splits.json"
    put_once(dest, json.dumps(splits, sort_keys=True, indent=1) + "\n")
    checksum = guard.sha256_file(dest)
    if checksum not in guard.LEDGER.read_text():
        ledger("SPLITS · FROZEN", ["command: python3 -B experiments/resolution_law/src/prepare_inputs.py splits",
               f"experiments/resolution_law/splits.json sha256 {checksum}",
               "Inputs contain benchmark questions, reference labels and root IDs. No generated test outcomes."])
    print("Frozen split", checksum)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["splits", "archives"])
    ap.add_argument("--source-cache", type=Path)
    args = ap.parse_args()
    if args.part == "splits":
        cohorts()
    else:
        thought_anchors(args.source_cache)
