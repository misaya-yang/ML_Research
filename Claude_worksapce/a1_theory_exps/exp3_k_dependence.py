"""Exp 3 - dependence on the integer power k: our explicit F_k(p) vs ICLR'27's CFTP (constant C_k).

Claims under test:
  * ours (exact_powering_complete_theorem.md, Thm 1): (log 2/12) F_k <= OPT_k <= 720 F_k for every p and every k,
    and the doubling leave-out batch sampler attains O(F_k). On the fair coin F_k ~ 2k/(2^{1/k}-1) ~ 2.9 k^2.
  * ICLR'27: CFTP costs <= C_k mu_k, with C_k >= 2^{k-1} on the fair coin; exact fair-coin CFTP cost
    5, 33/2, 93/2 for k = 2, 3, 4 (their App B.1); the general two-label exact CFTP cost is
    mu_k / (p^k + (1-p)^k)  (checked against those three values below).
Measured: cost/F_k for batch (should stay inside [log2/12, 720], and in practice O(1) and flat in k),
cost/F_k and cost/mu_k for CFTP (should blow up like 2^{k-1} on the fair coin), early-abort rejection
(exact formula l_k/S_k). Optional: --pools to add empirical LLM answer laws (see exp5_llm_replay.py).
Kill: batch cost/F_k grows with k (e.g. fitted log-slope in k > 0.3) on any family.
"""
import json
import math
from fractions import Fraction
from pathlib import Path

import numpy as np

from common import (Categorical, Clock, Store, base_args, cell_seed, family, functionals, F_k, md_table,
                    measure, mu, summarize_costs, tiers_of, try_plt, write_text, git_rev, fit_slope, Z)

EXP = "exp3_k_dependence"
METHODS = ["batch", "cftp"]


def two_label_cftp_exact(k, p):
    """mu_k / (p^k + (1-p)^k) on a two-label law; mu_k computed exactly by a small DP."""
    # exact E[first k-collision] for two labels: sum over n of P(no label reached k in n draws)
    tot = Fraction(0)
    P = Fraction(p).limit_denominator(10 ** 9)
    Q = 1 - P
    for n in range(0, 2 * k - 1):
        s = Fraction(0)
        for i in range(max(0, n - (k - 1)), min(n, k - 1) + 1):
            s += math.comb(n, i) * P ** i * Q ** (n - i)
        tot += s
    return float(tot / (P ** k + Q ** k)), float(tot)


def families(quick, pools, extreme=False):
    fams = [("fair_coin", 2, {}), ("uniform", 64, {}), ("uniform", 1024, {}), ("zipf", 1024, {"s": 1.1}),
            ("geometric", 0, {"q": 0.5})]
    if extreme:  # their App E families and sizes (uniform up to 2^20, Zipf s in {0.5,1,1.5,2} on 64 and 1e4)
        fams += [("uniform", n, {}) for n in (3, 5, 16, 256, 4096, 2 ** 16, 2 ** 20)]
        fams += [("zipf", n, {"s": s}) for n in (64, 10 ** 4) for s in (0.5, 1.0, 1.5, 2.0)]
        fams += [("geometric", 0, {"q": q}) for q in (0.2, 0.8)]
    if quick:
        fams = fams[:2] + [("zipf", 256, {"s": 1.1})]
    out = [(f"{n}_{s}" if n not in ("fair_coin", "geometric") else n,
            (lambda seed, n=n, s=s, kw=kw: family(n, s, seed, **kw))) for n, s, kw in fams]
    for path in pools or []:
        for line in open(path):
            rec = json.loads(line)
            p = np.array(rec["probs"], float)
            out.append((f"pool:{rec['name']}", (lambda seed, p=p: Categorical(p, seed))))
    return out


def run(args):
    reps = args.reps or (100 if args.quick else 1000)
    ks = (list(range(2, 9)) if args.quick else list(range(2, 33)) if args.extreme
          else [2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32])
    store = Store(args.out, EXP)
    clock = Clock(args.max_hours)
    for k in (2, 3, 4):
        key = f"check|two_label|{k}"
        if not store.has(key):
            store.put(key, {"kind": "check", "k": k, "formula": two_label_cftp_exact(k, 0.5)[0],
                            "paper": {2: 5.0, 3: 16.5, 4: 46.5}[k]})
    for name, fac in families(args.quick, args.pools, args.extreme):
        o = fac(0)
        M, C = tiers_of(o)
        for k in ks:
            Fk = F_k(k, M, C)
            fx = functionals(str(k), M, C)
            exact_cftp = two_label_cftp_exact(k, 0.5)[0] if name == "fair_coin" else None
            for meth in METHODS:
                key = f"{name}|k={k}|{meth}"
                if store.has(key):
                    continue
                if clock.over():
                    print("time limit reached; rerun to resume")
                    return
                guess = exact_cftp if exact_cftp else (40 * Fk if meth == "batch" else 2 ** min(k, 40) * fx["mu_k"])
                rec = {"kind": "cost", "family": name, "k": k, "method": meth, "F_k": Fk, "mu_k": fx["mu_k"],
                       "rejection_exact": fx["rejection_exact"], "cftp_exact_two_label": exact_cftp,
                       "git": git_rev()}
                if guess * reps > args.budget:
                    rec.update({"n": 0, "mean": None, "skipped": "predicted cost above --budget"})
                else:
                    cap = int(max(1e4, 100 * guess))
                    r = measure(meth, fac, str(k), reps, cell_seed(key), cap=cap)
                    rec.update(summarize_costs(r["costs"], r["censored"]), cap=cap, sec=r["sec"])
                store.put(key, rec)
                print(key, rec.get("mean"), f"F_k={Fk:.4g}", flush=True)


def summarize(args):
    store = Store(args.out, EXP)
    recs = store.records()
    checks = [r for r in recs if r.get("kind") == "check"]
    cost = [r for r in recs if r.get("kind") == "cost"]
    rows, kill = [], []
    plt = try_plt()
    names = sorted({r["family"] for r in cost})
    if plt and names:
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for name in names:
        sub = sorted((r for r in cost if r["family"] == name), key=lambda r: (r["k"], r["method"]))
        for r in sub:
            c = r["mean"] if r["mean"] is not None else r.get("cftp_exact_two_label")
            rows.append({"family": name, "k": r["k"], "method": r["method"], "cost": c,
                         "cost/F_k": c / r["F_k"] if c else None, "cost/mu_k": c / r["mu_k"] if c else None,
                         "rejection_exact/F_k": r["rejection_exact"] / r["F_k"], "censored": r.get("censored"),
                         "source": "MC" if r["mean"] is not None else ("exact two-label" if c else "skipped")})
        b = [(r["k"], r["mean"] / r["F_k"]) for r in sub if r["method"] == "batch" and r["mean"]]
        if len(b) >= 4:
            hb = b[len(b) // 2:]  # large-k half: the claim is about k -> infinity, small k is transitional
            s, _ = fit_slope([x[0] for x in hb], [x[1] for x in hb])
            lo, hi = min(x[1] for x in b), max(x[1] for x in b)
            kill.append({"family": name, "batch cost/F_k min": lo, "max": hi, "log-slope in k": s,
                         "verdict": "FLAT (uniform-in-k holds)" if s < 0.3 and lo >= math.log(2) / 12 and hi <= 720
                         else "CHECK: grows with k or leaves the proven band"})
        if plt and names:
            for ax, meth in zip(axes, METHODS):
                pts = [(x["k"], x["cost/F_k"]) for x in rows if x["family"] == name and x["method"] == meth
                       and x["cost/F_k"]]
                if pts:
                    ax.semilogy(*zip(*pts), marker="o", label=name)
                ax.set_title(f"{meth}: draws per output / F_k")
                ax.set_xlabel("k")
    if plt and names:
        axes[0].axhline(720, ls="--", c="k", lw=0.8)
        axes[0].axhline(math.log(2) / 12, ls="--", c="k", lw=0.8)
        axes[1].legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(store.dir / "cost_over_Fk.png", dpi=130)
    text = ["# Exp 3: k-dependence, F_k vs C_k", "",
            "Two-label CFTP formula vs ICLR'27 App B.1 exact fair-coin costs:", "",
            md_table(checks, ["k", "formula", "paper"]), "",
            "## Verdict (pre-registered: batch cost/F_k inside [log2/12, 720] and log-slope in k < 0.3 on the larger half of the k grid)", "",
            md_table(kill, ["family", "batch cost/F_k min", "max", "log-slope in k", "verdict"]), "",
            "## All cells", "",
            md_table(rows, ["family", "k", "method", "cost", "cost/F_k", "cost/mu_k", "rejection_exact/F_k",
                            "censored", "source"])]
    write_text(store.dir / "SUMMARY.md", "\n".join(text) + "\n")
    print("\n".join(text[:12 + len(kill)]))


if __name__ == "__main__":
    ap = base_args(__doc__)
    ap.add_argument("--pools", nargs="*", help="JSONL files with {name, probs} per line (from exp5_llm_replay.py --export_laws)")
    a = ap.parse_args()
    if not a.summarize_only:
        run(a)
    summarize(a)
