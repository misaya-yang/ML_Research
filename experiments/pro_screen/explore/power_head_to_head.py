"""Head-to-head on exact powering p^k: Collision-map CFTP (Algorithm 1 of the ICLR'27 submission,
reimplemented from the paper text) vs the leave-out batch sampler (dyadic, single output) and the
batch sampler at the best fixed batch size (the regime where earlier outputs choose n).
Also LLM-like answer laws: top answer mass a, the rest geometric over a long tail.
Usage: python power_head_to_head.py OUT.json
"""
import json, math, random, sys
import numpy as np
from math import comb

rng = np.random.default_rng(7); prng = random.Random(7)

def law(name):
    if name.startswith("uniform"):
        N = int(name.split("_")[1]); return lambda n: rng.integers(0, N, n)
    if name == "geometric":
        return lambda n: rng.geometric(0.5, n) - 1
    if name.startswith("zipf"):
        N = int(name.split("_")[1]); p = np.arange(1, N + 1, dtype=float) ** -1.0; p /= p.sum()
        cdf = np.cumsum(p); cdf[-1] = 1; return lambda n: np.searchsorted(cdf, rng.random(n), side="right")
    if name.startswith("answers"):           # answers_a: top answer mass a, tail geometric(0.3) over 1..
        a = float(name.split("_")[1])
        def s(n):
            top = rng.random(n) < a
            return np.where(top, 0, rng.geometric(0.3, n))
        return s
    raise ValueError(name)

def first_kfold(sample, k):
    L = 4 * k
    while True:
        x = sample(L); order = np.argsort(x, kind="stable"); xs = x[order]
        start = np.r_[0, np.flatnonzero(xs[1:] != xs[:-1]) + 1]
        grp = np.repeat(start, np.diff(np.r_[start, len(xs)]))
        run = np.empty(L, dtype=np.int64); run[order] = np.arange(L) - grp + 1
        hit = np.flatnonzero(run >= k)
        if len(hit):
            J = int(hit[0]) + 1; blk = x[:J]
            return int(blk[-1]), set(np.unique(blk).tolist()) - {int(blk[-1])}, J
        L *= 2

def cftp(sample, k):
    y, A, tot = first_kfold(sample, k)
    d = y; D = {x: x for x in A}
    while D:
        y, A, c = first_kfold(sample, k); tot += c
        d2 = D.get(y, d); D2 = {}
        for x in A:
            v = D.get(x, d)
            if v != d2: D2[x] = v
        d, D = d2, D2
    return tot

def batch_once(sample, k, n):
    x = sample(n); _, c = np.unique(x, return_counts=True)
    idx = np.flatnonzero(c >= k)
    if not len(idx): return False
    w = [comb(int(c[i]), k) for i in idx]; C = sum(w)
    r = prng.randrange(C); j = 0
    while r >= w[j]: r -= w[j]; j += 1
    i = idx[j]; cl = int(c[i]); Cp = C - comb(cl, k) + comb(cl - k, k)
    c[i] -= k; M = int(c.max())
    return prng.randrange(Cp + comb(M + k, k) - comb(M, k)) < C

def batch_dyadic(sample, k):
    tot, n = 0, k
    while True:
        tot += n
        if batch_once(sample, k, n): return tot
        n *= 2

def batch_best_fixed(sample, k, n_hint, trials=300):
    best = math.inf; n = max(k, int(n_hint / 4))
    while n <= 16 * n_hint:
        acc = sum(batch_once(sample, k, n) for _ in range(trials)) / trials
        if acc > 0: best = min(best, n / acc)
        n = int(math.ceil(n * 1.25))
    return best

def mean(f, reps):
    a = np.array([f() for _ in range(reps)], dtype=float); return float(a.mean()), float(a.std(ddof=1) / math.sqrt(reps))

rows = []
for name in ["uniform_2", "uniform_10", "uniform_100", "uniform_10000", "geometric", "zipf_10000",
             "answers_0.3", "answers_0.5", "answers_0.7", "answers_0.9"]:
    s = law(name)
    for k in [2, 3, 4, 6, 8]:
        if name == "uniform_10000" and k > 6: continue
        mu, _ = mean(lambda: first_kfold(s, k)[2], 400)
        cf, cfse = mean(lambda: cftp(s, k), 300)
        bd, bdse = mean(lambda: batch_dyadic(s, k), 300)
        bf = batch_best_fixed(s, k, bd / 2)
        row = dict(dist=name, k=k, mu_k=mu, cftp=cf, cftp_se=cfse, batch=bd, batch_se=bdse,
                   batch_fixed=bf, hybrid_oracle=min(cf, bd))
        rows.append(row); print(json.dumps(row), flush=True)
json.dump(dict(seed=7, rows=rows), open(sys.argv[1], "w"), indent=1)
