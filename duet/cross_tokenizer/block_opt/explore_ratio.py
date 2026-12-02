"""Block-verification LP (THEORY.md Thm 3): compare the optimum with
 (a) lexicographic layer-wise maximization, (b) RBV (retokenize + Sun).
Random small instances over alphabet {a,b}; prints worst ratios."""
import sys, itertools, numpy as np
sys.path.insert(0, "..")
from lp_block import strings, paths_upto, make_target, solve_lp, rbv, pc
from scipy.optimize import linprog
from scipy.sparse import lil_matrix

def build(T, cond, S, Q, K, paths):
    var = {}
    for i in range(1, K + 1):
        for y in paths[i]:
            st = "".join(y)
            for j, s in enumerate(S):
                if s.startswith(st): var[(i, y, j)] = len(var)
    R = []
    for j in range(len(S)):
        co = {var[(1, y, j)]: 1.0 for y in paths[1] if (1, y, j) in var}
        if co: R.append((co, Q[j]))
    for i in range(1, K):
        for y in paths[i]:
            for j in range(len(S)):
                if (i, y, j) not in var: continue
                co = {var[(i + 1, y + (t,), j)]: 1.0 for t in T if (i + 1, y + (t,), j) in var}
                if co:
                    co[var[(i, y, j)]] = -1.0; R.append((co, 0.0))
    for i in range(1, K + 1):
        for y in paths[i]:
            co = {}
            for j in range(len(S)):
                if (i, y, j) in var: co[var[(i, y, j)]] = 1.0
            if not co: continue
            pr = pc(cond, y)
            if i == 1: R.append((co, pr))
            else:
                for j in range(len(S)):
                    if (i - 1, y[:-1], j) in var:
                        k = var[(i - 1, y[:-1], j)]; co[k] = co.get(k, 0) - pr
                R.append((co, 0.0))
    A = lil_matrix((len(R), len(var))); b = np.zeros(len(R))
    for r, (co, bb) in enumerate(R):
        for k, v in co.items(): A[r, k] = v
        b[r] = bb
    return var, A.tocsr(), b

def lexi(T, cond, S, Q, K, paths):
    var, A, b = build(T, cond, S, Q, K, paths)
    n = len(var); A_ub = A; b_ub = b.copy()
    extra_A = []; extra_b = []
    total = 0.0
    from scipy.sparse import vstack, csr_matrix
    for lev in range(1, K + 1):
        c = np.zeros(n)
        for (i, y, j), k in var.items():
            if i == lev: c[k] = -1
        AA = A_ub if not extra_A else vstack([A_ub, csr_matrix(np.array(extra_A))])
        bb = np.concatenate([b_ub, np.array(extra_b)]) if extra_A else b_ub
        r = linprog(c, A_ub=AA, b_ub=bb, bounds=(0, None), method="highs")
        if r.status != 0:
            bb = bb.copy(); bb[len(b_ub):] += 1e-6
            r = linprog(c, A_ub=AA, b_ub=bb, bounds=(0, None), method="highs")
        val = -r.fun; total += val
        extra_A.append(c.copy()); extra_b.append(-(val - 1e-7))  # keep level >= val
    return total

def main():
    rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
    worst_lex = (9, None); worst_rbv = (9, None); stats = []
    for trial in range(int(sys.argv[2]) if len(sys.argv) > 2 else 200):
        L = rng.integers(3, 6); K = rng.integers(2, 4)
        extra = rng.integers(1, 5)
        allstr = [s for l in range(2, 4) for s in strings(l)]
        T = ["a", "b"] + list(rng.choice(allstr, size=extra, replace=False))
        T = sorted(set(T), key=lambda t: (len(t), t))
        S = strings(L)
        Q = rng.dirichlet(np.ones(len(S)) * rng.choice([0.1, 0.5, 2.0]))
        paths = paths_upto(T, K, L)
        canon = bool(rng.integers(0, 2))
        cond = make_target(T, paths, K, rng, canonical=canon, conc=rng.choice([0.2, 0.5, 2.0]))
        opt, _ = solve_lp(T, cond, S, Q, K, paths)
        lx = lexi(T, cond, S, Q, K, paths)
        rb = rbv(T, cond, S, Q, K)
        if opt > 1e-9:
            stats.append((lx / opt, rb / opt, (1 + lx) / (1 + opt), canon))
            if lx / opt < worst_lex[0]: worst_lex = (lx / opt, (T, L, K, canon, opt, lx))
            if rb / opt < worst_rbv[0]: worst_rbv = (rb / opt, (T, L, K, canon, opt, rb))
    st = np.array([s[:3] for s in stats])
    print("instances", len(st))
    print("lexi/opt: mean %.4f  min %.4f   frac<1-1e-6: %.3f" % (st[:,0].mean(), st[:,0].min(), (st[:,0] < 1 - 1e-6).mean()))
    print("rbv/opt : mean %.4f  min %.4f" % (st[:,1].mean(), st[:,1].min()))
    print("(1+lexi)/(1+opt) min %.4f" % st[:,2].min())
    print("worst lexi", worst_lex)

if __name__ == '__main__':
    main()
