"""Check: sampling teacher tokens at a prefix until token y appears (N draws, N~Geom(p_y)),
T = sum_{k=1}^{N-1} 1/k is unbiased for -log p_y, with E[N] = 1/p_y.
For a student token y ~ q: expected teacher draws = sum_y q_y/p_y (>= K_eff; equals |supp p| when q = p).
Also report Var(T) * E[N] against (1-p)/p (sequential Cramer-Rao-type benchmark)."""
import numpy as np
rng = np.random.default_rng(0)
H = lambda m: np.concatenate([[0.0], np.cumsum(1.0 / np.arange(1, m + 1))])
Hc = H(10**7)
print("p      E[T]      -log p    E[N]     1/p    Var(T)*E[N]  (1-p)/p")
for p in [0.9, 0.5, 0.1, 0.01, 0.001]:
    N = rng.geometric(p, size=400000)
    T = Hc[N - 1]
    print(f"{p:<6} {T.mean():8.4f} {-np.log(p):8.4f} {N.mean():9.2f} {1/p:8.1f} {T.var()*N.mean():10.3f} {(1-p)/p:10.3f}")
# chi2 cost identity on a random teacher/student pair
K = 50
p = rng.dirichlet(np.ones(K)); q = rng.dirichlet(np.ones(K))
draws = []
for _ in range(100000):
    y = rng.choice(K, p=q)
    draws.append(rng.geometric(p[y]))
cost = np.sum(q / p)
print(f"MC teacher draws per student token {np.mean(draws):.3f}  vs sum q/p = {cost:.3f}  (q=p would give K={K})")
