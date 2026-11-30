"""Evaluate true expected query costs on frozen panels with one streamed row in RAM."""

import csv
import hashlib
import json
import math
from pathlib import Path
import random
import resource
import statistics
import sys
import time
import zipfile

from asymmetric import three_by_two_costs
from query_floor import header, read_row, safe_to_continue


ROOT = Path(__file__).resolve().parents[3]
RESULT = ROOT / "results/pro_screen"
OUT = RESULT / "asymmetric"
LOCAL = ROOT / "results/local_runs"
CONFIG = Path(__file__).with_name("asymmetric_protocol.json")
PANELS = {
    "cross_native": ("pro-a1-cross/distributions.npz", "a1_cross"),
    "cross_first_byte": ("pro-a1-cross/first_byte_distributions.npz", "a1_cross"),
    "gpt2_contexts": ("pro-a1-real/distributions.npz", "a1_real"),
    "complete_answers": ("pro-a1-answers/distributions.npz", "a1_answers"),
}


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_costs(streams, labels, digests, previous):
    # Small buffers also bound allocator/cache peaks if system pressure fluctuates.
    row_digests = [hashlib.sha256(), hashlib.sha256()]
    chunks = []
    p_peak = q_peak = 0.
    for start in range(0, labels, 2048):
        size = min(2048, labels-start)
        p, q = (read_row(stream, size, h) for stream, h in zip(streams, digests))
        for data, h in zip((p, q), row_digests):
            h.update(data)
        if previous is not None:
            continue
        p_peak = max(p_peak, max(p))
        q_peak = max(q_peak, max(q))
        chunks.append((math.fsum(p), math.fsum(q), math.sumprod(p,p), math.sumprod(q,q), math.sumprod(p,q),
                       math.fsum(x*x*y for x,y in zip(p,q)), math.fsum(x*y*y for x,y in zip(p,q)),
                       math.fsum((x*y)**2 for x,y in zip(p,q))))
    hashes = [h.hexdigest() for h in row_digests]
    if previous is not None:
        if previous["sha256"] != hashes:
            raise ValueError("Checkpoint data changed")
        return previous["row"], hashes
    sp,sq,pp,qq,pq,ppq,pqq,ppqq = map(math.fsum,zip(*chunks))
    p2, q2, z = pp/sp**2, qq/sq**2, pq/(sp*sq)
    p2q, pq2, p2q2 = ppq/(sp**2*sq), pqq/(sp*sq**2), ppqq/(sp*sq)**2
    m = max(p_peak/sp,q_peak/sq)
    row = three_by_two_costs(z, p2, q2, p2q, pq2, p2q2)
    row.update(Z=z, p2=p2, q2=q2, balanced_floor=2*m/z)
    return row, hashes


def describe(rows):
    costs = ("paired", "routed", "routed_p", "routed_q", "balanced_floor",
             "fixed_3p2q", "fixed_2p3q", "random_direction", "reverse_direction")
    means = {key: statistics.fmean(row[key] for row in rows) for key in costs}
    return {"documents": len(rows), "means": means,
            "fraction_saved_vs_pairs": 1 - means["routed"] / means["paired"],
            "fraction_below_balanced_floor": 1 - means["routed"] / means["balanced_floor"],
            "routed_wins_vs_pairs": sum(row["routed"] < row["paired"] for row in rows),
            "median_per_document_fraction_saved": statistics.median(1-row["routed"]/row["paired"] for row in rows)}


def bootstrap(rows, repetitions=4096):
    # Descriptive across-document uncertainty; no Monte Carlo error in the input expectations.
    randomizer = random.Random(20261127031)
    savings = []
    below = []
    for _ in range(repetitions):
        sample = randomizer.choices(rows, k=len(rows))
        routed = sum(r["routed"] for r in sample)
        savings.append(1 - routed / sum(r["paired"] for r in sample))
        below.append(1 - routed / sum(r["balanced_floor"] for r in sample))
    def interval(x):
        values = sorted(x)
        return [values[math.floor(.025*(len(x)-1))], values[math.ceil(.975*(len(x)-1))]]
    return {"n_resamples": repetitions, "seed": 20261127031, "fraction_saved_vs_pairs": interval(savings),
            "fraction_below_balanced_floor": interval(below)}


def main():
    start, cpu = time.monotonic(), time.process_time()
    safe_to_continue()
    OUT.mkdir(parents=True, exist_ok=True)
    all_rows = []
    report = {"protocol_sha256": file_hash(CONFIG), "panels": {}, "array_sha256": {}}
    fingerprint = "".join(file_hash(path)[:16] for path in
                          (Path(__file__), CONFIG, Path(__file__).with_name("asymmetric.py")))
    cache_dir = LOCAL / "pro-a1-asymmetric"
    cache_dir.mkdir(exist_ok=True)
    checkpoints = cache_dir / (fingerprint + ".jsonl")
    saved = {}
    if checkpoints.is_file():
        with checkpoints.open() as previous:
            for line in previous:
                rec = json.loads(line)
                saved[(rec["row"]["panel"], rec["row"]["doc"])] = rec
    for name, (archive_name, doc_table) in PANELS.items():
        with (RESULT / doc_table / "documents.csv").open() as stream:
            docs = list(csv.DictReader(stream))
        archive = LOCAL / archive_name
        digests = [hashlib.sha256(), hashlib.sha256()]
        rows = []
        with zipfile.ZipFile(archive) as cache, cache.open("p.npy") as p, cache.open("q.npy") as q:
            n, labels = header(p)
            assert header(q) == (n, labels) and n == len(docs)
            for index, doc in enumerate(docs):
                if index % 8 == 0:
                    safe_to_continue()
                previous = saved.get((name, index))
                row, row_hashes = read_costs((p,q), labels, digests, previous)
                if previous:
                    assert (row["title"], row["split"]) == (doc["title"], doc["split"])
                else:
                    row = dict(panel=name, doc=index, title=doc["title"], split=doc["split"], **row)
                    with checkpoints.open("a") as out:
                        out.write(json.dumps({"row": row, "sha256": row_hashes})+"\n")
                rows.append(row)
                idle = (time.process_time()-cpu)/.08 - (time.monotonic()-start)
                if idle > 0:
                    time.sleep(idle)
        hashes = dict(zip(("p", "q"), (d.hexdigest() for d in digests)))
        report["array_sha256"][name] = hashes
        if name == "cross_native":
            reference = json.loads((RESULT/"a1_cross/frozen_inputs.json").read_text())
            assert all(hashes[k] == reference["per_source"][k]["union_weights_sha256"] for k in hashes)
        elif name == "gpt2_contexts":
            reference = json.loads((RESULT/"a1_real/frozen_inputs.json").read_text())
            assert hashes == reference["probabilities_array_sha256"]
        else:
            previous = "byte_resolution" if name == "cross_first_byte" else "a1_answers"
            reference = json.loads((RESULT/previous/"summary.json").read_text())
            assert file_hash(archive) == reference["run"]["laws_sha256"]
        summary = describe(rows)
        if name == "cross_native":
            summary["test_only"] = describe([r for r in rows if r["split"] == "test"])
            summary["without_nerva_tatwine"] = describe([r for r in rows if r["title"] not in ("Nerva", "Tatwine")])
            summary["paired_document_bootstrap"] = bootstrap(rows)
        report["panels"][name] = summary
        all_rows.extend(rows)
        print(name, summary["means"]["routed"], summary["means"]["paired"], flush=True)
    with (OUT/"expected_costs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=all_rows[0])
        writer.writeheader()
        writer.writerows(all_rows)
    safe_to_continue()
    pad = (time.process_time()-cpu)/.08 - (time.monotonic()-start)
    if pad > 0:
        time.sleep(pad)
    report["resources"] = {"wall_seconds": time.monotonic()-start, "process_cpu_seconds": time.process_time()-cpu,
                           "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform=="darwin" else 1024),
                           "neural_forwards": 0, "new_model_label_draws": 0}
    (OUT/"expectation_summary.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
