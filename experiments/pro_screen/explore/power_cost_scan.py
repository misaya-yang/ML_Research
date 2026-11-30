"""Cost of the leave-out batch sampler for exact powering p^k (single source), against
  mu_k = E J_k (first k-fold collision; lower bound for every universal exact sampler) and
  CR_k = sequential Cramer-Rao bound max_l k^2 q_l/(1-q_l) [ (1-2q_l)/p_l + sum_x q_x^2/p_x ].
Usage: python power_cost_scan.py OUT.json
"""
import json, math, random, sys
import numpy as np
from math import comb

rng = np.random.default_rng(20261130); prng = random.Random(20261130)

def make(name):
    if name.startswith("uniform"):
        N = int(name.split("_")[1]); return (lambda n: rng.integers(0, N, n)), np.full(N, 1 / N)
    if name == "geometric":
        p = 0.5 ** np.arange(1, 61); p /= p.sum(); return (lambda n: rng.geometric(0.5, n) - 1), p
    if name.startswith("zipf"):
        N = int(name.split("_")[1]); p = np.arange(1, N + 1, dtype=float) ** -1.0; p /= p.sum()
        cdf = np.cumsum(p); cdf[-1] = 1
        return (lambda n: np.searchsorted(cdf, rng.random(n), side="right")), p
    if name.startswith("heavy"):
        N = int(name.split("_")[1]); p = np.r_[0.5, np.full(N, 0.5 / N)]; cdf = np.cumsum(p); cdf[-1] = 1
        return (lambda n: np.searchsorted(cdf, rng.random(n), side="right")), p
    raise ValueError(name)

def cr_bound(p, k):
    p = p[p > 0]; w = (p / p.max()) ** k; q = w / w.sum()
    s = float(np.sum(q * q / p))
    v = k * k * q / np.maximum(1 - q, 1e-300) * ((1 - 2 * q) / p + s)
    return float(v.max())

def mu_k(sample, k, reps):
    tot = 0
    for _ in range(reps):
        L = 4 * k
        while True:
            x = sample(L); order = np.argsort(x, kind="stable"); xs = x[order]
            start = np.r_[0, np.flatnonzero(xs[1:] != xs[:-1]) + 1]
            grp = np.repeat(start, np.diff(np.r_[start, len(xs)]))
            run = np.empty(L, dtype=np.int64); run[order] = np.arange(L) - grp + 1
            hit = np.flatnonzero(run >= k)
            if len(hit): tot += int(hit[0]) + 1; break
            L *= 2
    return tot / reps

def batch_cost(sample, k, outputs):
    costs = []
    for _ in range(outputs):
        tot, n = 0, k
        while True:
            x = sample(n); tot += n
            _, c = np.unique(x, return_counts=True)
            idx = np.flatnonzero(c >= k)
            if len(idx):
                w = [comb(int(c[i]), k) for i in idx]; C = sum(w)
                r = prng.randrange(C); j = 0
                while r >= w[j]: r -= w[j]; j += 1
                i = idx[j]; cl = int(c[i])
                Cp = C - comb(cl, k) + comb(cl - k, k)
                c[i] -= k; M = int(c.max())
                D = Cp + comb(M + k, k) - comb(M, k)
                if prng.randrange(D) < C: break
            n *= 2
        costs.append(tot)
    a = np.array(costs, dtype=float)
    return float(a.mean()), float(a.std(ddof=1) / math.sqrt(len(a)))

def main():
    out = sys.argv[1]; rows = []
    dists = ["uniform_2", "uniform_10", "uniform_100", "uniform_10000", "uniform_1000000",
             "geometric", "zipf_10000", "heavy_10000"]
    for name in dists:
        sample, p = make(name)
        for k in [2, 3, 4, 5, 6, 8, 10, 12, 16]:
            if name == "uniform_1000000" and k > 6: continue
            mu = mu_k(sample, k, 400); cr = cr_bound(p, k)
            ET, se = batch_cost(sample, k, 400)
            row = dict(dist=name, k=k, mu_k=mu, CR=cr, ET=ET, se=se, ET_over_mu=ET / mu,
                       ET_over_max=ET / max(mu, cr))
            rows.append(row); print(json.dumps(row), flush=True)
    json.dump(dict(seed=20261130, rows=rows), open(out, "w"), indent=1)

main()
