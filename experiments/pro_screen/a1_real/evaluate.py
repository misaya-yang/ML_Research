"""Run label-only exact samplers against two frozen categorical laws per document."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
import time

for variable in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.pro_screen.a1 import baselines
from experiments.pro_screen.product_batch import sampler
from oracle import CDFTable, IIDLabels


OUT = ROOT / "results/pro_screen/a1_real"
CACHE = ROOT / "results/local_runs/pro-a1-real"
METHODS = ("pair", "marked_cftp", "generic_ers", "adaptive_block")
FIELDS = ("label", "p_calls", "q_calls", "attempts", "blocks")


def sha(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def run_one(name, left, right, rng):
    if name == "pair":
        return baselines.paired(left, right)
    if name == "marked_cftp":
        return baselines.marked_cftp(left, right, rng)
    if name == "adaptive_block":
        label, n, m = sampler.sample_product(left, right, rng)
        batches = n.bit_length()
        return label, n, m, batches, batches
    size, calls, blocks = 1, 0, 0
    while True:
        label = sampler.sample_block(left, right, rng, size, size, generic_envelope=True)
        calls += size
        blocks += 1
        if label is not sampler._REJECT:
            return label, calls, calls, blocks, blocks
        size *= 2


def evaluate_document(doc, p, q, reps, seed, destination):
    start = time.perf_counter()
    rt, st = CDFTable(p), CDFTable(q)
    setup_seconds = time.perf_counter() - start
    draws = np.empty((len(METHODS), reps, len(FIELDS)), dtype=np.int64)
    times = []
    for m, method in enumerate(METHODS):
        streams = [np.random.default_rng(np.random.SeedSequence([seed, doc, m, i])) for i in range(3)]
        left, right = IIDLabels(rt, streams[0]), IIDLabels(st, streams[1])
        start = time.perf_counter()
        for rep in range(reps):
            n0, m0 = left.queries, right.queries
            trace = run_one(method, left, right, streams[2])
            if (trace[1], trace[2]) != (left.queries - n0, right.queries - m0):
                raise AssertionError(f"Oracle accounting mismatch on {doc=} {method=} {rep=}")
            draws[m, rep] = trace
        times.append(time.perf_counter() - start)
    temporary = destination.with_suffix(".tmp.npz")
    np.savez_compressed(temporary, draws=draws, method_seconds=times, cdf_setup_seconds=setup_seconds)
    temporary.replace(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--laws", type=Path, default=CACHE / "distributions.npz")
    parser.add_argument("--documents", type=Path, default=OUT / "documents.csv")
    parser.add_argument("--draw-dir", type=Path, default=CACHE / "draws")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--reps", type=int, default=1024)
    parser.add_argument("--seed", type=int, default=20261127)
    parser.add_argument("--skip-observed", action="store_true")
    args = parser.parse_args()
    if args.reps < 1:
        parser.error("--reps must be positive")
    with args.documents.open() as handle:
        docs = list(csv.DictReader(handle))
    with np.load(args.laws) as frozen:
        p, q = frozen["p"], frozen["q"]
        observed = frozen["observed"] if "observed" in frozen and not args.skip_observed else None
    if p.shape != q.shape or len(p.shape) != 2 or p.shape[0] != len(docs):
        raise ValueError("Document rows and the p, q matrices must agree")
    if not np.all(np.sum(p * q, axis=1) > 0):
        raise ValueError("Exact product sampling requires positive overlap in every document")
    args.draw_dir.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    signature = {
        "reps": args.reps, "seed": args.seed, "methods": list(METHODS), "fields": list(FIELDS),
        "laws_sha256": sha(args.laws), "documents_sha256": sha(args.documents), "numpy": np.__version__,
        "python": sys.version.split()[0], "source_sha256": {Path(path).name: sha(path) for path in (
            baselines.__file__, sampler.__file__, __file__, Path(__file__).with_name("oracle.py"))},
    }
    stamp = args.draw_dir / "signature.json"
    if stamp.exists() and json.loads(stamp.read_text()) != signature:
        raise ValueError("Previous draws have different inputs or settings. Use a fresh --draw-dir.")
    stamp.write_text(json.dumps(signature, indent=2) + "\n")
    for doc in range(len(docs)):
        path = args.draw_dir / f"doc-{doc:03d}.npz"
        if not path.is_file():
            evaluate_document(doc, p[doc], q[doc], args.reps, args.seed, path)
        if (doc + 1) % 8 == 0:
            print(f"{doc + 1}/{len(docs)} documents", flush=True)
    from summarize import summarize
    summarize(args.out, args.draw_dir, docs, p, q, observed, signature)


if __name__ == "__main__":
    main()
