"""Exp 2 - fixed-order exponent eta (M4 claim, unproved here).

Claim under test: a Wald gate of fixed order r < k = floor(alpha) has worst-case cost Theta(R^{1+eta}),
  eta = beta (alpha - 1 - r) / [ r (alpha - 2) ],
while every r >= k stays Theta(R). So r = floor(alpha) is the smallest order that is optimal on all inputs.

Method. Family: one head of mass a + N tail labels (the extremal family in the M4 note). For each R-bin we
pick the (a, N) maximising the predicted cost/R (closed form with E[T_k] ~ 1/lambda, as in
polish_order_check_20261203), then measure cost/R there by (i) the exact Wald identity with a Monte Carlo
E[T_k] of the CFTP stage and (ii) direct Monte Carlo when affordable. Fit log(cost/R) against log R.
Confirm: fitted eta within 0.05 of the formula for r < k at the largest R-bins, and |eta| < 0.05 for r >= k.
Kill: some r >= k shows eta clearly > 0, or r < k shows eta ~ 0 at large R.
Note from the closed-form check (polish plan section 2): convergence in R is slow; local slopes at R ~ 1e10
are closer to the formula than global fits over R <= 1e6. Read the local slope column.
"""
import math

import numpy as np
from common import mu as historical_grid_mu

from exp2_tier_event import sample_costs as event_sample_costs

from common import (Clock, Store, base_args, cell_seed, functionals, md_table, measure, log_cdf_lt, split_alpha,
                    summarize_costs, try_plt, write_text, Z, Tiered, git_rev, fit_slope)

EXP = "exp2_eta_exponent"


def eta_formula(alpha, r):
    a, k, b = split_alpha(alpha)
    a, b = float(a), float(b)
    return b * (a - 1 - r) / (r * (a - 2)) if r < k else 0.0


def mu(r, masses, counts, grid=8000):
    """Poissonised occupancy integral on the actual r-collision scale."""
    if r == 1:
        return 1.
    lam = Z(r,masses,counts)**(1/r)
    lo = 1.e-4 / lam
    u = np.linspace(math.log(lo),math.log(400*r/lam),grid)
    t = np.exp(u)
    lp = sum(c*log_cdf_lt(r,p*t) for p,c in zip(masses,counts))
    integrate = getattr(np,"trapezoid",getattr(np,"trapz",None))
    return lo + float(integrate(np.exp(lp+u),u))


def wald_identity(alpha, r, masses, counts, expected_integer):
    a,k,b=split_alpha(alpha)
    za=Z(float(a),masses,counts)
    R=Z(float(a-1),masses,counts)/za
    return r*R+(r/mu(r,masses,counts))**float(b)*Z(k,masses,counts)/za*expected_integer


def proxy_ratio(alpha, r, masses, counts, candidate_mu=historical_grid_mu):
    a, k, b = split_alpha(alpha)
    af, bf = float(a), float(b)
    R = Z(af - 1, masses, counts) / Z(af, masses, counts)
    lam = Z(k, masses, counts) ** (1.0 / k)
    sec = (r / candidate_mu(r, masses, counts, grid=3000)) ** bf * Z(k, masses, counts) / Z(af, masses, counts) / lam
    return R, (r * R + sec) / R


def worst_configs(alpha, r, Rmax, nbins, *, candidate_mu=historical_grid_mu):
    best = {}
    edges = np.logspace(1, math.log10(Rmax), nbins + 1)
    for a in np.logspace(-6, math.log10(0.9), 36):
        for logN in np.linspace(1, 14, 36):
            N = int(10 ** logN)
            masses, counts = [a, (1 - a) / N], [1, N]
            R, q = proxy_ratio(alpha, r, masses, counts, candidate_mu)
            j = np.searchsorted(edges, R) - 1
            if 0 <= j < nbins and (j not in best or q > best[j][0]):
                best[j] = (q, float(a), N, R)
    return [best[j] for j in sorted(best)]


def run(args):
    reps = args.reps or (60 if args.quick else 1000 if args.extreme else 300)
    Rmax = 1e3 if args.quick else 1e7 if args.extreme else 1e5
    nbins = 5 if args.quick else 16 if args.extreme else 10
    store = Store(args.out, EXP)
    clock = Clock(args.max_hours)
    alphas = (["11/4", "7/2"] if args.quick else
              ["9/4", "11/4", "7/2", "15/4", "17/4", "9/2", "11/2"] if args.extreme else ["11/4", "7/2", "15/4", "17/4"])
    for alpha in alphas:
        _, k, _ = split_alpha(alpha)
        for r in range(1, k + 2):
            for (q, a, N, R) in worst_configs(alpha, r, Rmax, nbins):
                key = f"{alpha}|r={r}|a={a:.4g}|N={N}"
                if store.has(key):
                    continue
                if clock.over():
                    print("time limit reached; rerun to resume")
                    return
                masses, counts = [a, (1 - a) / N], [1, N]
                fac = lambda s, a=a, N=N: Tiered([a, (1 - a) / N], [1, N], s)
                fx = functionals(alpha, masses, counts)
                # First-collision blocks admit an event-driven cost simulator on
                # this benchmark family, preserving the CFTP cost law.
                ek = event_sample_costs(a, N, k, reps, cell_seed(key, "ETk_events"))
                ETk = summarize_costs(ek["costs"], ek["censored"])
                ident = wald_identity(alpha, r, masses, counts, ETk["mean"])
                rec = {"alpha": alpha, "r": r, "a": a, "N": N, "R": fx["R"], "proxy_ratio": q,
                       "identity": ident, "identity_ratio": ident / fx["R"], "ETk": ETk, "ETk_backend": "two_tier_events_v2",
                       "eta_formula": eta_formula(alpha, r), "git": git_rev()}
                if ident * reps <= min(5e6, args.budget):
                    cap = int(max(1e4, 50 * ident))
                    m = measure(f"wald_r{r}", fac, alpha, reps, cell_seed(key), cap=cap)
                    rec["mc"] = summarize_costs(m["costs"], m["censored"])
                    rec["mc_ratio"] = rec["mc"]["mean"] / fx["R"]
                else:
                    rec["mc_skip"] = "direct_mc_resource_gate_5e6_predicted_draws"
                half = 1.96 * ETk["se"]
                rec["identity_ratio_mc_ci95"] = [
                    wald_identity(alpha, r, masses, counts, max(0., ETk["mean"]-half)) / fx["R"],
                    wald_identity(alpha, r, masses, counts, ETk["mean"]+half) / fx["R"]]
                store.put(key, rec)
                print(key, f"R={fx['R']:.3g} identity/R={rec['identity_ratio']:.3g} mc/R={rec.get('mc_ratio')}",
                      flush=True)


def summarize(args):
    store = Store(args.out, EXP)
    recs = store.records()
    rows = []
    plt = try_plt()
    fig = ax = None
    if plt:
        fig, ax = plt.subplots(figsize=(5.5, 4))
    for alpha in sorted({r["alpha"] for r in recs}):
        for rr in sorted({r["r"] for r in recs if r["alpha"] == alpha}):
            sub = sorted((x for x in recs if x["alpha"] == alpha and x["r"] == rr), key=lambda x: x["R"])
            if len(sub) < 3:
                continue
            R = [x["R"] for x in sub]
            y = [x["identity_ratio"] for x in sub]
            g, gse = fit_slope(R, y)
            loc, _ = fit_slope(R[-3:], y[-3:])
            mc = [(x["R"], x["mc_ratio"]) for x in sub if x.get("mc_ratio")]
            gm = fit_slope(*zip(*mc))[0] if len(mc) >= 3 else float("nan")
            rows.append({"alpha": alpha, "r": rr, "eta_formula": sub[0]["eta_formula"], "fit_all": g, "se": gse,
                         "fit_last3": loc, "fit_direct_mc": gm, "R_max": R[-1], "ratio@Rmax": y[-1]})
            if ax is not None:
                ax.loglog(R, y, marker="o", label=f"a={alpha}, r={rr}")
    text = ["# Exp 2: fixed-order exponent eta", "",
            "slope of log(cost/R) vs log R on the worst-case head+tail configs; identity = exact Wald identity "
            "with Monte Carlo E[T_k]", "",
            md_table(rows, ["alpha", "r", "eta_formula", "fit_all", "se", "fit_last3", "fit_direct_mc", "R_max",
                            "ratio@Rmax"])]
    write_text(store.dir / "SUMMARY.md", "\n".join(text) + "\n")
    if ax is not None:
        ax.set_xlabel("R")
        ax.set_ylabel("worst cost / R")
        ax.legend(fontsize=6, ncol=2)
        fig.tight_layout()
        fig.savefig(store.dir / "eta_worst_ratio.png", dpi=130)
    print("\n".join(text))


if __name__ == "__main__":
    a = base_args(__doc__).parse_args()
    if not a.summarize_only:
        run(a)
    summarize(a)
