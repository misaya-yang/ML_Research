"""Run the locked sample-only policy on complete two-digit answers from the disjoint panel.

This implementation check was specified after inspecting the analytical costs.
Every question contributes 32 outputs. The source wrappers expose only fresh labels.
"""

import csv
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import statistics
import sys
import time

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np

from asymmetric import sample_three_by_two
from query_floor import safe_to_continue

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "experiments/pro_screen/a1_real"))
from oracle import CDFTable, IIDLabels

OUT = ROOT / "results/pro_screen/asymmetric"
SOURCE = OUT.parent / "a1_answers/drafts"
REPEATS = 32
SEED = 20261127033


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    safe_to_continue()
    start, cpu = time.monotonic(), time.process_time()
    files = [SOURCE / f"{arm}_laws_p.jsonl.gz" for arm in ("direct", "draft")]
    with (OUT / "transfer_questions.csv").open() as stream:
        expected = list(csv.DictReader(stream))
    with (SOURCE / "documents.csv").open() as stream:
        ids = [row["title"] for row in csv.DictReader(stream)]
    assert ids == [r["question"] for r in expected] and len(ids) == len(set(ids)) == 64
    rows, per_question = [], []
    with gzip.open(files[0], "rt") as direct, gzip.open(files[1], "rt") as draft:
        for index, (identifier, a, b) in enumerate(zip(ids, direct, draft, strict=True)):
            safe_to_continue()
            left, right = json.loads(a), json.loads(b)
            assert left["unique_id"] == right["unique_id"] == identifier
            p, q = (np.asarray(x["complete_answer_weights"]) for x in (left, right))
            assert p.shape == q.shape == (100,)
            weights = p * q
            mode = int(weights.argmax())
            ideal = float(weights[mode]) / math.fsum(weights)
            streams = [np.random.default_rng(np.random.SeedSequence([SEED, index, s])) for s in range(3)]
            p_oracle = IIDLabels(CDFTable(p), streams[0])
            q_oracle = IIDLabels(CDFTable(q), streams[1])
            calls = []
            hits = 0
            for rep in range(REPEATS):
                a0, b0 = p_oracle.queries, q_oracle.queries
                label, n, m = sample_three_by_two(p_oracle, q_oracle, streams[2])
                assert n == p_oracle.queries - a0 and m == q_oracle.queries - b0
                assert 0 <= label < 100 and weights[label] > 0
                hits += int(label == mode)
                calls.append(n + m)
                rows.append((identifier, rep, int(label), n, m))
                if (rep + 1) % 4 == 0:
                    delay = (time.process_time() - cpu) / .08 - (time.monotonic() - start)
                    if delay > 0:
                        time.sleep(delay)
            per_question.append((statistics.variance(calls), hits, ideal))

    path = OUT / "sampled_transfer.csv.gz"
    with path.open("wb") as handle, gzip.GzipFile(filename="", mode="wb", fileobj=handle, mtime=0) as gz:
        gz.write(b"question,rep,answer_id,p_calls,q_calls\n")
        for question, rep, label, n, m in rows:
            assert "," not in question and "\n" not in question
            gz.write(f"{question},{rep},{label},{n},{m}\n".encode())
    documents = len(ids)
    total_p, total_q = (sum(row[k] for row in rows) for k in (3, 4))
    actual = (total_p + total_q) / len(rows)
    forecast = statistics.fmean(float(r["routed"]) for r in expected)
    cost_se = math.sqrt(sum(v / REPEATS for v, _, _ in per_question)) / documents
    mode_rate = sum(h for _, h, _ in per_question) / len(rows)
    mode_ideal = statistics.fmean(f for _, _, f in per_question)
    mode_se = math.sqrt(sum(f * (1 - f) / REPEATS for _, _, f in per_question)) / documents
    result = {
        "questions": documents, "outputs_per_question": REPEATS, "completed_outputs": len(rows),
        "seed": SEED, "oracle": "Fresh IID integer-CDF labels from each frozen binary64 complete-answer law",
        "total_p_calls": total_p, "total_q_calls": total_q,
        "actual_mean_queries": actual, "analytical_mean_queries": forecast,
        "stratified_cost_mc_se": cost_se, "cost_residual_in_mc_se": (actual - forecast) / cost_se,
        "top_label_observed_rate": mode_rate, "top_label_target_mass": mode_ideal,
        "top_label_null_mc_se": mode_se, "top_label_residual_in_mc_se": (mode_rate - mode_ideal) / mode_se,
        "traces_sha256": digest(path), "input_sha256": {p.name: digest(p) for p in files},
        "sampler_sha256": digest(Path(__file__).with_name("asymmetric.py")),
        "oracle_sha256": digest(ROOT / "experiments/pro_screen/a1_real/oracle.py"),
        "neural_forwards": 0, "wall_seconds": time.monotonic() - start,
        "process_cpu_seconds": time.process_time() - cpu,
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024),
    }
    (OUT / "sampled_transfer.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("completed_outputs", "actual_mean_queries", "analytical_mean_queries",
                                             "cost_residual_in_mc_se", "top_label_residual_in_mc_se", "peak_rss_bytes")}))


if __name__ == "__main__":
    main()
