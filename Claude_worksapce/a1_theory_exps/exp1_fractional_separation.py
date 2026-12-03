"""Exp 1 - fractional separation: Wald gate (r = floor(alpha)) vs the ICLR'27 two-stage scheme.

Theory under test (WALD_STOPPED.md, a1_fractional/THEOREM.md, polish plan section 3):
  * Wald gate: E[T] = Theta(R) on every input, R = Z_{alpha-1}/Z_alpha; lower bound (1-beta) R for any exact sampler.
  * ICLR'27 two-stage (CFTP for p^k, then Mendo p^beta via a match coin) = the match-only class:
      E[T] = R + (Z_k/Z_alpha) E[T_k]
    -> Theta(m^{1+beta}) on the two-heads + long-tail family (R ~ m), superlinear N^{1+beta-1/k} on uniform N
       when beta > 1/k.
Kill: on two_heads_tail the two-stage slope is not above the Wald slope by >= beta/2, or Wald's cost/R grows
(slope in m clearly > 1), or a Rao-Blackwell identity disagrees with direct Monte Carlo.

Every cell records direct Monte Carlo costs (with a per-output cap; censored outputs counted at the cap, so the
mean is then a lower bound) and the exact identities evaluated with a Monte Carlo E[T_k] of the CFTP stage.
"""
import math

import numpy as np

from common import (Clock, Store, base_args, cell_seed, family, fit_slope, functionals, md_table, measure,
                    summarize_costs, tiers_of, try_plt, wald_identity, write_text, git_rev, cftp_cost_mc)

EXP = "exp1_fractional_separation"
METHODS = ["wald", "two_stage", "calibrated", "rejection"]


def grid(quick, extreme=False):
    if extreme:  # beyond their App E (uniform up to 2^20); m up to 2^14 on the separating family
        alphas = ["17/8", "9/4", "5/2", "11/4", "7/2", "15/4", "9/2"]
        return alphas, {"two_heads_tail": [2 ** j for j in range(3, 15)],
                        "uniform": [2 ** j for j in range(4, 21)],
                        "zipf": [2 ** j for j in range(4, 21)]}
    alphas = ["9/4", "5/2", "11/4", "7/2"]
    fams = {
        "two_heads_tail": [2 ** j for j in range(3, 7 if quick else 11)],
        "uniform": [2 ** j for j in range(4, 9 if quick else 15)],
        "zipf": [2 ** j for j in range(4, 9 if quick else 15)],
    }
    return alphas, fams


def fam_kw(fam, alpha):
    if fam == "two_heads_tail":
        a = float(eval(alpha))
        return {"d": (a - 1) / (a - 2) + 1.0}  # THEOREM.md needs d > (alpha-1)/(alpha-2)
    if fam == "zipf":
        return {"s": 1.0}
    return {}


def predicted_slope(fam, alpha, method):
    a = float(eval(alpha))
    k = math.floor(a)
    b = a - k
    if fam == "two_heads_tail":
        return {"wald": 1.0, "two_stage": 1 + b, "calibrated": 1.0, "rejection": a}[method]
    if fam == "uniform":
        return {"wald": 1.0, "two_stage": max(1.0, 1 + b - 1.0 / k), "calibrated": 1.0,
                "rejection": max(1.0, a - 1)}[method]
    return None  # zipf: exploratory, no pre-registered slope


def run(args):
    reps = args.reps or (60 if args.quick else 1000 if args.extreme else 400)
    store = Store(args.out, EXP)
    clock = Clock(args.max_hours)
    alphas, fams = grid(args.quick, args.extreme)
    for fam, sizes in fams.items():
        for alpha in alphas:
            kw = fam_kw(fam, alpha)
            for size in sizes:
                if fam == "two_heads_tail" and math.ceil(size ** kw["d"]) > 2 ** 60:
                    continue
                o = family(fam, size, 0, **kw)
                fx = functionals(alpha, *tiers_of(o))
                # shared CFTP-stage cost for the identities
                kkey = f"{fam}|{alpha}|{size}|ETk"
                if not store.has(kkey):
                    cap_k = int(max(1e4, 200 * fx["mu_k"] / max(fx["Z_k"] / fx["lam"] ** fx["k"], 1e-300)))
                    et = cftp_cost_mc(fam, size, str(fx["k"]), reps, cell_seed(kkey), cap=min(cap_k, 10 ** 9), **kw)
                    store.put(kkey, {"fam": fam, "alpha": alpha, "size": size, "kind": "ETk", **et})
                ETk = store.done[kkey]["mean"]
                ids = {"wald": wald_identity(alpha, fx["k"], *tiers_of(o), ETk),
                       "two_stage": wald_identity(alpha, 1, *tiers_of(o), ETk),
                       "rejection": fx["rejection_exact"], "calibrated": None}
                for meth in METHODS:
                    key = f"{fam}|{alpha}|{size}|{meth}"
                    if store.has(key):
                        continue
                    if clock.over():
                        print("time limit reached; rerun the same command to resume")
                        return
                    guess = ids[meth] if ids[meth] is not None else ids["two_stage"]
                    rec = {"fam": fam, "alpha": alpha, "size": size, "method": meth, "kind": "cost",
                           "R": fx["R"], "lower_bound": fx["lower_bound"], "identity": ids[meth], "ETk": ETk,
                           "pmax": fx["pmax"], "git": git_rev()}
                    if guess * reps > args.budget:
                        rec.update({"n": 0, "mean": None, "skipped": "predicted cost above --budget"})
                    else:
                        cap = int(max(1e4, 50 * guess))
                        r = measure(meth, lambda s, f=fam, z=size: family(f, z, s, **kw), alpha, reps,
                                    cell_seed(key), cap=cap)
                        rec.update(summarize_costs(r["costs"], r["censored"]), cap=cap, sec=r["sec"])
                    store.put(key, rec)
                    print(key, rec.get("mean"), rec.get("identity"), flush=True)


def summarize(args):
    store = Store(args.out, EXP)
    recs = [r for r in store.records() if r.get("kind") == "cost"]
    rows, verdict = [], {}
    plt = try_plt()
    alphas, fams = grid(False)
    for fam in fams:
        for alpha in alphas:
            sub = [r for r in recs if r["fam"] == fam and r["alpha"] == alpha]
            if not sub:
                continue
            slopes = {}
            for meth in METHODS:
                pts = sorted((r["size"], r["mean"] if r["mean"] is not None else r["identity"],
                              r.get("censored", 0)) for r in sub if r["method"] == meth
                             and (r["mean"] is not None or r["identity"] is not None))
                if len(pts) < 3:
                    continue
                tail = pts[len(pts) // 2:] if len(pts) >= 6 else pts
                s, se = fit_slope([p[0] for p in tail], [p[1] for p in tail])
                slopes[meth] = s
                rows.append({"family": fam, "alpha": alpha, "method": meth, "fitted_slope": s, "se": se,
                             "predicted": predicted_slope(fam, alpha, meth),
                             "largest_size": pts[-1][0], "cost@largest": pts[-1][1],
                             "censored@largest": pts[-1][2]})
            # ICLR'27 rebuttal's hybrid picks the cheaper of their sampler and rejection per output (r.98-103);
            # it can never beat min(two_stage, rejection), so we fit that lower envelope too.
            env = {}
            for r in sub:
                if r["method"] in ("two_stage", "rejection"):
                    v = r["mean"] if r["mean"] is not None else r["identity"]
                    if v is not None:
                        env[r["size"]] = min(env.get(r["size"], float("inf")), v)
            pts = sorted(env.items())
            if len(pts) >= 3:
                tail = pts[len(pts) // 2:] if len(pts) >= 6 else pts
                s, se = fit_slope([p[0] for p in tail], [p[1] for p in tail])
                rows.append({"family": fam, "alpha": alpha, "method": "min(two_stage,rejection)", "fitted_slope": s,
                             "se": se, "predicted": predicted_slope(fam, alpha, "two_stage"),
                             "largest_size": pts[-1][0], "cost@largest": pts[-1][1], "censored@largest": None})
            if fam == "two_heads_tail" and "wald" in slopes and "two_stage" in slopes:
                b = float(eval(alpha)) - math.floor(float(eval(alpha)))
                gap = slopes["two_stage"] - slopes["wald"]
                verdict[f"{fam} alpha={alpha}"] = {
                    "slope_gap": gap, "needed": b / 2,
                    "separation": "CONFIRMED" if gap >= b / 2 else "NOT SHOWN at these sizes",
                    "wald_linear": "OK" if slopes["wald"] <= 1.15 else "WALD COST/R GROWS: check"}
            if plt:
                fig, ax = plt.subplots(figsize=(5, 3.6))
                for meth in METHODS:
                    pts = sorted((r["size"], r["mean"] / r["R"]) for r in sub
                                 if r["method"] == meth and r["mean"])
                    if pts:
                        ax.loglog(*zip(*pts), marker="o", label=meth)
                lb = sorted((r["size"], (r["lower_bound"] or 0) / r["R"]) for r in sub if r["method"] == "wald")
                if lb:
                    ax.loglog(*zip(*lb), "k--", lw=1, label="(1-beta) lower bound")
                ax.set_xlabel("m (two_heads_tail) or N" if fam != "two_heads_tail" else "m")
                ax.set_ylabel("draws per output / R")
                ax.set_title(f"{fam}, alpha={alpha}")
                ax.legend(fontsize=7)
                fig.tight_layout()
                fig.savefig(store.dir / f"cost_over_R_{fam}_{alpha.replace('/', '-')}.png", dpi=130)
                plt.close(fig)
    # identity check: direct MC vs identity (wald, two_stage)
    idrows = []
    for r in recs:
        if r["method"] in ("wald", "two_stage") and r.get("mean") and r.get("identity") and not r.get("censored"):
            z = (r["mean"] - r["identity"]) / max(r["se"], 1e-9)
            idrows.append(abs(z))
    text = ["# Exp 1: fractional separation", "",
            f"cells: {len(recs)}; identity |z| (direct MC vs closed form, uncensored): "
            f"median {np.median(idrows) if idrows else float('nan'):.2f}, max {max(idrows) if idrows else float('nan'):.2f}"
            " (|z| > 4 in many cells would mean the identity or the code is wrong)", "",
            "## Verdict (pre-registered: slope gap >= beta/2 on two_heads_tail)", "",
            md_table([dict(case=k, **v) for k, v in verdict.items()],
                     ["case", "slope_gap", "needed", "separation", "wald_linear"]), "",
            "## Fitted slopes of cost vs size (upper half of the size grid)", "",
            md_table(rows, ["family", "alpha", "method", "fitted_slope", "se", "predicted", "largest_size",
                            "cost@largest", "censored@largest"])]
    write_text(store.dir / "SUMMARY.md", "\n".join(text) + "\n")
    print("\n".join(text))


if __name__ == "__main__":
    a = base_args(__doc__).parse_args()
    if not a.summarize_only:
        run(a)
    summarize(a)
