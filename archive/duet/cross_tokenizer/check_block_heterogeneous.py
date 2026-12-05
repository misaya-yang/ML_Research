import sys, itertools, numpy as np
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from lp_block import *
rng = np.random.default_rng(2)
L, K = 4, 3
S = strings(L)
cands = ["aa", "ab", "ba", "bb", "aaa", "aab", "aba", "abb", "baa", "bab"]
for canonical in (False, True):
    rows = []
    for trial in range(60):
        T = list(ALPHA) + list(rng.choice(cands, size=rng.integers(2, 6), replace=False))
        paths = paths_upto(T, K, L)
        cond = make_target(T, paths, K, rng, canonical=canonical)
        Q = rng.dirichlet(np.ones(len(S)) * 0.3)
        lp, lev = solve_lp(T, cond, S, Q, K, paths)
        r = rbv(T, cond, S, Q, K)
        a1 = alpha_k_star(T, cond, S, Q, 1, paths)
        rows.append((lp, r, lev[0], a1))
    A = np.array(rows)
    print("canonical target" if canonical else "arbitrary target",
          "| mean LP %.3f  RBV %.3f  gap mean %.4f max %.4f frac>1e-6 %.2f | level1 LP %.3f vs alpha*_1 %.3f (max diff %.2e)"
          % (A[:,0].mean(), A[:,1].mean(), (A[:,0]-A[:,1]).mean(), (A[:,0]-A[:,1]).max(), ((A[:,0]-A[:,1])>1e-6).mean(),
             A[:,2].mean(), A[:,3].mean(), np.abs(A[:,2]-A[:,3]).max()))
