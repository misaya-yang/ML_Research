"""Run three sample-only algorithms on the same exact, integer-ticket distributions.

From the repository root: python3 experiments/pro_screen/a1/run_bench.py
Only the pair baseline uses compiled code. It issues both scalar queries in every
iteration, including the last one, with no time cap and no geometric shortcut.
"""

import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter

for name in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"
import numpy as np

from baselines import marked_cftp

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "product_batch"))
from sampler import sample_product

MASTER_SEED = 20261127


def make_cases():
    cases = {}
    for n in (16, 64, 256):
        cases[f"uniform_N{n}"] = list(range(n)), list(range(n))
    for n in (32, 128, 512):
        for k in (1, round(n ** 0.5)):
            p = list(range(n))
            q = list(range(k)) + list(range(n, 2 * n - k))
            cases[f"flat_N{n}_k{k}"] = p, q
    for denominator in (4, 8, 16):
        p = [0] * (denominator - 1) + [2]
        q = [1] * (denominator - 1) + [2]
        cases[f"private_spikes_eps1over{denominator}"] = p, q
    # Norm-asymmetric laws with a non-uniform target on three shared atoms.
    p = [0] * 32 + [1] * 16 + [2] * 8 + [3] * 8
    q = [1] + [2] * 3 + [3] * 4 + list(range(4, 124))
    cases["asymmetric_three_shared"] = p, q
    return cases


def probabilities(tickets):
    return {key: count / len(tickets) for key, count in Counter(tickets).items()}


def descriptors(p_tickets, q_tickets):
    p, q = probabilities(p_tickets), probabilities(q_tickets)
    labels = p.keys() | q.keys()
    common = p.keys() & q.keys()
    z = sum(p[i] * q[i] for i in common)
    r_sq = sum(((p.get(i, 0.0) + q.get(i, 0.0)) / 2) ** 2 for i in labels)
    return dict(
        p_tickets=p_tickets, q_tickets=q_tickets, p_support=len(p), q_support=len(q),
        intersections=len(common), Z=z, p_l2=sum(x*x for x in p.values())**0.5,
        q_l2=sum(x*x for x in q.values())**0.5, r_l2=r_sq**0.5,
        paired_exact_mean_total=2/z, marked_exact_accept=z/(2*r_sq),
        p_infty_over_Z=max(p.values())/z, q_infty_over_Z=max(q.values())/z,
        target={i: p[i]*q[i]/z for i in sorted(common)},
    )


def seeds_for(case_index, method_index):
    seq = np.random.SeedSequence([MASTER_SEED, case_index, method_index])
    return [int(x) for x in seq.generate_state(3, dtype=np.uint64)]


def run_paired(binary, p, q, repeats, seeds):
    line = lambda xs: " ".join(map(str, xs)) + "\n"
    inp = line([repeats, seeds[0], seeds[1]]) + line([len(p), *p]) + line([len(q), *q])
    ret = subprocess.run([binary], input=inp, text=True, capture_output=True, check=True)
    for line_text in ret.stdout.splitlines():
        label, attempts = map(int, line_text.split())
        yield label, attempts, attempts, attempts, 0


def run_marked(p, q, repeats, seeds):
    r_p, r_q, r_bits = [random.Random(s) for s in seeds]
    # The probability tables are private to the simulated IID oracles.
    def draw_p():
        return p[r_p.randrange(len(p))]
    def draw_q():
        return q[r_q.randrange(len(q))]
    for _ in range(repeats):
        yield marked_cftp(draw_p, draw_q, r_bits)


def run_deleted(p, q, repeats, seeds):
    r_p, r_q, r_bits = [np.random.default_rng(s) for s in seeds]
    p = np.asarray(p, dtype=np.int64)
    q = np.asarray(q, dtype=np.int64)
    def draw_p(n):
        return p[r_p.integers(len(p), size=n)].tolist()
    def draw_q(n):
        return q[r_q.integers(len(q), size=n)].tolist()
    for _ in range(repeats):
        label, p_calls, q_calls = sample_product(draw_p, draw_q, r_bits)
        blocks = p_calls.bit_length()  # 1+2+...+2^(b-1) = 2^b-1.
        yield label, p_calls, q_calls, blocks, blocks


def summarize(case, method, rows, desc, seconds):
    p = [x["p_calls"] for x in rows]
    q = [x["q_calls"] for x in rows]
    total = [u+v for u, v in zip(p, q)]
    n = len(total)
    target = desc["target"]
    labels = Counter(x["label"] for x in rows)
    assert set(labels).issubset(target)
    tv = 0.5 * sum(abs(labels[i]/n-v) for i, v in target.items())
    return dict(
        case=case, method=method, completed=n, censored=0,
        p_calls=sum(p), q_calls=sum(q), total_calls=sum(total),
        mean_p=statistics.mean(p), mean_q=statistics.mean(q), mean_total=statistics.mean(total),
        mc_se=statistics.stdev(total)/n**0.5, median_total=float(np.median(total)),
        p95_total=int(np.quantile(total, .95, method="higher")),
        p99_total=int(np.quantile(total, .99, method="higher")), max_total=max(total),
        attempts=sum(x["attempts"] for x in rows), blocks=sum(x["blocks"] for x in rows),
        histogram_tv=tv, elapsed_seconds=seconds,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=320)
    parser.add_argument("--out", type=Path, default=REPO / "results/pro_screen/a1")
    args = parser.parse_args()
    if args.repeats < 2:
        parser.error("at least two repetitions are needed for a Monte Carlo SE")
    args.out.mkdir(parents=True, exist_ok=True)
    cases = make_cases()
    raw, summary = [], []
    manifest = {"master_seed": MASTER_SEED, "repeats": args.repeats, "cases": {},
                "platform": platform.platform(), "python": platform.python_version(),
                "numpy": np.__version__, "threads": 1,
                "paired_rng": "two seeded std::mt19937_64, uniform_int_distribution on integer tickets",
                "marked_rng": "Python random.Random per source and auxiliary stream",
                "deleted_rng": "NumPy default_rng per source and auxiliary stream"}
    with tempfile.TemporaryDirectory() as temp:
        binary = str(Path(temp) / "pair_trials")
        compiler = shutil.which("c++")
        if compiler is None:
            raise RuntimeError("C++17 compiler required for scalar paired trials")
        subprocess.run([compiler, "-O3", "-std=c++17", str(HERE / "pair_trials.cpp"), "-o", binary], check=True)
        manifest["pair_compiler"] = subprocess.check_output([compiler, "--version"], text=True).splitlines()[0]
        for case_index, (case, (p, q)) in enumerate(cases.items()):
            desc = descriptors(p, q)
            desc["seeds"] = {}
            manifest["cases"][case] = desc
            for method_index, method in enumerate(("paired", "marked_cftp", "deleted_batch")):
                seeds = seeds_for(case_index, method_index)
                desc["seeds"][method] = seeds
                begin = time.perf_counter()
                if method == "paired":
                    trials = run_paired(binary, p, q, args.repeats, seeds)
                elif method == "marked_cftp":
                    trials = run_marked(p, q, args.repeats, seeds)
                else:
                    trials = run_deleted(p, q, args.repeats, seeds)
                rows = []
                for rep, (label, p_calls, q_calls, attempts, blocks) in enumerate(trials):
                    rows.append(dict(case=case, method=method, replicate=rep, label=label,
                                     p_calls=p_calls, q_calls=q_calls, attempts=attempts, blocks=blocks))
                seconds = time.perf_counter() - begin
                assert len(rows) == args.repeats
                stat = summarize(case, method, rows, desc, seconds)
                summary.append(stat)
                raw.extend(rows)
                print(case, method, "mean total", round(stat["mean_total"], 2), "elapsed", round(seconds, 2), flush=True)
    with open(args.out / "trials.csv.gz", "wb") as raw_file:
        with gzip.GzipFile(fileobj=raw_file, mode="wb", mtime=0) as gz:
            with io.TextIOWrapper(gz, encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(raw[0])); writer.writeheader(); writer.writerows(raw)
    with (args.out / "costs.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0])); writer.writeheader(); writer.writerows(summary)
    (args.out / "design.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
