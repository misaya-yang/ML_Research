"""Exp 5b (CPU) - replay exact samplers on empirical LLM answer pools (ICLR'27 App F.2 protocol, extended).

Oracle: for each problem, draw uniformly with replacement from its recorded generations' labels (= sampling from
the empirical answer law p-hat). Cost = generations per exact output. Run length as in their F.2: 10,000 outputs
per (problem, power), or stop once >= 200 outputs and >= 1e6 draws (--quick: 200 outputs). Rejection (early-abort,
the strong variant) is computed exactly from p-hat, as in their paper.

A (reproduction): integer k = 2..5, CFTP vs rejection, against their Table 3 (hard-coded below, copied from the
  paper text). Use --subsample paper to cut each pool to their sizes (7B MATH500 87, 7B AIME 64, 1.5B MATH500 328);
  expect agreement within ~10-20% (different random pools), looser on AIME (60 problems).
B (extension): fractional alpha (wald / two_stage = their rebuttal's scheme / calibrated / rejection) and integer
  k (batch vs CFTP), by group (diffuse p-hat max < 0.3, concentrated > 0.7, as in their F.2/F.3).
C (price of exactness): cost / mu_k (ICLR'27 Thm 2 lower bound for every exact integer sampler), cost / F_k (our
  integer theorem: OPT_k in [log2/12, 720] F_k), and for fractional alpha cost / ((1-beta) R) (our lower bound).
--grid paper: k in {2..6, 8}, alpha in {9/4, 5/2, 11/4, 7/2, 15/4};  --grid extreme: k = 2..12, 14, 16, 20, 24, 28, 32
and alpha = k + j/8 for k = 2..7, j = 1..7. CFTP's cost grows like 2^(k-1) on near-coins, so cells that hit
--hard_cap are recorded as censored (their mean is then a lower bound, shown with ">=").
Kill (for the paper's practical claim, not the theorem): wald/two_stage median ratio >= 1 on the diffuse group.

Input: --pools DIR (OUT/pools from exp5_llm_generate.py) and/or --pool_jsonl FILE (rows with pid and label).
Split across machines with --shard i --nshards n (each writes its own subdirectory; the summary merges them).
"""
import gzip
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from common import (BudgetExceeded, Categorical, Clock, Store, base_args, cell_seed, F_k, Z, md_table, mu,
                    run_method, split_alpha, write_text, git_rev)

EXP = "exp5_llm_replay"
PAPER_TABLE3 = {  # ICLR'27 App F.2 Table 3 / rebuttal r.335-338: (CFTP, early-abort rejection), all problems
    "qwen7b_math500": {2: (4.67, 5.80), 3: (12.4, 40.7), 4: (28.1, 436), 5: (59.3, 5640)},
    "qwen7b_aime": {2: (16.2, 34.4), 3: (65.3, 687), 4: (190, 14700), 5: (477, 3.34e5)},
    "qwen1.5b_math500": {2: (12.0, 26.9), 3: (41.8, 734), 4: (111, 42500), 5: (260, 3.19e6)},
}
PAPER_QUESTIONS = {"qwen7b_math500": 500, "qwen7b_aime": 60, "qwen1.5b_math500": 500}
PAPER_SIZES = {"qwen7b_math500": 87, "qwen7b_aime": 64, "qwen1.5b_math500": 328}
LEGACY = {"7b_math500": "qwen7b_math500", "7b_aime": "qwen7b_aime", "1.5b_math500": "qwen1.5b_math500"}


def grid(name):
    if name == "extreme":
        ks = list(range(2, 13)) + [14, 16, 20, 24, 28, 32]
        fr = [f"{8 * k + j}/8" for k in range(2, 8) for j in range(1, 8)]
        return [str(k) for k in ks], [str(__import__("fractions").Fraction(f)) for f in fr]
    return [str(k) for k in (2, 3, 4, 5, 6, 8)], ["9/4", "5/2", "11/4", "7/2", "15/4"]


def dsgroup(d):
    return "aime" if d.startswith("aime") else d


def load_pools(dirs, files, subsample=None):
    pools = defaultdict(lambda: defaultdict(list))  # tag -> pid -> [(idx, label)]
    for d in dirs or []:
        d = Path(d)
        for f in sorted(d.rglob("*.jsonl.gz")):
            rel = f.relative_to(d).parts
            if len(rel) == 3:  # model/dataset/file
                tag = f"{rel[0]}_{dsgroup(rel[1])}"
            elif len(rel) == 2:  # legacy preset/file
                tag = LEGACY.get(rel[0], rel[0])
            else:
                tag = d.name
            with gzip.open(f, "rt") as h:
                for line in h:
                    r = json.loads(line)
                    pools[tag][r["pid"]].append((r.get("idx", 0), r["label"]))
    for f in files or []:
        op = gzip.open if f.endswith(".gz") else open
        with op(f, "rt") as h:
            for j, line in enumerate(h):
                r = json.loads(line)
                pools[Path(f).stem.split(".")[0]][str(r["pid"])].append((r.get("idx", j),
                                                                          str(r.get("label", r.get("answer")))))
    out = {}
    for tag, probs in pools.items():
        n = PAPER_SIZES.get(tag) if subsample == "paper" else (int(subsample) if subsample else None)
        if subsample == "paper" and n is None:
            continue
        out[tag] = {}
        for pid, v in probs.items():
            by_index = {}
            for idx, label in v:
                if n is not None and idx >= n:
                    continue
                if idx < 0 or idx in by_index:
                    raise ValueError(f"{tag}/{pid}: invalid or duplicate sample index {idx}")
                by_index[idx] = label
            if subsample == "paper" and set(by_index) != set(range(n)):
                raise ValueError(f"{tag}/{pid}: expected contiguous sample indices 0..{n-1}")
            out[tag][pid] = [by_index[i] for i in sorted(by_index)]
    return out


def validate_table3_pools(pools):
    actual = {tag: len(qs) for tag, qs in pools.items()}
    if actual != PAPER_QUESTIONS:
        raise ValueError(f"Table 3 requires complete pools: expected {PAPER_QUESTIONS}, observed {actual}")
    return actual


def selected_grid(args):
    return (["2", "3", "4", "5"], []) if args.table3_only else grid(args.grid)


def law(labels):
    c = Counter(labels)
    vals = np.array(sorted(c.values(), reverse=True), float)
    return vals / vals.sum()


def methods_for(alpha):
    _, k, b = split_alpha(alpha)
    return ["wald", "two_stage", "calibrated"] if b else ["cftp", "batch"]


def law_record(job):
    key, tag, pid, labels, ints, fracs = job
    p = law(labels)
    M, C = p.tolist(), [1] * len(p)
    rec = {"kind": "law", "tag": tag, "pid": pid, "n_gen": len(labels), "support": len(p), "pmax": float(p[0]),
           "none_share": labels.count("<none>") / len(labels), "probs": M}
    mus = {}
    for a in ints + fracs:
        af, k, b = split_alpha(a)
        if k not in mus:
            mus[k] = mu(k, M, C)
        Zk, Za = Z(k, M, C), Z(float(af), M, C)
        lk = 2 + sum(Z(j, M, C) for j in range(2, k)) if k >= 2 else 1
        rec[f"mu_k|{a}"] = mus[k]
        if b:
            R = Z(float(af) - 1, M, C) / Za
            rec[f"R|{a}"] = R
            rec[f"lower|{a}"] = (1 - float(b)) * R
            rec[f"rejection|{a}"] = R + lk / Za
        else:
            rec[f"rejection|{a}"] = lk / Zk
            rec[f"F_k|{a}"] = F_k(k, M, C)
    return key, rec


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
                 else None, "censored": censored, "cap": hard_cap}


def exp_dir(args):
    sub = f"_sub{args.subsample}" if args.subsample else ""
    return f"{EXP}{sub}_{args.grid}" + ("_table3_only" if args.table3_only else "")


def mine(pid, args):
    return int(hashlib.sha256(pid.encode()).hexdigest()[:8], 16) % args.nshards == args.shard


def run(args):
    pools = load_pools(args.pools, args.pool_jsonl, args.subsample)
    if args.table3_only:
        print("Verified Table 3 pool coverage:", validate_table3_pools(pools))
    if args.validate_pools_only:
        return
    if not pools:
        raise SystemExit("no pools found: pass --pools DIR or --pool_jsonl FILE")
    name = exp_dir(args) + (f"/shard{args.shard}of{args.nshards}" if args.nshards > 1 else "")
    store = Store(args.out, name)
    clock = Clock(args.max_hours)
    max_out, min_out, budget = (200, 200, 2e5) if args.quick else (10000, 200, 1e6)
    ints, fracs = selected_grid(args)
    with Pool(args.workers) as pool:
        lj = []
        for tag, probs in pools.items():
            pids = sorted(probs)[:args.limit] if args.limit else sorted(probs)
            for pid in pids:
                if mine(pid, args) and len(probs[pid]) >= args.min_gens and not store.has(f"{tag}|{pid}|law"):
                    lj.append((f"{tag}|{pid}|law", tag, pid, probs[pid], ints, fracs))
        print(f"{len(lj)} laws to compute", flush=True)
        for key, rec in pool.imap_unordered(law_record, lj, chunksize=4):
            store.put(key, rec)
        jobs = []
        for key, rec in list(store.done.items()):
            if rec.get("kind") != "law":
                continue
            p = np.array(rec["probs"])
            for a in ints + fracs:
                for meth in (["cftp"] if args.table3_only else methods_for(a)):
                    ck = f"{rec['tag']}|{rec['pid']}|{a}|{meth}"
                    if not store.has(ck):
                        guess = rec[f"rejection|{a}"]
                        cap = int(min(args.hard_cap, max(1e5, 100 * guess)))
                        jobs.append((ck, p, a, meth, max_out, min_out, budget, cap))
        print(f"{len(jobs)} cells to run on {args.workers} workers", flush=True)
        # one k at a time, small k first; once CFTP is censored on a problem, larger integer k are not run for it
        # (recorded as censored at the cap: their mean is only a lower bound)
        censored = {(r["tag"], r["pid"]) for r in store.done.values()
                    if r.get("kind") == "cost" and r["method"] == "cftp" and r["censored"]}
        for k in sorted({int(split_alpha(j[2])[1]) for j in jobs}):
            batch = []
            for j in (j for j in jobs if int(split_alpha(j[2])[1]) == k):
                tag, pid, a, meth = j[0].split("|")
                if not args.table3_only and meth == "cftp" and (tag, pid) in censored:
                    store.put(j[0], {"kind": "cost", "tag": tag, "pid": pid, "alpha": a, "method": meth, "n": 0,
                                     "mean": float(j[7]), "se": None, "censored": 1, "cap": j[7],
                                     "skipped": "cftp censored at a smaller k", "git": git_rev()})
                else:
                    batch.append(j)
            for key, res in pool.imap_unordered(one_cell, batch, chunksize=2):
                tag, pid, a, meth = key.split("|")
                store.put(key, {"kind": "cost", "tag": tag, "pid": pid, "alpha": a, "method": meth, **res,
                                "git": git_rev()})
                if meth == "cftp" and res["censored"] and "/" not in a:
                    censored.add((tag, pid))
                if clock.over():
                    print("time limit reached; rerun to resume")
                    pool.terminate()
                    return
            print(f"k={k} done", flush=True)


def all_records(args):
    root = Path(args.out) / exp_dir(args)
    recs = {}
    for f in sorted(root.rglob("cells.jsonl")):
        for line in open(f):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            recs[r["key"]] = r
    return list(recs.values())


def q(xs, p):
    return float(np.quantile(xs, p)) if xs else None


def summarize(args):
    recs = all_records(args)
    laws = {(r["tag"], r["pid"]): r for r in recs if r.get("kind") == "law"}
    cost = defaultdict(dict)
    for r in recs:
        if r.get("kind") == "cost":
            cost[(r["tag"], r["pid"], r["alpha"])][r["method"]] = r
    ints, fracs = selected_grid(args)
    tags = sorted({t for t, _ in laws})
    rep, ext, poe = [], [], []
    mean_str = lambda rs: (">=" if any(r["censored"] for r in rs) else "") + f"{np.mean([r['mean'] for r in rs]):.4g}"
    for tag in tags:
        pids = [pid for t, pid in laws if t == tag]
        groups = {"all": pids, "diffuse": [p for p in pids if laws[(tag, p)]["pmax"] < 0.3],
                  "concentrated": [p for p in pids if laws[(tag, p)]["pmax"] > 0.7]}
        for k in range(2, 6):
            a = str(k)
            cr = [cost[(tag, p, a)]["cftp"] for p in pids if "cftp" in cost.get((tag, p, a), {})]
            paper = PAPER_TABLE3.get(tag, {}).get(k, (None, None))
            rep.append({"pools": tag, "k": k, "problems": len(cr), "CFTP mean": mean_str(cr) if cr else None,
                        "paper CFTP": paper[0],
                        "rejection mean": float(np.mean([laws[(tag, p)][f"rejection|{a}"] for p in pids])),
                        "paper rejection": paper[1]})
        for gname, gp in groups.items():
            for a in fracs + ints:
                rows = [(p, cost.get((tag, p, a), {})) for p in gp]
                rows = [(p, r) for p, r in rows if r]
                if not rows:
                    continue
                L = lambda p, f: laws[(tag, p)][f"{f}|{a}"]
                if "/" in a:
                    rat = [r["wald"]["mean"] / r["two_stage"]["mean"] for p, r in rows if "wald" in r and "two_stage" in r]
                    ext.append({"pools": tag, "group": gname, "alpha": a, "problems": len(rows),
                                "wald mean": mean_str([r["wald"] for p, r in rows if "wald" in r]),
                                "two_stage mean": mean_str([r["two_stage"] for p, r in rows if "two_stage" in r]),
                                "calibrated mean": mean_str([r["calibrated"] for p, r in rows if "calibrated" in r]),
                                "median wald/two_stage": q(rat, 0.5), "wald wins": f"{sum(x < 1 for x in rat)}/{len(rat)}"})
                    wl = [r["wald"]["mean"] / L(p, "lower") for p, r in rows if "wald" in r]
                    tl = [r["two_stage"]["mean"] / L(p, "lower") for p, r in rows if "two_stage" in r]
                    poe.append({"pools": tag, "group": gname, "alpha": a, "problems": len(rows),
                                "wald/lower med": q(wl, .5), "wald/lower p90": q(wl, .9), "wald/lower max": q(wl, 1),
                                "two_stage/lower med": q(tl, .5), "two_stage/lower p90": q(tl, .9),
                                "wald/R med": q([r["wald"]["mean"] / L(p, "R") for p, r in rows if "wald" in r], .5)})
                else:
                    rat = [r["batch"]["mean"] / r["cftp"]["mean"] for p, r in rows if "batch" in r and "cftp" in r]
                    ext.append({"pools": tag, "group": gname, "alpha": a, "problems": len(rows),
                                "batch mean": mean_str([r["batch"] for p, r in rows if "batch" in r]),
                                "cftp mean": mean_str([r["cftp"] for p, r in rows if "cftp" in r]),
                                "median batch/cftp": q(rat, 0.5), "batch wins": f"{sum(x < 1 for x in rat)}/{len(rat)}",
                                "cftp censored": sum(1 for p, r in rows if r.get("cftp", {}).get("censored"))})
                    cm = [r["cftp"]["mean"] / L(p, "mu_k") for p, r in rows if "cftp" in r]
                    bm = [r["batch"]["mean"] / L(p, "mu_k") for p, r in rows if "batch" in r]
                    bf = [r["batch"]["mean"] / L(p, "F_k") for p, r in rows if "batch" in r]
                    poe.append({"pools": tag, "group": gname, "alpha": a, "problems": len(rows),
                                "cftp/mu_k med": q(cm, .5), "cftp/mu_k p90": q(cm, .9), "cftp/mu_k max": q(cm, 1),
                                "batch/mu_k med": q(bm, .5), "batch/mu_k p90": q(bm, .9),
                                "batch/F_k min": q(bf, 0), "batch/F_k max": q(bf, 1),
                                "rejection/mu_k med": q([L(p, "rejection") / L(p, "mu_k") for p, r in rows], .5)})
    text = ["# Exp 5b: replay on LLM answer pools", "",
            f"grid {args.grid}, subsample {args.subsample or 'none'}; '>=' marks means that include censored outputs.",
            "", "## A. Reproduction of ICLR'27 Table 3 (generations per exact output, mean over problems)", "",
            md_table(rep, ["pools", "k", "problems", "CFTP mean", "paper CFTP", "rejection mean", "paper rejection"]),
            "", "## B. Fractional alpha (wald vs their rebuttal's two-stage) and integer k (batch vs CFTP)", "",
            md_table([r for r in ext if "/" in r["alpha"]],
                     ["pools", "group", "alpha", "problems", "wald mean", "two_stage mean", "calibrated mean",
                      "median wald/two_stage", "wald wins"]), "",
            md_table([r for r in ext if "/" not in r["alpha"]],
                     ["pools", "group", "alpha", "problems", "batch mean", "cftp mean", "median batch/cftp",
                      "batch wins", "cftp censored"]), "",
            "## C. Price of exactness against the lower bounds", "",
            "Integer: mu_k is ICLR'27 Thm 2's lower bound for every universal exact sampler (they report the median "
            "of cftp/mu_k as 1.1-1.3 on 7B MATH500, k = 2..5). Our Thm 1 says OPT_k lies in [log2/12, 720] F_k. "
            "Fractional: (1-beta) R is our lower bound for every exact sampler.", "",
            md_table([r for r in poe if "/" not in r["alpha"]],
                     ["pools", "group", "alpha", "problems", "cftp/mu_k med", "cftp/mu_k p90", "cftp/mu_k max",
                      "batch/mu_k med", "batch/mu_k p90", "batch/F_k min", "batch/F_k max", "rejection/mu_k med"]), "",
            md_table([r for r in poe if "/" in r["alpha"]],
                     ["pools", "group", "alpha", "problems", "wald/lower med", "wald/lower p90", "wald/lower max",
                      "two_stage/lower med", "two_stage/lower p90", "wald/R med"])]
    out = Path(args.out) / exp_dir(args)
    out.mkdir(parents=True, exist_ok=True)
    write_text(out / "SUMMARY.md", "\n".join(text) + "\n")
    if args.export_laws:  # the 20 most diffuse laws, for exp3 --pools
        rows = sorted(laws.items(), key=lambda kv: kv[1]["pmax"])[:20]
        with open(args.export_laws, "w") as f:
            for (tag, pid), r in rows:
                f.write(json.dumps({"name": f"{tag}:{pid}", "probs": r["probs"]}) + "\n")
    print("\n".join(text[:9]))


if __name__ == "__main__":
    ap = base_args(__doc__)
    ap.add_argument("--table3-only", action="store_true", help="only comparable k=2..5, strict complete paper pools")
    ap.add_argument("--validate-pools-only", action="store_true", help="validate pool coverage without simulation")
    ap.add_argument("--pools", nargs="*", help="OUT/pools written by exp5_llm_generate.py")
    ap.add_argument("--pool_jsonl", nargs="*", help="JSONL(.gz) with fields pid and label (or answer)")
    ap.add_argument("--grid", choices=["paper", "extreme"], default="paper")
    ap.add_argument("--subsample", default=None, help="'paper' (their pool sizes) or an int: keep idx < N")
    ap.add_argument("--min_gens", type=int, default=2, help="skip problems with fewer generations (incomplete)")
    ap.add_argument("--limit", type=int, default=None, help="first N problems per pool")
    ap.add_argument("--hard_cap", type=float, default=2e7, help="oracle draws per output before censoring")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--export_laws", default=None, help="write the 20 most diffuse p-hat laws here for exp3 --pools")
    a = ap.parse_args()
    if a.table3_only and (a.subsample != "paper" or a.limit is not None):
        ap.error("--table3-only requires --subsample paper and no --limit")
    if a.validate_pools_only and a.summarize_only:
        ap.error("cannot combine --validate-pools-only with --summarize_only")
    if not a.summarize_only:
        run(a)
    if not a.validate_pools_only:
        summarize(a)
