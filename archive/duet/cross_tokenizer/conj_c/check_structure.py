"""Lemma (canonical = greedy longest-match tokenization). For a draft string s with greedy
tokenization g = (g1, g2, ...), every canonical token sequence y with str(y) a prefix of s is
  g_{1:m} + greedy(r)   for some m and some proper prefix r of g_{m+1} (r may be empty),
so an off-spine path never passes the end of g_{m+1}: off the
spine a string can collect at most b(T) more tokens, b(T) = max_{g in T, r proper prefix} |greedy(r)|.
This script checks the lemma by enumeration on random vocabularies; also checks RBV unboundedness."""
import sys, itertools, numpy as np
sys.path.insert(0, ".."); sys.path.insert(0, "../block_opt")
from lp_block import strings, greedy_tok, is_canonical, rbv, solve_lp, paths_upto
from search_branch import branch_len

def canon_paths(s, T, maxtok=8):
    out = []; frontier = [()]
    while frontier:
        nxt = []
        for y in frontier:
            for t in T:
                z = y + (t,); w = "".join(z)
                if s.startswith(w) and is_canonical(z, T):
                    out.append(z); nxt.append(z)
        frontier = nxt
    return out

rng = np.random.default_rng(0); bad = 0; n = 0
for trial in range(300):
    allstr = [x for l in range(2, 5) for x in strings(l)]
    T = sorted(set(["a", "b"]) | set(rng.choice(allstr, size=rng.integers(1, 6), replace=False)), key=lambda t: (len(t), t))
    b = branch_len(T)
    for s in rng.choice(strings(7), size=5, replace=False):
        g = tuple(greedy_tok(s, T))
        spine = {g[:m] for m in range(len(g) + 1)}
        for y in canon_paths(s, T):
            n += 1
            if y in spine: continue
            m = max(k for k in range(len(y) + 1) if y[:k] == g[:k])
            r = "".join(y[m:])
            ok = (len(r) < len(g[m]) and tuple(greedy_tok(r, T)) == y[m:] and len(y) - m <= b)
            if not ok: bad += 1; print("violation", T, s, g, y)
print(f"lemma check: {n} canonical compatible paths, {bad} violations")

# RBV unbounded already at depth 1: T={a,b,ab}, draft always 'ab', target p(a)=1-e, p(ab)=e.
for e in [0.1, 0.01, 0.001]:
    T = ["a", "b", "ab"]; S = ["ab"]; Q = [1.0]; K = 1; paths = paths_upto(T, K, 2)
    cond = {(): {"a": 1 - e, "ab": e}}
    opt, _ = solve_lp(T, cond, S, Q, K, paths)
    print(f"eps={e}: OPT={opt:.4f} RBV={rbv(T, cond, S, Q, K):.4f}")
