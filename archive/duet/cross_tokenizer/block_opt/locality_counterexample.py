"""Two instances with identical information on the lattice of the observed draft s='aab'
(same target conditionals on every target-token sequence whose string is a prefix of s,
same draft prefix masses Qbar(a), Qbar(aa), Qbar(aab)), but disjoint sets of optimal
decisions for s. So no verifier that sees only lattice-local quantities is block-optimal."""
import sys, numpy as np
sys.path.insert(0, "..")
from explore_ratio import build
from lp_block import paths_upto
from scipy.optimize import linprog
from scipy.sparse import vstack, csr_matrix

T = ["a", "b", "aab"]; K = 3; L = 3
S = ["aab", "aba"]; Q = [0.5, 0.5]
paths = paths_upto(T, K, L)

def instance(pba):
    # target: p(a)=1/2, p(aab)=1/2, p(b)=0 at root
    cond = {(): {"a": .5, "b": 0.0, "aab": .5}}
    # after (a): p(a|a)=1/2 is on s's lattice; remaining 1/2 goes to b (A) or to aab (B: off-lattice for s)
    cond[("a",)] = {"a": .5, "b": pba, "aab": .5 - pba}
    cond[("a", "a")] = {"b": 1.0, "a": 0.0, "aab": 0.0}
    cond[("a", "b")] = {"a": 1.0, "b": 0.0, "aab": 0.0}
    for y in paths[1] + paths[2]:
        cond.setdefault(y, {"a": 1/3, "b": 1/3, "aab": 1/3})
    return cond

def decision_range(cond):
    var, A, b = build(T, cond, S, Q, K, paths)
    n = len(var); c = -np.ones(n)
    r = linprog(c, A_ub=A, b_ub=b, bounds=(0, None), method="highs"); opt = -r.fun
    k = var[(1, ("a",), 0)]  # flow of s='aab' into token (a)
    A2 = vstack([A, csr_matrix(c.reshape(1, -1))]); b2 = np.concatenate([b, [-(opt - 1e-9)]])
    e = np.zeros(n); e[k] = 1
    lo = linprog(e, A_ub=A2, b_ub=b2, bounds=(0, None), method="highs").fun
    hi = -linprog(-e, A_ub=A2, b_ub=b2, bounds=(0, None), method="highs").fun
    return opt, lo, hi

for name, pba in [("A: p(b|a)=1/2", 0.5), ("B: p(b|a)=0, p(aab|a)=1/2", 0.0)]:
    opt, lo, hi = decision_range(instance(pba))
    print(f"{name}: OPT={opt:.4f}; optimal flow of s=aab into token (a) in [{lo:.4f}, {hi:.4f}]")
