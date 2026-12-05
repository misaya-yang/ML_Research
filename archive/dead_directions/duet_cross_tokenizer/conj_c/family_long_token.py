"""Canonical-target family where layer-wise (lexicographic) maximization gets 2/(l-1) of the block optimum.
T = {a, b, a^l}. Drafts: c_l = a^l b ... and c_1 = a b ..., each 1/2.
Target: p(a)=p(a^l)=1/2; after j<l-1 single a's: a w.p. 1; after l-1 single a's: b; after (a^l): a.
All supported target sequences are canonical (greedy) tokenizations."""
import sys
sys.path.insert(0, ".."); sys.path.insert(0, "../block_opt")
from lp_block import strings, paths_upto, solve_lp, rbv, is_canonical
from explore_ratio import lexi

def instance(l):
    A = "a" * l
    T = ["a", "b", A]
    L = l + 1; K = l
    S = [A + "b", "ab" + "a" * (l - 1)]
    Q = [0.5, 0.5]
    paths = paths_upto(T, K, L)
    cond = {}
    for i in range(K):
        for y in paths[i]:
            if y == (): d = {"a": 0.5, A: 0.5}
            elif all(t == "a" for t in y) and len(y) < l - 1: d = {"a": 1.0}
            elif all(t == "a" for t in y): d = {"b": 1.0}
            elif y[0] == A: d = {"a": 1.0}
            else: d = {"a": 1.0} if "".join(y)[-1] == "b" else {"b": 1.0}
            # keep only canonical continuations
            d = {t: v for t, v in d.items() if is_canonical(y + (t,), T)}
            z = sum(d.values()); cond[y] = {t: v / z for t, v in d.items()} if z else {}
    return T, cond, S, Q, K, paths

for l in range(3, 8):
    T, cond, S, Q, K, paths = instance(l)
    # sanity: every supported sequence is canonical
    for y, d in cond.items():
        for t in d: assert is_canonical(y + (t,), T)
    opt, lev = solve_lp(T, cond, S, Q, K, paths)
    lx = lexi(T, cond, S, Q, K, paths)
    rb = rbv(T, cond, S, Q, K)
    print(f"l={l}: OPT={opt:.4f} (theory {(l-1)/2:.4f})  lexi={lx:.4f}  RBV={rb:.4f}  lexi/OPT={lx/opt:.4f} (theory {2/(l-1):.4f})")
