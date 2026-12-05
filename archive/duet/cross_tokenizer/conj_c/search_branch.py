"""Adversarial search for lexi/OPT on canonical targets, split by branch length
b(T) = max over tokens g and proper prefixes r of g of |greedy(r)|.
b=1 holds e.g. for prefix-closed vocabularies. Usage: search_branch.py seed restarts mode
mode=pc (prefix-closed vocab) or any."""
import sys, numpy as np
sys.path.insert(0, ".."); sys.path.insert(0, "../block_opt")
from lp_block import strings, paths_upto, make_target, solve_lp, rbv, greedy_tok
from explore_ratio import lexi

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

def branch_len(T):
    b = 1
    for g in T:
        for k in range(1, len(g)):
            b = max(b, len(greedy_tok(g[:k], T)))
    return b

def rand_vocab(rng, mode, maxlen):
    allstr = [x for l in range(2, maxlen + 1) for x in strings(l)]
    T = set(["a", "b"]) | set(rng.choice(allstr, size=rng.integers(1, 5), replace=False))
    if mode == "pc":
        T = T | {t[:k] for t in T for k in range(1, len(t))}
    return sorted(T, key=lambda t: (len(t), t))

if __name__ == "__main__":
    seed = int(sys.argv[1]); R = int(sys.argv[2]); mode = sys.argv[3]
    L = int(sys.argv[4]) if len(sys.argv) > 4 else 5; K = int(sys.argv[5]) if len(sys.argv) > 5 else 3
    rng = np.random.default_rng(seed)
    worst = {}
    for restart in range(R):
        T = rand_vocab(rng, mode, min(L, 4))
        b = branch_len(T)
        S = strings(L); paths = paths_upto(T, K, L)
        Q = rng.dirichlet(np.ones(len(S)) * 0.3)
        cond = make_target(T, paths, K, rng, canonical=True, conc=0.3)
        def score(cond, Q):
            opt, _ = solve_lp(T, cond, S, Q, K, paths)
            if opt < 1e-6: return 2.0
            return lexi(T, cond, S, Q, K, paths) / opt
        cur = score(cond, Q)
        for it in range(25):
            c2 = perturb_cond(cond, rng, 0.7)
            x = np.log(Q + 1e-9) + 0.7 * rng.standard_normal(len(Q)); Q2 = np.exp(x - x.max()); Q2 /= Q2.sum()
            sc = score(c2, Q2)
            if sc < cur: cond, Q, cur = c2, Q2, sc
        if cur < worst.get(b, (9,))[0]:
            worst[b] = (cur, T)
            import pickle; pickle.dump((T, cond, S, Q, K, paths, cur), open(f'worst_{mode}_L{L}K{K}_b{b}_s{seed}.pkl', 'wb'))
        print(f"restart {restart}: b={b} lexi/opt={cur:.5f} T={T}", flush=True)
    print("worst by b:", {k: (round(v[0], 5), v[1]) for k, v in sorted(worst.items())})
