"""Search for two instances that agree on everything a lattice-local verifier can see for the
observed draft s (full target next-token vectors at every lattice node of s; draft prefix
masses Qbar(x) for every prefix x of s; Q(s)), yet have disjoint optimal-decision ranges for
some flow variable F_i(y, s). Such a pair proves no lattice-local verifier is block-optimal."""
import sys, numpy as np
sys.path.insert(0, "..")
from explore_ratio import build
from lp_block import strings, paths_upto, make_target
from scipy.optimize import linprog
from scipy.sparse import vstack, csr_matrix

def ranges(T, cond, S, Q, K, paths, j0):
    var, A, b = build(T, cond, S, Q, K, paths)
    n = len(var); c = -np.ones(n)
    r = linprog(c, A_ub=A, b_ub=b, bounds=(0, None), method="highs"); opt = -r.fun
    A2 = vstack([A, csr_matrix(c.reshape(1, -1))]); b2 = np.concatenate([b, [-(opt - 1e-8)]])
    out = {}
    for (i, y, j), k in var.items():
        if j != j0: continue
        e = np.zeros(n); e[k] = 1
        lo = linprog(e, A_ub=A2, b_ub=b2, bounds=(0, None), method="highs")
        hi = linprog(-e, A_ub=A2, b_ub=b2, bounds=(0, None), method="highs")
        if lo.status or hi.status: continue
        out[(i, y)] = (lo.fun, -hi.fun)
    return opt, out

rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
found = 0
for trial in range(int(sys.argv[2]) if len(sys.argv) > 2 else 60):
    L = 4; K = 3
    allstr = [x for l in range(2, 4) for x in strings(l)]
    T = sorted(set(["a", "b"] + list(rng.choice(allstr, size=rng.integers(1, 4), replace=False))), key=lambda t: (len(t), t))
    S = strings(L); paths = paths_upto(T, K, L)
    Q = rng.dirichlet(np.ones(len(S)) * 0.5)
    cond = make_target(T, paths, K, rng, canonical=False, conc=0.5)
    j0 = int(np.argmax(Q)); s0 = S[j0]
    lattice = {y for i in range(K) for y in paths[i] if s0.startswith("".join(y))}
    # instance B: re-randomize off-lattice conditionals; redistribute Q within LCP classes
    cond2 = dict(cond)
    cond3 = make_target(T, paths, K, rng, canonical=False, conc=0.5)
    for y in cond3:
        if y not in lattice: cond2[y] = cond3[y]
    Q2 = Q.copy()
    lcp = [next((l for l in range(L) if S[j][l] != s0[l]), L) for j in range(len(S))]
    for l in range(L):
        idx = [j for j in range(len(S)) if lcp[j] == l]
        if len(idx) > 1:
            Q2[idx] = Q[idx].sum() * rng.dirichlet(np.ones(len(idx)) * 0.3)
    o1, r1 = ranges(T, cond, S, Q, K, paths, j0)
    o2, r2 = ranges(T, cond2, S, Q2, K, paths, j0)
    for key in r1:
        if key in r2:
            (a1, b1), (a2, b2) = r1[key], r2[key]
            if b1 < a2 - 1e-6 or b2 < a1 - 1e-6:
                found += 1
                print("DISJOINT", "T=", T, "s=", s0, "node", key, r1[key], r2[key], "OPT", round(o1,4), round(o2,4))
                break
print("pairs with disjoint optimal decisions:", found)
