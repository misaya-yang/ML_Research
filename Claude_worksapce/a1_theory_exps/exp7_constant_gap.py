"""Exp 7 - worst-case search for the constant gap of the Wald gate (polish plan P1.2).

Question: over all distributions, how large can  E[T_wald] / ((1-beta) R)  get, for fixed alpha = k + beta?
(upper bound / our lower bound; the theorem only says O_alpha(1); the plan's target is to report the number.)

Cost of the canonical gate (order r = k, inner integer stage = CFTP), WALD_STOPPED.md Thm 1:
    E[T_wald] = k R + (k / mu_k)^beta (Z_k / Z_alpha) E[T_k].
Two ratios are reported for every candidate p:
  gate_ratio  = the same expression with E[T_k] replaced by mu_k (ICLR'27 Thm 2: no exact integer sampler can
                do better), divided by (1-beta) R.  Closed form; this is the part of the gap that belongs to the
                gate itself and would survive an optimal inner sampler.
  total_ratio = with a Monte Carlo E[T_k] of the CFTP stage actually used (phase 2 only).
Search (phase 1, closed form): coins (p, 1-p); one head + N uniform tail; two heads + tail (the separating
family's shape); random Dirichlet laws on 3..12 labels; then coordinate-wise refinement around the best.
Phase 2: Monte Carlo E[T_k] on the top candidates of each alpha (diverse shapes), with a CI.
Kill (of the plan's "explicit constant <= 10x" hope, not of a theorem): total_ratio > 10 on some p at a
beta that is not near 0 or 1; report it as is.
"""
import math
import random

import numpy as np

from common import (Clock, Store, Tiered, base_args, cell_seed, functionals, md_table, measure, summarize_costs,
                    write_text, git_rev)

EXP = "exp7_constant_gap"
R_BINS = [1, 10, 100, 1e3, 1e4, 1e5, 1e6, 1e7, float("inf")]  # near-point-masses (R ~ 1) give a trivial 2k/(1-beta)


def rbin(R):
    return next(i for i in range(len(R_BINS) - 1) if R < R_BINS[i + 1])


def alpha_grid(quick, extreme):
    if quick:
        return ["9/4", "5/2", "11/4"]
    ks = range(2, 6) if extreme else range(2, 4)
    den = 8 if extreme else 4
    from fractions import Fraction
    return [str(Fraction(k * den + j, den)) for k in ks for j in range(1, den)]


def gate_ratio(alpha, masses, counts):
    fx = functionals(alpha, masses, counts)
    k, b = fx["k"], fx["beta"]
    gate = k * fx["R"] + (k / fx["mu_k"]) ** b * fx["Z_k"] / fx["Z_a"] * fx["mu_k"]
    return gate / ((1 - b) * fx["R"]), fx


def candidates(n_random, seed):
    rng = np.random.default_rng(seed)
    out = []
    for p in np.concatenate([np.linspace(0.5, 0.995, 60), 1 - np.logspace(-4, -2.5, 10)]):
        out.append(("coin", [p, 1 - p], [1, 1]) if p != 0.5 else ("coin", [0.5], [2]))
    for a in np.linspace(0.02, 0.98, 25):
        for N in np.unique(np.logspace(0, 9, 37).astype(int)):
            out.append(("head_tail", [a, (1 - a) / N], [1, int(N)]))
    for m in np.logspace(0.7, 6, 30):
        for t in (10, 100, 10 ** 4, 10 ** 6, 10 ** 9):
            rest = 1 - 3.0 / m
            if rest > 0:
                out.append(("two_heads_tail", [2.0 / m, 1.0 / m, rest / t], [1, 1, t]))
    for _ in range(n_random):
        n = int(rng.integers(3, 13))
        w = rng.dirichlet(np.full(n, float(rng.choice([0.1, 0.3, 1.0, 3.0]))))
        w = np.clip(w, 1e-9, None)
        w = w / w.sum()
        out.append(("dirichlet", w.tolist(), [1] * n))
    return out


def refine(alpha, shape, masses, counts, rounds=40, seed=0):
    """Multiplicative coordinate search on the label masses (counts fixed), renormalising, within one R bin."""
    rng = random.Random(seed)
    g0, fx0 = gate_ratio(alpha, masses, counts)
    b0 = rbin(fx0["R"])
    best = (g0, list(masses))
    for _ in range(rounds):
        m = list(best[1])
        j = rng.randrange(len(m))
        m[j] *= math.exp(rng.gauss(0, 0.5))
        tot = sum(x * c for x, c in zip(m, counts))
        m = [x / tot for x in m]
        try:
            g, fx = gate_ratio(alpha, m, counts)
        except Exception:
            continue
        if g > best[0] and rbin(fx["R"]) == b0:
            best = (g, m)
    return best


def _phase1(job):
    alpha, cands, seed = job
    rows = []
    for shape, M, C in cands:
        try:
            g, fx = gate_ratio(alpha, M, C)
        except Exception:
            continue
        rows.append((g, shape, M, C, fx["R"]))
    rows.sort(key=lambda r: -r[0])
    refined = []
    for j in range(len(R_BINS) - 1):
        for g, shape, M, C, R in [r for r in rows if rbin(r[4]) == j][:5]:
            g2, M2 = refine(alpha, shape, M, C, seed=seed)
            refined.append((g2, shape + "+refined", M2, C, gate_ratio(alpha, M2, C)[1]["R"]))
    rows = sorted(rows + refined, key=lambda r: -r[0])
    return alpha, rows


def _phase2(job):
    key, alpha, M, C, reps, cap = job
    k = int(eval(alpha))
    r = measure("cftp", lambda s: Tiered(M, C, s), str(k), reps, cell_seed(key), cap=cap)
    return key, summarize_costs(r["costs"], r["censored"])


def run(args):
    from multiprocessing import Pool
    store = Store(args.out, EXP)
    clock = Clock(args.max_hours)
    alphas = alpha_grid(args.quick, args.extreme)
    n_random = 300 if args.quick else 20000 if args.extreme else 3000
    cands = candidates(n_random, args.seed)
    todo = [(a, cands, cell_seed(a, args.seed)) for a in alphas if not store.has(f"phase1|{a}")]
    print(f"phase 1: {len(cands)} candidates x {len(todo)} alphas on {args.workers} workers", flush=True)
    with Pool(args.workers) as pool:
        for alpha, rows in pool.imap_unordered(_phase1, todo):
            top = []
            for j in range(len(R_BINS) - 1):  # best two per R bin (distinct shapes when possible)
                inbin = [r for r in rows if rbin(r[4]) == j]
                pick = inbin[:1] + [r for r in inbin[1:] if r[1].split("+")[0] != inbin[0][1].split("+")[0]][:1]
                for g, shape, M, C, R in pick:
                    top.append({"gate_ratio": g, "shape": shape, "masses": M, "counts": C, "R": R, "rbin": j})
            store.put(f"phase1|{alpha}", {"kind": "phase1", "alpha": alpha, "n_candidates": len(rows), "top": top,
                                          "git": git_rev()})
            print(alpha, f"max gate_ratio {rows[0][0]:.3f} ({rows[0][1]})", flush=True)
    reps = args.reps or (200 if args.quick else 2000)
    jobs = []
    for a in alphas:
        for i, t in enumerate(store.done[f"phase1|{a}"]["top"]):
            key = f"phase2|{a}|{i}"
            if store.has(key):
                continue
            fx = functionals(a, t["masses"], t["counts"])
            guess = 2 ** fx["k"] * fx["mu_k"]
            n = int(max(50, min(reps, args.budget / guess)))
            jobs.append((key, a, t["masses"], t["counts"], n, int(max(1e5, 1000 * guess))))
    print(f"phase 2: {len(jobs)} Monte Carlo cells", flush=True)
    with Pool(args.workers) as pool:
        for key, et in pool.imap_unordered(_phase2, jobs):
            _, a, i = key.split("|")
            t = store.done[f"phase1|{a}"]["top"][int(i)]
            fx = functionals(a, t["masses"], t["counts"])
            k, b = fx["k"], fx["beta"]
            coef = (k / fx["mu_k"]) ** b * fx["Z_k"] / fx["Z_a"]
            tot = k * fx["R"] + coef * et["mean"]
            se = coef * et["se"] if et["se"] == et["se"] else None
            store.put(key, {"kind": "phase2", "alpha": a, "rank": int(i), "shape": t["shape"], "rbin": t["rbin"], "ETk": et,
                            "ETk_over_mu_k": et["mean"] / fx["mu_k"], "gate_ratio": t["gate_ratio"],
                            "total_ratio": tot / ((1 - b) * fx["R"]), "total_ratio_se":
                                se / ((1 - b) * fx["R"]) if se else None, "wald_over_R": tot / fx["R"],
                            "R": fx["R"], "git": git_rev()})
            print(key, f"total_ratio {tot / ((1 - b) * fx['R']):.3f}", flush=True)
            if clock.over():
                print("time limit reached; rerun to resume")
                pool.terminate()
                return


def summarize(args):
    store = Store(args.out, EXP)
    rows = []
    for a in alpha_grid(args.quick, args.extreme):
        p1 = store.done.get(f"phase1|{a}")
        if not p1:
            continue
        p2 = [r for r in store.records() if r.get("kind") == "phase2" and r["alpha"] == a]
        for j in range(len(R_BINS) - 1):
            tops = [t for t in p1["top"] if t["rbin"] == j]
            if not tops:
                continue
            t = tops[0]
            mc = [r for r in p2 if r["rbin"] == j]
            w = max(mc, key=lambda r: r["total_ratio"]) if mc else None
            def describe(v):
                return (f"{v['shape']}: masses[:3]={[float(f'{x:.3g}') for x in v['masses'][:3]]} "
                        f"counts[:3]={v['counts'][:3]}")
            desc = describe(t)
            total_desc = describe(p1["top"][w["rank"]]) if w else None
            rows.append({"alpha": a, "beta": float(eval(a)) % 1, "R bin": f"[{R_BINS[j]:g}, {R_BINS[j + 1]:g})",
                         "max gate_ratio": t["gate_ratio"],
                         "max total_ratio (MC)": w["total_ratio"] if w else None,
                         "its se": w["total_ratio_se"] if w else None,
                         "its E[T_k]/mu_k": w["ETk_over_mu_k"] if w else None,
                         "max wald/R (MC)": max((r["wald_over_R"] for r in mc), default=None),
                         "total winner censored": w["ETk"].get("censored") if w else None,
                         "gate argmax": desc, "total argmax": total_desc})
    text = ["# Exp 7: worst-case constant gap of the Wald gate, by R bin", "",
            "gate_ratio = (kR + (k/mu_k)^beta (Z_k/Z_alpha) mu_k) / ((1-beta)R): closed form, the gap that remains "
            "with the collision lower bound substituted for the actual integer sampler cost (ICLR'27 Thm 2). total_ratio uses the Monte Carlo inner cost "
            "of the CFTP stage actually used; if censored, it estimates restricted cost, not uncapped cost. The searched maxima do not bound "
            "the true worst case. The R < 10 bin is dominated by near-point masses, where (1-beta)R ~ 1 is a weak "
            "lower bound; the constant that matters asymptotically is the one in the large-R bins.", "",
            md_table(rows, ["alpha", "beta", "R bin", "max gate_ratio", "max total_ratio (MC)", "its se",
                            "its E[T_k]/mu_k", "max wald/R (MC)", "total winner censored", "gate argmax", "total argmax"])]
    write_text(store.dir / "SUMMARY.md", "\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    a = base_args(__doc__).parse_args()
    if not a.summarize_only:
        run(a)
    summarize(a)
