"""Cost-gate MC on pools15. Writes per-cell JSONL under results15/. Resume-safe."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib
from load_pools15 import cdf_of, law_array, load_scored_jsonl

KS = [2, 3, 4, 5, 6, 7, 8]
ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results15"


def cell_seed(pool, pid, null_mode, k):
    s = f"pools15|{pool}|{pid}|{null_mode}|k={k}"
    h = hashlib.sha256(s.encode()).hexdigest()
    return int(h[:8], 16) % (2**31)


def run_cell(payload):
    pool, pid, null_mode, k, p, seed = payload
    cdf = cdf_of(p)
    lib._seed(seed)
    rej = lib.rejection_cost(p, k)
    cf, cfse, cfn, cfcap = lib.adaptive(lambda r: lib.cftp_costs(cdf, k, r))
    bd, bdse, bdn, bdcap = lib.adaptive(lambda r: lib.batch_costs_single(cdf, k, r))
    base = min(cf, rej)
    return dict(
        pool=pool,
        pid=pid,
        null_mode=null_mode,
        k=k,
        top_mass=float(p.max()),
        n_labels=int(len(p)),
        rejection=float(rej),
        cftp=float(cf),
        cftp_se=float(cfse),
        cftp_reps=int(cfn),
        cftp_capped=bool(cfcap),
        ours=float(bd),
        ours_se=float(bdse),
        ours_reps=int(bdn),
        ours_capped=bool(bdcap),
        ratio=float(bd / base),
        ratio_vs_cftp=float(bd / cf),
        ratio_vs_rej=float(bd / rej),
        seed=int(seed),
    )


def _init_worker():
    # Force numba compilation once per process.
    p = np.array([0.5, 0.5], dtype=float)
    cdf = np.cumsum(p)
    cdf[-1] = 1.0
    lib._seed(1)
    lib.cftp_costs(cdf, 2, 8)
    lib.batch_costs_single(cdf, 2, 8)


def already_done(path):
    done = set()
    if not path.exists():
        return done
    with path.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            done.add((str(r["pid"]), int(r["k"])))
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", required=True, )
    ap.add_argument("--null-mode", default="singleton", choices=["singleton", "drop"])
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--ks", default="2,3,4,5,6,7,8")
    ap.add_argument("--src", default=None)
    ap.add_argument("--outdir", default=None)
    args = ap.parse_args()
    ks = [int(x) for x in args.ks.split(",")]
    paths = {
        "math500": ROOT / "pools15" / "math500.scored.jsonl",
        "aime60": ROOT / "pools15" / "aime60.scored.jsonl",
        "7b_math500": ROOT / "pools15" / "7b_math500.scored.jsonl",
    }
    src = Path(args.src) if args.src else paths[args.pool]
    outdir = Path(args.outdir) if args.outdir else RESULTS
    out = outdir / f"cost_{args.pool}_{args.null_mode}.jsonl"
    outdir.mkdir(parents=True, exist_ok=True)
    probs = load_scored_jsonl(src)
    done = already_done(out)
    jobs = []
    for pr in probs:
        labels, p, meta = law_array(pr, null_mode=args.null_mode)
        p = np.asarray(p, dtype=float)
        for k in ks:
            if (str(pr["pid"]), int(k)) in done:
                continue
            seed = cell_seed(args.pool, pr["pid"], args.null_mode, k)
            jobs.append((args.pool, pr["pid"], args.null_mode, k, p, seed))
    print(
        f"pool={args.pool} mode={args.null_mode} problems={len(probs)} "
        f"jobs={len(jobs)} already={len(done)} workers={args.workers} out={out}",
        flush=True,
    )
    if not jobs:
        print("nothing to do", flush=True)
        return
    t0 = time.time()
    n_done = 0
    with ProcessPoolExecutor(max_workers=args.workers, initializer=_init_worker) as ex, out.open("a") as fh:
        futs = [ex.submit(run_cell, job) for job in jobs]
        for fut in as_completed(futs):
            row = fut.result()
            fh.write(json.dumps(row, sort_keys=True) + "\n")
            fh.flush()
            n_done += 1
            if n_done == 1 or n_done % 50 == 0 or n_done == len(jobs):
                dt = time.time() - t0
                rate = n_done / dt if dt > 0 else 0
                eta = (len(jobs) - n_done) / rate if rate else float("inf")
                print(
                    f"  {n_done}/{len(jobs)} cells  {dt:.0f}s  {rate:.2f}/s  eta {eta:.0f}s  "
                    f"last pid={row['pid']} k={row['k']} ratio={row['ratio']:.3f}",
                    flush=True,
                )
    print("done", args.pool, args.null_mode, "seconds", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
