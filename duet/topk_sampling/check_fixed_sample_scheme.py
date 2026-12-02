"""Exactness and acceptance of the fixed-sample protocol (Prop T4) for lossless
speculative sampling when the verifier knows the draft q exactly but sees the
target p only through i.i.d. samples (k = 0: no top-k probabilities).

Protocol for a drafted X = t:
  accept stage: draw N target samples, c = #{i : Z_i = t};
                accept (output t) with prob A_t(c) = min(1, (1-delta) c / (N q(t))).
  residual:     repeat { draw W ~ p; draw N-1 fresh samples, c' = #{i : Z_i = W};
                accept W with prob B_W(c') = max(delta, 1 - N q(W) / (c'+1)) }.
B is exactly the degree-(N-1) Bernstein coefficient vector of
g_W(s) = 1 - q(W) f_W(s)/s, so the residual output is proportional to
p(t) - q(t) f_t(p(t)) and the output law is exactly p.  This script computes
P(Y = t) from A and B directly (not from that identity) and reports the TV.
Expected target samples per verification = N + N = 2N.
"""
import numpy as np
from scipy.stats import binom

def accept_prob(pt, qt, N, delta):
    c = np.arange(N + 1)
    A = np.minimum(1.0, (1 - delta) * c / (N * qt))
    return float(np.dot(A, binom.pmf(c, N, pt)))

def residual_coin(pt, qt, N, delta):
    c = np.arange(N)                      # c' ~ Bin(N-1, p(W))
    B = np.maximum(delta, 1 - N * qt / (c + 1))
    assert B.min() >= 0 and B.max() <= 1
    return float(np.dot(B, binom.pmf(c, N - 1, pt)))

def run(p, q, N, delta):
    acc = np.array([accept_prob(p[t], q[t], N, delta) for t in range(len(p))])
    g = np.array([residual_coin(p[t], q[t], N, delta) for t in range(len(p))])
    alpha = float(np.dot(q, acc))
    res = p * g
    out = q * acc + (1 - alpha) * res / res.sum()
    return alpha, 0.5 * np.abs(out - p).sum(), abs(res.sum() - (1 - alpha))

if __name__ == "__main__":
    rng = np.random.default_rng(0)
    print("inst  N     delta  alpha     opt(sum min)  indep(sum pq)  TV(out,p)  |sum res-(1-alpha)|")
    worst = 0.0
    for trial in range(5):
        n = int(rng.integers(4, 40))
        p = rng.dirichlet(np.ones(n) * 0.5); q = rng.dirichlet(np.ones(n) * 0.5)
        opt = np.minimum(p, q).sum(); ind = float(np.dot(p, q))
        for N, delta in [(8, 0.2), (64, 0.1), (1024, 0.03), (16384, 0.01)]:
            a, tv, cons = run(p, q, N, delta)
            worst = max(worst, tv, cons)
            print(f"{trial}(n={n:<2}) {N:<5} {delta:<5}  {a:.4f}    {opt:.4f}        {ind:.4f}         {tv:.1e}    {cons:.1e}")
    print("worst TV / consistency error:", worst)
    # Monte Carlo sanity check of the actual sampling procedure
    p = np.array([0.5, 0.3, 0.15, 0.05]); q = np.array([0.1, 0.4, 0.3, 0.2])
    N, delta, R = 32, 0.1, 200000
    rr = np.random.default_rng(1); counts = np.zeros(4); accn = 0; used = 0
    for _ in range(R):
        x = rr.choice(4, p=q)
        z = rr.choice(4, size=N, p=p); used += N
        c = int((z == x).sum())
        if rr.random() < min(1.0, (1 - delta) * c / (N * q[x])):
            counts[x] += 1; accn += 1; continue
        while True:
            w = rr.choice(4, p=p)
            z = rr.choice(4, size=N - 1, p=p); used += N
            cc = int((z == w).sum())
            if rr.random() < max(delta, 1 - N * q[w] / (cc + 1)):
                counts[w] += 1; break
    a, tv, _ = run(p, q, N, delta)
    print("MC: empirical law", np.round(counts / R, 4), "target", p,
          "emp TV", round(0.5 * np.abs(counts / R - p).sum(), 4))
    print("MC: accept rate", round(accn / R, 4), "exact", round(a, 4),
          "samples/verify", round(used / R, 2), "(theory 2N =", 2 * N, ")")
