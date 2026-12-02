"""Adversarial search: how bad can layer-wise (lexicographic) maximization and RBV be
relative to the block optimum when the target puts mass only on canonical tokenizations?"""
import sys, numpy as np
sys.path.insert(0, "..")
from explore_ratio import lexi
from lp_block import strings, paths_upto, make_target, solve_lp, rbv, is_canonical

def perturb_cond(cond, rng, s):
    out = {}
    for y, d in cond.items():
        toks = list(d)
        if not toks:
            out[y] = d; continue
        w = np.array([d[t] for t in toks])
        x = np.log(w + 1e-9) + s * rng.standard_normal(len(w)); e = np.exp(x - x.max())
        out[y] = dict(zip(toks, e / e.sum()))
    return out

rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
best = {"lexi": (2, None), "rbv": (2, None)}
for restart in range(int(sys.argv[2]) if len(sys.argv) > 2 else 12):
    L = 4; K = 3
    allstr = [x for l in range(2, 4) for x in strings(l)]
    T = sorted(set(["a", "b"] + list(rng.choice(allstr, size=rng.integers(1, 4), replace=False))), key=lambda t: (len(t), t))
    S = strings(L); paths = paths_upto(T, K, L)
    Q = rng.dirichlet(np.ones(len(S)) * 0.3)
    cond = make_target(T, paths, K, rng, canonical=True, conc=0.3)
    def score(cond, Q):
        opt, _ = solve_lp(T, cond, S, Q, K, paths)
        if opt < 1e-6: return 2, 2
        return lexi(T, cond, S, Q, K, paths) / opt, rbv(T, cond, S, Q, K) / opt
    cur = score(cond, Q)
    for it in range(40):
        c2 = perturb_cond(cond, rng, 0.7)
        x = np.log(Q + 1e-9) + 0.7 * rng.standard_normal(len(Q)); Q2 = np.exp(x - x.max()); Q2 /= Q2.sum()
        sc = score(c2, Q2)
        if sc[0] < cur[0]: cond, Q, cur = c2, Q2, sc
    if cur[0] < best["lexi"][0]: best["lexi"] = (cur[0], T)
    print(f"restart {restart}: lexi/opt {cur[0]:.4f}  rbv/opt {cur[1]:.4f}  T={T}", flush=True)
print("worst canonical lexi/opt:", best["lexi"])
