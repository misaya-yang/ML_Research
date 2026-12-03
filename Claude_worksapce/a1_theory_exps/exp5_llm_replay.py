"""Exp 5b (CPU) - replay exact samplers on empirical LLM answer pools (ICLR'27 App F.2 protocol, extended).

Oracle: for each problem, draw uniformly with replacement from its recorded generations' labels (= sampling
from the empirical answer law p-hat). Cost = generations per exact output. Run length as in their F.2: 10,000
outputs per (problem, power), or stop once >= 200 outputs and >= 1e6 draws (--quick: 200 outputs).
Rejection (early-abort, the strong variant) is computed exactly from p-hat, as in their paper.

Part A (reproduction): integer k = 2..5, CFTP vs rejection, against their Table 3 (hard-coded below, copied
from the paper text) -> checks our pools and code against theirs. Expect agreement within ~10-20% (different
random pools), larger on AIME (only 60 problems).
Part B (extension): fractional alpha in {9/4, 5/2, 11/4, 7/2, 15/4} with wald / two_stage (their rebuttal's
fractional scheme) / calibrated / rejection; integer k up to 8 with batch vs CFTP.
Reported by group (diffuse p-hat max < 0.3, concentrated > 0.7, as in their F.2/F.3).
Kill (for the paper's practical claim, not the theorem): wald/two_stage median ratio >= 1 on the diffuse group.

Input: --pools DIR (shards from exp5_llm_generate.py) and/or --pool_jsonl FILE (rows with pid and label).
"""
import glob
import gzip
import json
import math
import random
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from common import (BudgetExceeded, Categorical, Clock, Store, base_args, cell_seed, functionals, md_table,
                    run_method, split_alpha, write_text, git_rev, F_k)

EXP = "exp5_llm_replay"
PAPER_TABLE3 = {  # ICLR'27 App F.2 Table 3 / rebuttal r.335-338: (CFTP, early-abort rejection), all problems
    "7b_math500": {2: (4.67, 5.80), 3: (12.4, 40.7), 4: (28.1, 436), 5: (59.3, 5640)},
    "7b_aime": {2: (16.2, 34.4), 3: (65.3, 687), 4: (190, 14700), 5: (477, 3.34e5)},
    "1.5b_math500": {2: (12.0, 26.9), 3: (41.8, 734), 4: (111, 42500), 5: (260, 3.19e6)},
}
INT_K = [2, 3, 4, 5, 6, 8]
FRAC = ["9/4", "5/2", "11/4", "7/2", "15/4"]


def load_pools(dirs, files):
    pools = defaultdict(lambda: defaultdict(list))  # tag -> pid -> labels
    for d in dirs or []:
        for tagdir in sorted(Path(d).glob("*")) if not list(Path(d).glob("*.jsonl.gz")) else [Path(d)]:
            for f in sorted(tagdir.glob("*.jsonl.gz")):
                with gzip.open(f, "rt") as h:
                    for line in h:
                        r = json.loads(line)
                        pools[tagdir.name][r["pid"]].append(r["label"])
    for f in files or []:
        op = gzip.open if f.endswith(".gz") else open
        with op(f, "rt") as h:
            for line in h:
                r = json.loads(line)
                pools[Path(f).stem.split(".")[0]][str(r["pid"])].append(str(r.get("label", r.get("answer"))))
    return pools


def law(labels):
    c = Counter(labels)
    vals = np.array(sorted(c.values(), reverse=True), float)
    return vals / vals.sum()


def methods_for(alpha):
    _, k, b = split_alpha(alpha)
    if b:
        return ["wald", "two_stage", "calibrated"]
    return ["cftp", "batch"]


def one_cell(job):
    key, p, alpha, meth, max_out, min_out, budget, hard_cap = job
    o = Categorical(p, cell_seed(key))
    rng = random.Random(cell_seed(key, "rng"))
    costs, censored = [], 0
    while len(costs) < max_out and not (len(costs) >= min_out and o.n >= budget):
        start = o.n
        o.start_output(hard_cap)
        try:
            run_method(meth, o, rng, alpha)
            costs.append(o.n - start)
        except BudgetExceeded:
            censored += 1
            costs.append(hard_cap)
            o.n = start + hard_cap
        if censored >= 5:
            break
    a = np.array(costs, float)
    return key, {"n": len(a), "mean": float(a.mean()), "se": float(a.std(ddof=1) / math.sqrt(len(a))) if len(a) > 1
                 else None, "censored": censored}


def run(args):
    pools = load_pools(args.pools, args.pool_jsonl)
    if not pools:
        raise SystemExit("no pools found: pass --pools DIR or --pool_jsonl FILE")
    store = Store(args.out, EXP)
    clock = Clock(args.max_hours)
    max_out, min_out, budget = (200, 200, 2e5) if args.quick else (10000, 200, 1e6)
    alphas = [str(k) for k in INT_K] + FRAC
    jobs = []
    for tag, probs in pools.items():
        pids = sorted(probs)[:args.limit] if args.limit else sorted(probs)
        for pid in pids:
            p = law(probs[pid])
            pkey = f"{tag}|{pid}|law"
            if not store.has(pkey):
                rec = {"kind": "law", "tag": tag, "pid": pid, "n_gen": len(probs[pid]), "support": len(p),
                       "pmax": float(p[0]), "none_share": probs[pid].count("<none>") / len(probs[pid])}
                for a in alphas:
                    fx = functionals(a, p.tolist(), [1] * len(p))
                    rec[f"R|{a}"] = fx["R"]
                    rec[f"mu_k|{a}"] = fx["mu_k"]
                    rec[f"rejection|{a}"] = fx["rejection_exact"]
                    rec[f"lower|{a}"] = fx["lower_bound"]
                    if "/" not in a:
                        rec[f"F_k|{a}"] = F_k(int(a), p.tolist(), [1] * len(p))
                store.put(pkey, rec)
            for a in alphas:
                for meth in methods_for(a):
                    key = f"{tag}|{pid}|{a}|{meth}"
                    if not store.has(key):
                        guess = store.done[pkey][f"rejection|{a}"]
                        jobs.append((key, p, a, meth, max_out, min_out, budget, int(min(1e8, max(1e5, 100 * guess)))))
    print(f"{len(jobs)} cells to run", flush=True)
    with Pool(args.workers) as pool:
        for key, res in pool.imap_unordered(one_cell, jobs, chunksize=4):
            tag, pid, a, meth = key.split("|")
            store.put(key, {"kind": "cost", "tag": tag, "pid": pid, "alpha": a, "method": meth, **res,
                            "git": git_rev()})
            if clock.over():
                print("time limit reached; rerun to resume")
                pool.terminate()
                return


def summarize(args):
    store = Store(args.out, EXP)
    laws = {(r["tag"], r["pid"]): r for r in store.records() if r.get("kind") == "law"}
    cost = defaultdict(dict)
    for r in store.records():
        if r.get("kind") == "cost":
            cost[(r["tag"], r["pid"], r["alpha"])][r["method"]] = r
    tags = sorted({t for t, _ in laws})
    rep, ext = [], []
    for tag in tags:
        pids = [pid for t, pid in laws if t == tag]
        groups = {"all": pids, "diffuse": [p for p in pids if laws[(tag, p)]["pmax"] < 0.3],
                  "concentrated": [p for p in pids if laws[(tag, p)]["pmax"] > 0.7]}
        for k in range(2, 6):
            a = str(k)
            c = [cost[(tag, p, a)]["cftp"]["mean"] for p in pids if "cftp" in cost.get((tag, p, a), {})]
            rj = [laws[(tag, p)][f"rejection|{a}"] for p in pids]
            pe = [cost[(tag, p, a)]["cftp"]["mean"] / laws[(tag, p)][f"mu_k|{a}"] for p in pids
                  if "cftp" in cost.get((tag, p, a), {})]
            paper = next((v[k] for key, v in PAPER_TABLE3.items() if tag.startswith(key)), (None, None))
            rep.append({"pools": tag, "k": k, "problems": len(c), "CFTP mean": float(np.mean(c)) if c else None,
                        "paper CFTP": paper[0], "rejection mean": float(np.mean(rj)), "paper rejection": paper[1],
                        "median N/mu_k": float(np.median(pe)) if pe else None})
        for gname, gp in groups.items():
            for a in FRAC + [str(k) for k in INT_K]:
                rows = [cost.get((tag, p, a), {}) for p in gp]
                rows = [r for r in rows if r]
                if not rows:
                    continue
                if "/" in a:
                    w = [r["wald"]["mean"] for r in rows if "wald" in r]
                    t = [r["two_stage"]["mean"] for r in rows if "two_stage" in r]
                    cb = [r["calibrated"]["mean"] for r in rows if "calibrated" in r]
                    rat = [r["wald"]["mean"] / r["two_stage"]["mean"] for r in rows if "wald" in r and "two_stage" in r]
                    ext.append({"pools": tag, "group": gname, "alpha": a, "problems": len(rows),
                                "wald mean": np.mean(w), "two_stage mean": np.mean(t), "calibrated mean": np.mean(cb),
                                "median wald/two_stage": float(np.median(rat)),
                                "wald wins": f"{sum(x < 1 for x in rat)}/{len(rat)}"})
                else:
                    b = [r["batch"]["mean"] for r in rows if "batch" in r]
                    c = [r["cftp"]["mean"] for r in rows if "cftp" in r]
                    rat = [r["batch"]["mean"] / r["cftp"]["mean"] for r in rows if "batch" in r and "cftp" in r]
                    ext.append({"pools": tag, "group": gname, "alpha": a, "problems": len(rows),
                                "batch mean": np.mean(b), "cftp mean": np.mean(c),
                                "median batch/cftp": float(np.median(rat)),
                                "batch wins": f"{sum(x < 1 for x in rat)}/{len(rat)}"})
    text = ["# Exp 5b: replay on LLM answer pools", "",
            "## A. Reproduction of ICLR'27 Table 3 (generations per exact output, mean over problems)", "",
            md_table(rep, ["pools", "k", "problems", "CFTP mean", "paper CFTP", "rejection mean", "paper rejection",
                           "median N/mu_k"]), "",
            "## B. Extension: fractional alpha (wald vs their rebuttal's two-stage) and large k (batch vs CFTP)", "",
            md_table([r for r in ext if "/" in r["alpha"]],
                     ["pools", "group", "alpha", "problems", "wald mean", "two_stage mean", "calibrated mean",
                      "median wald/two_stage", "wald wins"]), "",
            md_table([r for r in ext if "/" not in r["alpha"]],
                     ["pools", "group", "alpha", "problems", "batch mean", "cftp mean", "median batch/cftp",
                      "batch wins"])]
    write_text(store.dir / "SUMMARY.md", "\n".join(text) + "\n")
    if args.export_laws:
        # export the 20 most diffuse laws for exp3 --pools
        raw = load_pools(args.pools, args.pool_jsonl)
        rows = sorted(laws.items(), key=lambda kv: kv[1]["pmax"])[:20]
        with open(args.export_laws, "w") as f:
            for (tag, pid), r in rows:
                f.write(json.dumps({"name": f"{tag}:{pid}", "probs": law(raw[tag][pid]).tolist()}) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    ap = base_args(__doc__)
    ap.add_argument("--pools", nargs="*", help="dir(s) of shards written by exp5_llm_generate.py (OUT/pools)")
    ap.add_argument("--pool_jsonl", nargs="*", help="JSONL(.gz) with fields pid and label (or answer)")
    ap.add_argument("--limit", type=int, default=None, help="first N problems per pool")
    ap.add_argument("--workers", type=int, default=max(1, __import__("os").cpu_count() - 1))
    ap.add_argument("--export_laws", default=None, help="write the 20 most diffuse p-hat laws here for exp3 --pools")
    a = ap.parse_args()
    if not a.summarize_only:
        run(a)
    summarize(a)
