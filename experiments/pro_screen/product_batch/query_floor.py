"""Compute necessary costs from frozen models, reading only one document at a time."""

import array
import ast
import csv
import hashlib
import json
import math
from pathlib import Path
import resource
import struct
import subprocess
import sys
import time
import zipfile


ROOT = Path(__file__).resolve().parents[3]
FROZEN = ROOT / "results/pro_screen/a1_cross"
LIMIT = 64 * 1024 * 1024


def header(stream):
    if stream.read(8) != b"\x93NUMPY\x01\x00":
        raise ValueError("Expected a NumPy 1.0 array")
    length = struct.unpack("<H", stream.read(2))[0]
    meta = ast.literal_eval(stream.read(length).decode("latin1").strip())
    if meta["fortran_order"] or meta["descr"] != "<f8":
        raise ValueError("Expected row-major little-endian binary64")
    return meta["shape"]


def read_row(stream, count, digest):
    raw = stream.read(8 * count)
    if len(raw) != count * 8:
        raise ValueError("Truncated model row")
    digest.update(raw)
    data = array.array("d")
    data.frombytes(raw)
    if sys.byteorder != "little":
        data.byteswap()
    return data


def safe_to_continue():
    # On Darwin ru_maxrss is in bytes. On Linux it is in KiB.
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if peak * (1 if sys.platform == "darwin" else 1024) > LIMIT:
        raise SystemExit("RSS limit reached")
    if sys.platform == "darwin":
        pressure = subprocess.check_output(["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"], text=True)
        if int(pressure) > 1:
            raise SystemExit("macOS memory pressure elevated")


def main():
    safe_to_continue()
    start, cpu = time.monotonic(), time.process_time()
    meta = json.loads((FROZEN / "frozen_inputs.json").read_text())
    with (FROZEN / "documents.csv").open() as stream:
        documents = list(csv.DictReader(stream))
    digests = [hashlib.sha256(), hashlib.sha256()]
    results = []
    archive = ROOT / "results/local_runs/pro-a1-cross/distributions.npz"
    with zipfile.ZipFile(archive) as cache, cache.open("p.npy") as p, cache.open("q.npy") as q:
        shape = header(p)
        assert shape == header(q) == tuple(meta["distribution_shape"]) and shape[0] == len(documents)
        for i, doc in enumerate(documents):
            if i % 8 == 0:
                safe_to_continue()
            left, right = read_row(p, shape[1], digests[0]), read_row(q, shape[1], digests[1])
            p_max, q_max = max(left), max(right)
            z = math.fsum(x * y for x, y in zip(left, right))
            results.append({"title": doc["title"], "Z": z, "p_peak": p_max, "q_peak": q_max,
                            "paired_cost": 2 / z, "universal_floor": (p_max + q_max) / z,
                            "balanced_floor": 2 * max(p_max, q_max) / z})
            del left, right
            duty_budget = (time.process_time() - cpu) / .08 - (time.monotonic() - start)
            if duty_budget > 0:
                time.sleep(duty_budget)
    assert [d.hexdigest() for d in digests] == [meta["per_source"][s]["union_weights_sha256"] for s in ("p", "q")]
    out = ROOT / "results/pro_screen/product_batch"
    with (out / "query_floors.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=results[0])
        writer.writeheader()
        writer.writerows(results)
    mean = {key: math.fsum(row[key] for row in results) / len(results)
            for key in ("paired_cost", "universal_floor", "balanced_floor")}
    wall = time.monotonic() - start
    result = {"documents": len(results), "means": mean,
              "maximum_fractional_savings_for_balanced_methods": 1 - mean["balanced_floor"] / mean["paired_cost"],
              "maximum_fractional_savings_for_any_universal_method": 1 - mean["universal_floor"] / mean["paired_cost"],
              "new_model_forwards": 0, "new_sampler_draws": 0, "wall_seconds": wall,
              "process_cpu_seconds": time.process_time() - cpu, "platform": sys.platform,
              "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)}
    (out / "query_floor_summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
