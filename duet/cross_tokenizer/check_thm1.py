"""Numerical check of Theorem 1 (prefix-coupling theorem) and the bottom-up greedy.

For random small instances (target vocabulary T over a 2-letter alphabet, random target
next-token distribution p on T, random draft distribution Q on strings of length L), compare
  (1) the LP optimum of P(str(Y) is a prefix of S) over all couplings of p and Q,
  (2) the antichain formula 1 - max_M sum_{m in M} (Pbar(m) - Qbar(m))_+ ,
  (3) the bottom-up greedy on the token trie,
  (4) SLRS's rate sum_t min(p(t), Qtilde(t)) (Timor et al. 2025, Table 2, with psi = Qtilde).
Also checks that the greedy maximizes expected accepted characters (weights |y|).
Run: python3 check_thm1.py
"""
import itertools
import numpy as np
from scipy.optimize import linprog

rng = np.random.default_rng(0)
ALPHA = "ab"


def all_strings(maxlen):
    out = []
    for n in range(1, maxlen + 1):
        out += ["".join(t) for t in itertools.product(ALPHA, repeat=n)]
    return out


def lp_opt(T, p, S, Q, w):
    # variables pi[y, s]; maximize sum w(y) pi[y,s] over y prefix of s
    ny, ns = len(T), len(S)
    c = np.zeros(ny * ns)
    for i, y in enumerate(T):
        for j, s in enumerate(S):
            if s.startswith(y):
                c[i * ns + j] = -w(y)
    A, b = [], []
    for i in range(ny):
        row = np.zeros(ny * ns); row[i * ns:(i + 1) * ns] = 1; A.append(row); b.append(p[i])
    for j in range(ns):
        row = np.zeros(ny * ns); row[j::ns] = 1; A.append(row); b.append(Q[j])
    r = linprog(c, A_eq=np.array(A), b_eq=np.array(b), bounds=(0, None), method="highs")
    return -r.fun


def lump(T, S, Q):
    # Qtilde(t) = Q(longest token prefix of S is t)
    qt = {t: 0.0 for t in T}
    for s, q in zip(S, Q):
        pref = [t for t in T if s.startswith(t)]
        if pref:
            qt[max(pref, key=len)] += q
    return qt


def parent(T, y):
    anc = [t for t in T if y.startswith(t) and t != y]
    return max(anc, key=len) if anc else None


def greedy(T, p, qt):
    order = sorted(T, key=len, reverse=True)
    pool = {t: qt[t] for t in T}
    a = {}
    for y in order:
        a[y] = min(p[y], pool[y])
        par = parent(T, y)
        if par is not None:
            pool[par] += pool[y] - a[y]
    return a


def antichain_formula(T, p, S, Q):
    Pbar = {m: sum(p[t] for t in T if t.startswith(m)) for m in T}
    Qbar = {m: sum(q for s, q in zip(S, Q) if s.startswith(m)) for m in T}
    best = 0.0
    for r in range(1, len(T) + 1):
        for M in itertools.combinations(T, r):
            if any(x != y and y.startswith(x) for x in M for y in M):
                continue
            best = max(best, sum(max(Pbar[m] - Qbar[m], 0) for m in M))
    return 1 - best


worst = 0.0
gaps = []
for trial in range(300):
    L = 3
    cand = all_strings(3)
    k = rng.integers(3, 8)
    T = sorted(set(list(ALPHA) + list(rng.choice(cand, size=k, replace=False))), key=lambda x: (len(x), x))
    p_vec = rng.dirichlet(np.ones(len(T)) * 0.5)
    p = dict(zip(T, p_vec))
    S = ["".join(t) for t in itertools.product(ALPHA, repeat=L)]
    Q = rng.dirichlet(np.ones(len(S)) * 0.5)
    qt = lump(T, S, Q)
    a = greedy(T, p, qt)
    lp1 = lp_opt(T, p_vec, S, Q, lambda y: 1.0)
    lpc = lp_opt(T, p_vec, S, Q, lambda y: float(len(y)))
    af = antichain_formula(T, p, S, Q)
    g1 = sum(a.values())
    gc = sum(len(y) * a[y] for y in T)
    slrs = sum(min(p[t], qt[t]) for t in T)
    worst = max(worst, abs(lp1 - af), abs(lp1 - g1), abs(lpc - gc))
    assert slrs <= lp1 + 1e-9
    gaps.append(lp1 - slrs)

print("max |LP - formula|, |LP - greedy|, |LP_chars - greedy_chars| over 300 instances:", worst)
print("alpha* - alpha_SLRS: mean %.4f, max %.4f, fraction with gap > 1e-6: %.3f"
      % (np.mean(gaps), np.max(gaps), np.mean(np.array(gaps) > 1e-6)))
