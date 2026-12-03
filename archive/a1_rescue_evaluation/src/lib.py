"""B0 samplers. Labels are ints 0..K-1 drawn from an explicit law via its CDF (exact IID oracle)."""
import math
import numpy as np
from numba import njit

@njit(cache=True)
def _seed(s):
    np.random.seed(s)

@njit(cache=True)
def _draw(cdf):
    u = np.random.random()
    i = np.searchsorted(cdf, u, side='right')
    if i >= cdf.shape[0]:
        i = cdf.shape[0] - 1
    return i

@njit(cache=True)
def _combf(c, k):
    if c < k:
        return 0.0
    r = 1.0
    for i in range(k):
        r = r * (c - i) / (i + 1)
    return r

# ---------- first k-fold collision time, sequential (fixed version of first_kfold / mu_k) ----------
@njit(cache=True)
def jk_mean(cdf, k, reps):
    K = cdf.shape[0]
    cnt = np.zeros(K, np.int64)
    touched = np.empty(K * k + 1, np.int64)
    tot = 0.0
    for r in range(reps):
        nt = 0; J = 0
        while True:
            y = _draw(cdf); J += 1
            if cnt[y] == 0:
                touched[nt] = y; nt += 1
            cnt[y] += 1
            if cnt[y] == k:
                break
        for i in range(nt):
            cnt[touched[i]] = 0
        tot += J
    return tot / reps

# ---------- Collision-map CFTP (ICLR'27 Alg. 1), one continuous IID stream, every draw counted ----------
@njit(cache=True)
def _block(cdf, k, cnt, touched):
    nt = 0; J = 0
    while True:
        y = _draw(cdf); J += 1
        if cnt[y] == 0:
            touched[nt] = y; nt += 1
        cnt[y] += 1
        if cnt[y] == k:
            break
    return y, nt, J

@njit(cache=True)
def cftp_costs(cdf, k, reps):
    """Default+exception representation exactly as Alg. 1 (dictionary = arrays with membership flags)."""
    K = cdf.shape[0]
    cnt = np.zeros(K, np.int64)
    touched = np.empty(K + 1, np.int64)
    inD = np.zeros(K, np.bool_); Dval = np.zeros(K, np.int64); Dkeys = np.empty(K, np.int64)
    inD2 = np.zeros(K, np.bool_); D2val = np.zeros(K, np.int64); D2keys = np.empty(K, np.int64)
    out = np.empty(reps, np.float64)
    for r in range(reps):
        y, nt, J = _block(cdf, k, cnt, touched)
        tot = J
        d = y; nD = 0
        for i in range(nt):
            x = touched[i]
            if x != y:
                inD[x] = True; Dval[x] = x; Dkeys[nD] = x; nD += 1
            cnt[x] = 0
        while nD > 0:
            y, nt, J = _block(cdf, k, cnt, touched); tot += J
            d2 = Dval[y] if inD[y] else d
            n2 = 0
            for i in range(nt):
                x = touched[i]
                cnt[x] = 0
                if x == y:
                    continue
                v = Dval[x] if inD[x] else d
                if v != d2:
                    inD2[x] = True; D2val[x] = v; D2keys[n2] = x; n2 += 1
            for i in range(nD):
                inD[Dkeys[i]] = False
            for i in range(n2):
                x = D2keys[i]; inD[x] = True; Dval[x] = D2val[x]; Dkeys[i] = x; inD2[x] = False
            nD = n2; d = d2
        for i in range(nD):
            inD[Dkeys[i]] = False
        out[r] = tot
    return out

# ---------- leave-out batch sampler, dyadic (batch_dyadic of power_head_to_head.py), general monomial ----------
@njit(cache=True)
def batch_costs(cdfs, alphas, reps, n0):
    """cdfs: (m, K) array of CDFs over a common label set. alphas: int array (m,).
    Each round: n_j = alpha_j * n fresh draws per source (n = 1,2,4,...; n0 = starting n);
    pick a uniform tuple, accept w.p. C/D (Claude's rule); cost = all draws of all rounds."""
    m, K = cdfs.shape
    cnt = np.zeros((m, K), np.int64)
    out = np.empty(reps, np.float64)
    touched = np.zeros(K, np.bool_); tl = np.empty(K, np.int64)
    for r in range(reps):
        n = n0; tot = 0
        while True:
            nt = 0
            for j in range(m):
                nj = alphas[j] * n
                tot += nj
                for t in range(nj):
                    y = _draw(cdfs[j])
                    cnt[j, y] += 1
                    if not touched[y]:
                        touched[y] = True; tl[nt] = y; nt += 1
            C = 0.0
            for i in range(nt):
                l = tl[i]; w = 1.0
                for j in range(m):
                    w *= _combf(cnt[j, l], alphas[j])
                C += w
            acc = False
            if C > 0:
                u = np.random.random() * C; pick = -1; s = 0.0
                for i in range(nt):
                    l = tl[i]; w = 1.0
                    for j in range(m):
                        w *= _combf(cnt[j, l], alphas[j])
                    s += w
                    if w > 0:
                        pick = l
                    if u < s and w > 0:
                        break
                l = pick
                wold = 1.0; wnew = 1.0
                for j in range(m):
                    wold *= _combf(cnt[j, l], alphas[j])
                    cnt[j, l] -= alphas[j]
                    wnew *= _combf(cnt[j, l], alphas[j])
                Cp = C - wold + wnew
                g = 1.0   # any label unseen in every source contributes prod binom(alpha,alpha) - 0 = 1
                for i in range(nt):
                    l2 = tl[i]; a = 1.0; b = 1.0
                    for j in range(m):
                        a *= _combf(cnt[j, l2] + alphas[j], alphas[j]); b *= _combf(cnt[j, l2], alphas[j])
                    if a - b > g:
                        g = a - b
                D = Cp + g
                acc = np.random.random() * D < C
            for i in range(nt):
                l = tl[i]; touched[l] = False
                for j in range(m):
                    cnt[j, l] = 0
            if acc:
                break
            n *= 2
        out[r] = tot
    return out

def batch_costs_single(cdf, k, reps):
    # single source alpha=k, first batch n=k draws, then 2k, 4k ... == batch_dyadic (tot, n = 0, k; n *= 2)
    return batch_costs(cdf[None, :].copy(), np.array([k], np.int64), reps, 1)

# ---------- best fixed batch size (ORACLE upper bound: n chosen with knowledge of the law) ----------
@njit(cache=True)
def batch_fixed_acc(cdf, k, n, trials):
    K = cdf.shape[0]
    cnt = np.zeros(K, np.int64); touched = np.zeros(K, np.bool_); tl = np.empty(K, np.int64)
    a = 0
    for r in range(trials):
        nt = 0
        for t in range(n):
            y = _draw(cdf); cnt[y] += 1
            if not touched[y]:
                touched[y] = True; tl[nt] = y; nt += 1
        C = 0.0
        for i in range(nt):
            C += _combf(cnt[tl[i]], k)
        if C > 0:
            u = np.random.random() * C; s = 0.0; pick = -1
            for i in range(nt):
                w = _combf(cnt[tl[i]], k); s += w
                if w > 0: pick = tl[i]
                if u < s and w > 0: break
            cl = cnt[pick]; Cp = C - _combf(cl, k) + _combf(cl - k, k); cnt[pick] -= k
            M = 0
            for i in range(nt):
                if cnt[tl[i]] > M: M = cnt[tl[i]]
            D = Cp + _combf(M + k, k) - _combf(M, k)
            if np.random.random() * D < C: a += 1
        for i in range(nt):
            cnt[tl[i]] = 0; touched[tl[i]] = False
    return a / trials

def rejection_cost(p, k):
    """early-abort rejection, ICLR'27 App C.2: (2 + sum_{j=2}^{k-1} S_j) / S_k"""
    p = np.asarray(p, float)
    S = lambda j: float(np.sum(p ** j))
    return (2 + sum(S(j) for j in range(2, k))) / S(k)

def product_rejection_cost(ps):
    """early-abort rejection for prod_j p_j (alpha=1 each): draw source1, source2, ... abort at first mismatch.
    trial length = 2 + sum_{m=2}^{M-1} P(first m agree); success = sum_l prod_j p_j(l)."""
    ps = [np.asarray(p, float) for p in ps]
    M = len(ps); L = 2.0
    for mm in range(2, M):
        L += float(np.sum(np.prod(ps[:mm], axis=0)))
    return L / float(np.sum(np.prod(ps, axis=0)))

def adaptive(fn, target=0.05, rmin=200, rmax=20000):
    """call fn(reps)->array of costs until SE/mean <= target; returns mean, se, reps, capped"""
    xs = fn(rmin)
    while True:
        m = xs.mean(); se = xs.std(ddof=1) / math.sqrt(len(xs))
        if se / m <= target or len(xs) >= rmax:
            return float(m), float(se), int(len(xs)), bool(se / m > target)
        need = int(min(rmax, max(len(xs) * 2, (xs.std(ddof=1) / (target * m)) ** 2 * 1.1))) - len(xs)
        xs = np.concatenate([xs, fn(max(need, 100))])

@njit(cache=True)
def mv_acc(cdfs, budgets, correct, K, reps):
    """majority vote accuracy: budgets[j] draws from source j, pooled counts, tie broken uniformly."""
    m = cdfs.shape[0]
    cnt = np.zeros(K, np.int64); touched = np.zeros(K, np.bool_); tl = np.empty(K, np.int64)
    win = 0.0
    for r in range(reps):
        nt = 0
        for j in range(m):
            for t in range(budgets[j]):
                y = _draw(cdfs[j]); cnt[y] += 1
                if not touched[y]:
                    touched[y] = True; tl[nt] = y; nt += 1
        if nt > 0:
            best = 0
            for i in range(nt):
                if cnt[tl[i]] > best: best = cnt[tl[i]]
            nb = 0; hasc = False
            for i in range(nt):
                if cnt[tl[i]] == best:
                    nb += 1
                    if tl[i] == correct: hasc = True
            if hasc: win += 1.0 / nb
        for i in range(nt):
            cnt[tl[i]] = 0; touched[tl[i]] = False
    return win / reps
