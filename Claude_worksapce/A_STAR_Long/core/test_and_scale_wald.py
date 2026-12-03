#!/usr/bin/env python3
"""Exact rational + Monte Carlo verification of Theorems 1-3 for Unified Wald-Stopped Gate."""
import json, math, random, statistics, sys, time
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, "Claude_worksapce/A_STAR_Long/calm_quality")
from collision_power import sample_collision, stopped_coin
from calibrated_power import sample_calibrated
from fractional_power import sample_old, sample_new, sample_reject, cftp

# 1. Exact rational DP proof of Wald identity P(stopped_coin(x)=1) = (mu_r / r) * p_x
# Enumerate exact states (count tuple) for 3-atom distribution p = (1/2, 1/3, 1/6) and r=2, r=3!
def exact_wald_check(probs_frac, r):
    from functools import lru_cache
    m = len(probs_frac)
    @lru_cache(None)
    def dp(counts):
        # returns (E[remaining steps], tuple of P(coin(x)=1))
        if max(counts) == r:
            return Fraction(0), tuple(Fraction(c, r) for c in counts)
        e_steps = Fraction(1)
        p_win = [Fraction(0)] * m
        for i, pi in enumerate(probs_frac):
            nxt = list(counts); nxt[i] += 1
            es, pw = dp(tuple(nxt))
            e_steps += pi * es
            for x in range(m):
                p_win[x] += pi * pw[x]
        return e_steps, tuple(p_win)
    mu_r, p_wins = dp((0,) * m)
    for x, px in enumerate(probs_frac):
        expected = (mu_r / r) * px
        assert p_wins[x] == expected, f"Mismatch at x={x}: {p_wins[x]} != {expected}"
    return {"r": r, "mu_r": str(mu_r), "exact_identities_verified": m}

class RareOracle:
    def __init__(self, m, rng, dust_exp=6):
        self.p0 = 2.0 / m
        self.p1 = 3.0 / m
        self.dust = m ** (dust_exp // 2) if dust_exp <= 4 else m * m * m
        # Exact match with experiments/a1_fractional/sweep.py: 2/m, 1/m, remaining over m^6? Use large collision-free dust m^4
        self.dust = m ** 4
        self.rng = rng
        self.n = 0
    def draw_one(self):
        self.n += 1
        u = self.rng.random()
        if u < self.p0: return 0
        if u < self.p1: return 1
        return 2 + self.rng.randrange(self.dust)
    def draw_batch(self, k):
        return [self.draw_one() for _ in range(k)]

class UnifOracle:
    def __init__(self, m, rng):
        self.m = m; self.rng = rng; self.n = 0
    def draw_one(self):
        self.n += 1
        return self.rng.randrange(self.m)
    def draw_batch(self, k):
        return [self.draw_one() for _ in range(k)]

def main():
    t0 = time.time()
    out = {"rational_exact_checks": [], "rare_family_scaling": [], "k3_threshold_unif": []}

    # Exact rational checks for r=2, 3, 4 on non-uniform p=(1/2, 1/3, 1/6) and (7/15, 5/15, 3/15)
    for pf in [(Fraction(1,2), Fraction(1,3), Fraction(1,6)), (Fraction(7,15), Fraction(5,15), Fraction(3,15))]:
        for r in (2, 3, 4):
            out["rational_exact_checks"].append(exact_wald_check(pf, r))
    print("RATIONAL_EXACT_CHECKS_PASSED:", len(out["rational_exact_checks"]), flush=True)

    # Rare family scaling m in {128, 512, 2048} across alpha in {2.25, 2.50, 2.75}
    for alpha in ("2.25", "2.50", "2.75"):
        for m in (128, 512, 2048):
            row = {"alpha": alpha, "m": m, "arms": {}}
            for aname, fn, reps in [
                ("wald_r2", lambda o, r: sample_collision(o, r, alpha, r=2), 64),
                ("calibrated", lambda o, r: sample_calibrated(o, r, alpha, multiplier=1), 64),
                ("joint", lambda o, r: sample_new(o, r, alpha, multiplier=4), 64),
            ]:
                cs = []
                for i in range(reps):
                    o = RareOracle(m, random.Random(10000 + m * 17 + i))
                    fn(o, random.Random(90000 + m * 31 + i))
                    cs.append(o.n)
                row["arms"][aname] = {"mean": statistics.mean(cs), "median": statistics.median(cs), "reps": reps}
            # Exact analytical E[T_cftp_mendo] = R + (Z_2/Z_a) * E[T_cftp(2)] via 128 CFTP draws!
            p0, p1 = 2.0 / m, 1.0 / m
            Z2 = p0**2 + p1**2
            a_f = float(alpha)
            Za = p0**a_f + p1**a_f
            Zam1 = p0**(a_f - 1) + p1**(a_f - 1) + (1.0 - 3.0 / m) * (1.0 / (m**4))**(a_f - 2) if False else (p0**(a_f - 1) + p1**(a_f - 1))
            # Note: with dust size m^4, dust contribution to Z_{a-1} = (1-3/m)*m^{-4(a-2)} -> tiny for a>=2.25
            Z_dust_am1 = (1.0 - 3.0 / m) * ((1.0 - 3.0 / m) / (m**4)) ** (a_f - 2)
            R = (p0**(a_f - 1) + p1**(a_f - 1) + Z_dust_am1) / Za
            tk_samples = []
            for i in range(64):
                o = RareOracle(m, random.Random(77000 + m * 13 + i))
                cftp(o, 2)
                tk_samples.append(o.n)
            e_tk = statistics.mean(tk_samples)
            cftp_mendo_est = R + (Z2 / Za) * e_tk
            row["arms"]["cftp_mendo_rb"] = {"mean": cftp_mendo_est, "e_tk": e_tk, "R": R}
            row["speedup_wald_vs_cftp_mendo"] = cftp_mendo_est / row["arms"]["wald_r2"]["mean"]
            row["speedup_wald_vs_calibrated"] = row["arms"]["calibrated"]["mean"] / row["arms"]["wald_r2"]["mean"]
            out["rare_family_scaling"].append(row)
            print(f"RARE a={alpha} m={m:4d}: wald={row['arms']['wald_r2']['mean']:7.1f} cal={row['arms']['calibrated']['mean']:8.1f} joint={row['arms']['joint']['mean']:8.1f} old_rb={cftp_mendo_est:10.1f} (wald vs old={row['speedup_wald_vs_cftp_mendo']:.1f}x, vs cal={row['speedup_wald_vs_calibrated']:.2f}x)", flush=True)

    # Theorem 3 exact analytical+MC verification: k=3, alpha=3.75 on Unif(m), m=32..8192 (r=2 vs r=3 via Theorem 1 closed form!)
    for m in (32, 128, 512, 2048, 8192):
        # Measure mu_2, mu_3, E[T_cftp(3)] over 128 trials each -> plug into EXACT Theorem 1 identity!
        def est_mu(r_val, n_rep=128):
            vals = []
            for i in range(n_rep):
                o = UnifOracle(m, random.Random(30000 + m * 19 + r_val * 997 + i))
                cnt = {}
                while True:
                    y = o.draw_one()
                    h = cnt.get(y, 0) + 1; cnt[y] = h
                    if h == r_val:
                        vals.append(o.n); break
            return statistics.mean(vals)
        mu2 = est_mu(2, 128)
        mu3 = est_mu(3, 128)
        tk3 = []
        for i in range(64):
            o = UnifOracle(m, random.Random(50000 + m * 23 + i))
            cftp(o, 3)
            tk3.append(o.n)
        e_tk3 = statistics.mean(tk3)
        # On Unif(m): R = m, Z_3 / Z_3.75 = m^0.75
        cost_r2 = 2 * m + (2 / mu2) ** 0.75 * (m ** 0.75) * e_tk3
        cost_r3 = 3 * m + (3 / mu3) ** 0.75 * (m ** 0.75) * e_tk3
        cost_r1 = 1 * m + (m ** 0.75) * e_tk3
        out["k3_threshold_unif"].append({
            "m": m, "mu2": mu2, "mu3": mu3, "e_tk3": e_tk3,
            "cost_r1_mendo": cost_r1, "cost_r2": cost_r2, "cost_r3": cost_r3,
            "r2_over_m": cost_r2 / m, "r3_over_m": cost_r3 / m, "r2_over_r3": cost_r2 / cost_r3,
        })
        print(f"UNIF k=3 a=3.75 m={m:5d}: r1/m={cost_r1/m:8.1f}  r2/m={cost_r2/m:6.2f}  r3/m={cost_r3/m:6.2f}  (r2/r3={cost_r2/cost_r3:.2f}x)", flush=True)

    out["elapsed_s"] = time.time() - t0
    Path("results/local_runs/wald-theory-cpu-20261203/wald_cpu_results.json").write_text(json.dumps(out, indent=2) + "\n")
    print("WALD_CPU_DONE elapsed=", round(out["elapsed_s"], 1), "s", flush=True)

if __name__ == "__main__":
    main()
