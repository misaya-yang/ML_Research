"""Exp 6 - the integrality phase diagram on uniform N (polish plan section 3, item 2; P1.1/P2.5).

Prediction: on uniform N, integer alpha = k costs Theta(k N^{1-1/k}) (sublinear, collision scale), while every
non-integer alpha = k + beta costs >= (1-beta) N (linear: no collision scale); Wald attains Theta(N).
The ICLR'27 rebuttal's two-stage scheme costs max(N^{1+beta-1/k}, N) (their own formula, r.624-627).
Plot: fitted exponent d log E[T] / d log N against alpha in [1.25, 5] for Wald, two-stage, and the lower bound.
Open (not predicted): what happens as beta -> 1 (lower bound ~ N^{1-1/(k+1)} vs Wald ~ k N). This plot shows
only upper bounds there; it cannot settle the open side.
Costs use the exact identities (WALD_STOPPED.md Thm 1) with a Monte Carlo E[T_k] of the CFTP stage, which is
validated against direct Monte Carlo in exp1.
"""
import math
from fractions import Fraction

import numpy as np

from common import (Clock, Store, base_args, cell_seed, cftp_cost_mc, family, fit_slope, md_table, mu, tiers_of,
                    try_plt, wald_identity, write_text, git_rev)

EXP = "exp6_phase_diagram"


def alphas(quick, extreme=False):
    step = Fraction(1, 4) if quick else Fraction(1, 40) if extreme else Fraction(1, 20)
    a, out = Fraction(5, 4), []
    while a <= 5:
        out.append(a)
        a += step
    return out


def _etk(job):
    key, N, k, reps = job
    return key, cftp_cost_mc("uniform", N, str(k), reps, cell_seed(key))


def Ns_for(args):
    if args.quick:
        return [2 ** j for j in range(6, 11)]
    if args.extreme:  # up to N = 10^7 (their App E stops at 2^20)
        return [2 ** j for j in range(8, 24)] + [10 ** 7]
    return [2 ** j for j in range(8, 17)]


def run(args):
    reps = args.reps or (100 if args.quick else 400)
    Ns = Ns_for(args)
    store = Store(args.out, EXP)
    clock = Clock(args.max_hours)
    # Monte Carlo E[T_k] of the CFTP stage, in parallel; reps shrink so a cell stays under --budget
    # (uniform: E[N]/mu_k tends to a value in [k, k+1] per ICLR'27 Sec 2, so guess (k+1) mu_k)
    jobs = []
    for N in Ns:
        M, C = tiers_of(family("uniform", N, 0))
        for k in range(2, 6):
            key = f"ETk|N={N}|k={k}"
            if not store.has(key):
                guess = (k + 1) * mu(k, M, C)
                jobs.append((key, N, k, int(max(30, min(reps, args.budget / guess)))))
    if jobs:
        from multiprocessing import Pool
        print(f"{len(jobs)} E[T_k] cells on {args.workers} workers", flush=True)
        with Pool(args.workers) as pool:
            for key, et in pool.imap_unordered(_etk, jobs):
                N, k = int(key.split("|")[1][2:]), int(key.split("=")[-1])
                store.put(key, {"kind": "ETk", "N": N, "k": k, **et})
                print(key, et.get("mean"), flush=True)
                if clock.over():
                    print("time limit reached; rerun to resume")
                    pool.terminate()
                    return
    for N in Ns:
        M, C = tiers_of(family("uniform", N, 0))
        if not store.has(f"ETk|N={N}|k=1"):
            store.put(f"ETk|N={N}|k=1", {"kind": "ETk", "N": N, "k": 1, "mean": 1.0})
        for a in alphas(args.quick, args.extreme):
            key = f"N={N}|alpha={a}"
            if store.has(key):
                continue
            if clock.over():
                print("time limit reached; rerun to resume")
                return
            k = a.numerator // a.denominator
            b = a - k
            ETk = store.done[f"ETk|N={N}|k={k}"]["mean"]
            rec = {"kind": "cell", "N": N, "alpha": str(a), "alpha_f": float(a), "k": k, "beta": float(b),
                   "git": git_rev()}
            if b:
                rec["wald"] = wald_identity(a, max(k, 1), M, C, ETk)
                rec["two_stage"] = wald_identity(a, 1, M, C, ETk)
                rec["lower"] = (1 - float(b)) * N
            else:
                rec["wald"] = rec["two_stage"] = ETk  # integer: CFTP
                rec["lower"] = None
            store.put(key, rec)


def summarize(args):
    store = Store(args.out, EXP)
    cells = [r for r in store.records() if r.get("kind") == "cell"]
    rows = []
    for a in sorted({r["alpha_f"] for r in cells}):
        sub = sorted((r for r in cells if r["alpha_f"] == a), key=lambda r: r["N"])
        if len(sub) < 3:
            continue
        tail = sub[len(sub) // 2:]
        N = [r["N"] for r in tail]
        row = {"alpha": sub[0]["alpha"], "alpha_f": a}
        for m in ("wald", "two_stage", "lower"):
            if tail[0].get(m):
                row[m] = fit_slope(N, [r[m] for r in tail])[0]
        k = int(math.floor(a))
        b = a - k
        row["pred_wald"] = 1 - 1 / k if not b else 1.0
        row["pred_two_stage"] = 1 - 1 / k if not b else max(1.0, 1 + b - 1 / k)
        rows.append(row)
    plt = try_plt()
    if plt and rows:
        fig, ax = plt.subplots(figsize=(6.5, 3.8))
        xs = [r["alpha_f"] for r in rows]
        for m, st in (("wald", "o-"), ("two_stage", "s--")):
            ax.plot(xs, [r.get(m, np.nan) for r in rows], st, ms=3, label=f"{m} (fitted)")
        ints = [r for r in rows if r["alpha_f"] == int(r["alpha_f"])]
        ax.plot([r["alpha_f"] for r in ints], [r["pred_wald"] for r in ints], "k*", ms=9, label="integer: 1-1/k")
        ax.set_xlabel("alpha")
        ax.set_ylabel("exponent of N in E[T] (uniform N)")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(store.dir / "phase_diagram.png", dpi=140)
    text = ["# Exp 6: integrality phase diagram (uniform N)", "",
            md_table(rows, ["alpha", "wald", "pred_wald", "two_stage", "pred_two_stage", "lower"])]
    write_text(store.dir / "SUMMARY.md", "\n".join(text) + "\n")
    print("\n".join(text[:4]) if len(rows) > 30 else "\n".join(text))


if __name__ == "__main__":
    a = base_args(__doc__).parse_args()
    if not a.summarize_only:
        run(a)
    summarize(a)
