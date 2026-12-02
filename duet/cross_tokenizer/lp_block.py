import itertools, numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix

ALPHA = "ab"

def strings(L):
    return ["".join(t) for t in itertools.product(ALPHA, repeat=L)]

def paths_upto(T, K, maxlen):
    out = {0: [()]}
    for i in range(1, K + 1):
        out[i] = [y + (t,) for y in out[i - 1] for t in T if len("".join(y)) + len(t) <= maxlen]
    return out

def make_target(T, paths, K, rng, canonical=False, conc=0.5):
    # p_cond[y_prefix] = dict token -> prob
    cond = {}
    for i in range(K):
        for y in paths[i]:
            toks = list(T)
            if canonical:
                toks = [t for t in T if is_canonical(y + (t,), T)]
            w = rng.dirichlet(np.ones(len(toks)) * conc)
            cond[y] = dict(zip(toks, w))
    return cond

def greedy_tok(s, T):
    out = []
    while s:
        pref = [t for t in T if s.startswith(t)]
        if not pref:
            return out
        t = max(pref, key=len); out.append(t); s = s[len(t):]
    return out

def is_canonical(y, T):
    return tuple(greedy_tok("".join(y), T)) == tuple(y)

def pc(cond, y):
    return cond.get(y[:-1], {}).get(y[-1], 0.0)

def solve_lp(T, cond, S, Q, K, paths):
    var = {}
    for i in range(1, K + 1):
        for y in paths[i]:
            st = "".join(y)
            for j, s in enumerate(S):
                if s.startswith(st):
                    var[(i, y, j)] = len(var)
    n = len(var)
    rows = []; rhs = []
    A = lil_matrix((0, n))
    R = []
    def addrow(coefs, b):
        R.append((coefs, b))
    # supply
    for j in range(len(S)):
        coefs = {var[(1, y, j)]: 1.0 for y in paths[1] if (1, y, j) in var}
        if coefs: addrow(coefs, Q[j])
    # nesting
    for i in range(1, K):
        for y in paths[i]:
            for j in range(len(S)):
                if (i, y, j) not in var: continue
                coefs = {var[(i + 1, y + (t,), j)]: 1.0 for t in T if (i + 1, y + (t,), j) in var}
                if coefs:
                    coefs[var[(i, y, j)]] = -1.0
                    addrow(coefs, 0.0)
    # validity
    for i in range(1, K + 1):
        for y in paths[i]:
            coefs = {}
            for j in range(len(S)):
                if (i, y, j) in var: coefs[var[(i, y, j)]] = coefs.get(var[(i, y, j)], 0) + 1.0
            if not coefs: continue
            pr = pc(cond, y)
            if i == 1:
                addrow(coefs, pr)
            else:
                for j in range(len(S)):
                    if (i - 1, y[:-1], j) in var:
                        k = var[(i - 1, y[:-1], j)]; coefs[k] = coefs.get(k, 0) - pr
                addrow(coefs, 0.0)
    A = lil_matrix((len(R), n))
    b = np.zeros(len(R))
    for r, (coefs, bb) in enumerate(R):
        for k, v in coefs.items(): A[r, k] = v
        b[r] = bb
    c = -np.ones(n)
    res = linprog(c, A_ub=A.tocsr(), b_ub=b, bounds=(0, None), method="highs")
    per_level = [0.0] * (K + 1)
    for (i, y, j), k in var.items(): per_level[i] += res.x[k]
    return -res.fun, per_level[1:]

def alpha_k_star(T, cond, S, Q, k, paths):
    # max coupling P(str(Y_{1:k}) prefix of S): LP over (string w, s)
    pw = {}
    for y in paths[k]:
        pr = 1.0
        for i in range(1, k + 1): pr *= pc(cond, y[:i])
        if pr > 0: pw["".join(y)] = pw.get("".join(y), 0) + pr
    # note: paths with total string longer than maxlen dropped -> treat missing mass as unmatched
    W = list(pw)
    n = len(W) * len(S)
    c = np.zeros(n)
    for a, w in enumerate(W):
        for j, s in enumerate(S):
            if s.startswith(w): c[a * len(S) + j] = -1
    Aub = []; bub = []
    for a in range(len(W)):
        row = np.zeros(n); row[a * len(S):(a + 1) * len(S)] = 1; Aub.append(row); bub.append(pw[W[a]])
    for j in range(len(S)):
        row = np.zeros(n); row[j::len(S)] = 1; Aub.append(row); bub.append(Q[j])
    r = linprog(c, A_ub=np.array(Aub), b_ub=np.array(bub), bounds=(0, None), method="highs")
    return -r.fun

def rbv(T, cond, S, Q, K):
    # retokenize draft greedily, then Sun block verification on target-token sequences
    qz = {}
    for s, q in zip(S, Q):
        z = tuple(greedy_tok(s, T))[:K]
        for i in range(1, len(z) + 1):
            qz[z[:i]] = qz.get(z[:i], 0) + q
    m = {(): 1.0}
    tot = 0.0
    for i in range(1, K + 1):
        for z, qq in list(qz.items()):
            if len(z) != i: continue
            m[z] = min(qq, m.get(z[:-1], 0) * pc(cond, z))
            tot += m[z]
    return tot
