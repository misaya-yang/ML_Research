"""Phase 2 samplers (numba). IID-oracle mode (mode=0: draws from CDFs) and stream mode (mode=1: consume pre-generated sample streams in order, no reuse)."""
import numpy as np
from numba import njit

@njit(cache=True)
def seed(s):
    np.random.seed(s)

@njit(cache=True)
def _cdf_draw(cdf):
    u = np.random.random()
    i = np.searchsorted(cdf, u, side='right')
    if i >= cdf.shape[0]:
        i = cdf.shape[0] - 1
    return i

@njit(cache=True)
def _dr(mode, cdfs, streams, pos, j, fmap, fc, cst, ph):
    """one draw from source j (conditioned on fmap[y]==fc by scanning if fc>=0); every scanned draw is billed. returns -1 if stream exhausted"""
    while True:
        if mode == 0:
            y = _cdf_draw(cdfs[j])
        else:
            if pos[j] >= streams.shape[1]:
                return -1
            y = streams[j, pos[j]]; pos[j] += 1
        cst[0] += 1; cst[ph] += 1
        if fc < 0 or fmap[y] == fc:
            return y

@njit(cache=True)
def a1_one(mode, cdfs, streams, pos, S, lmap, Kl, fmap, fc, cst, ph, cnt, touched, tl):
    """One exact A1 output over labels lmap[y] (Kl labels). alphas=1, dyadic n=1,2,4.. Returns label or -1 (exhausted). cnt (S,Kl) int64 zero on entry/exit."""
    n = 1
    while True:
        nt = 0
        for j in range(S):
            for t in range(n):
                y = _dr(mode, cdfs, streams, pos, j, fmap, fc, cst, ph)
                if y < 0:
                    for i in range(nt):
                        l = tl[i]; touched[l] = False
                        for jj in range(S): cnt[jj, l] = 0
                    return -1
                l = lmap[y]
                cnt[j, l] += 1
                if not touched[l]:
                    touched[l] = True; tl[nt] = l; nt += 1
        C = 0.0
        for i in range(nt):
            l = tl[i]; w = 1.0
            for j in range(S): w *= cnt[j, l]
            C += w
        acc = False; out = -1
        if C > 0:
            u = np.random.random() * C; pick = -1; s = 0.0
            for i in range(nt):
                l = tl[i]; w = 1.0
                for j in range(S): w *= cnt[j, l]
                s += w
                if w > 0: pick = l
                if u < s and w > 0: break
            l = pick
            wold = 1.0; wnew = 1.0
            for j in range(S):
                wold *= cnt[j, l]; cnt[j, l] -= 1; wnew *= max(cnt[j, l], 0)
            Cp = C - wold + wnew
            g = 1.0
            for i in range(nt):
                l2 = tl[i]; a = 1.0; b = 1.0
                for j in range(S):
                    a *= cnt[j, l2] + 1; b *= cnt[j, l2]
                if a - b > g: g = a - b
            D = Cp + g
            if np.random.random() * D < C:
                acc = True; out = l
        for i in range(nt):
            l = tl[i]; touched[l] = False
            for j in range(S): cnt[j, l] = 0
        if acc:
            return out
        n *= 2

@njit(cache=True)
def a1_run(mode, cdfs, streams, pos, S, K, nout):
    """direct A1 on the fine label. returns outputs, per-output costs"""
    lmap = np.arange(K); fmap = np.zeros(1, np.int64)
    cnt = np.zeros((S, K), np.int64); touched = np.zeros(K, np.bool_); tl = np.empty(K, np.int64)
    cst = np.zeros(4, np.int64)
    outs = np.empty(nout, np.int64); costs = np.empty(nout, np.float64)
    m = 0
    for r in range(nout):
        before = cst[0]
        o = a1_one(mode, cdfs, streams, pos, S, lmap, K, fmap, -1, cst, 1, cnt, touched, tl)
        if o < 0: break
        outs[m] = o; costs[m] = cst[0] - before; m += 1
    return outs[:m], costs[:m]

@njit(cache=True)
def paired_run(mode, cdfs, streams, pos, S, nout):
    """early-abort paired rejection: draw sources 1..S in order, abort at first mismatch"""
    fmap = np.zeros(1, np.int64); cst = np.zeros(4, np.int64)
    outs = np.empty(nout, np.int64); costs = np.empty(nout, np.float64); m = 0
    for r in range(nout):
        before = cst[0]; done = False; exh = False
        while not done:
            y0 = _dr(mode, cdfs, streams, pos, 0, fmap, -1, cst, 1)
            if y0 < 0: exh = True; break
            ok = True
            for j in range(1, S):
                y = _dr(mode, cdfs, streams, pos, j, fmap, -1, cst, 1)
                if y < 0: exh = True; ok = False; break
                if y != y0: ok = False; break
            if exh: break
            if ok: done = True; outs[m] = y0
        if exh: break
        costs[m] = cst[0] - before; m += 1
    return outs[:m], costs[:m]

@njit(cache=True)
def coarse_fine_run(mode, cdfs, streams, pos, S, K, cmap, Kc, nout, variant):
    """coarse-to-fine. stage 1: exact A1 on coarse label cmap[y]. stage 2: variant 0 = one paired attempt on conditional (scan-filtered) draws,
    accept iff all S draws equal (exact); variant 1 = A1 on conditional sources (NOT exact).
    returns outs, per-output total cost, stage-1 cost, stage-2 scan cost, attempts"""
    ident = np.arange(K); fmap0 = np.zeros(1, np.int64)
    cntc = np.zeros((S, Kc), np.int64); tc = np.zeros(Kc, np.bool_); tlc = np.empty(Kc, np.int64)
    cntf = np.zeros((S, K), np.int64); tf = np.zeros(K, np.bool_); tlf = np.empty(K, np.int64)
    cst = np.zeros(4, np.int64)
    outs = np.empty(nout, np.int64); costs = np.empty((nout, 4), np.float64); m = 0
    for r in range(nout):
        b0 = cst[0]; b1 = cst[1]; b2 = cst[2]; att = 0; exh = False; res = -1
        while res < 0 and not exh:
            att += 1
            c = a1_one(mode, cdfs, streams, pos, S, cmap, Kc, fmap0, -1, cst, 1, cntc, tc, tlc)
            if c < 0: exh = True; break
            if variant == 0:
                y0 = _dr(mode, cdfs, streams, pos, 0, cmap, c, cst, 2)
                if y0 < 0: exh = True; break
                ok = True
                for j in range(1, S):
                    y = _dr(mode, cdfs, streams, pos, j, cmap, c, cst, 2)
                    if y < 0: exh = True; ok = False; break
                    if y != y0: ok = False
                if exh: break
                if ok: res = y0
            else:
                o = a1_one(mode, cdfs, streams, pos, S, ident, K, cmap, c, cst, 2, cntf, tf, tlf)
                if o < 0: exh = True; break
                res = o
        if exh: break
        outs[m] = res; costs[m, 0] = cst[0] - b0; costs[m, 1] = cst[1] - b1; costs[m, 2] = cst[2] - b2; costs[m, 3] = att; m += 1
    return outs[:m], costs[:m]

# ---------------- marked collision-map CFTP (S=2), port of experiments/pro_screen/a1/baselines.py::marked_cftp ----------------
_TEMPLATE = '''
@njit
def {name}(cdfs, a, b, ctr):
    K = cdfs.shape[1]
    marks = np.full(K, -1, np.int8); mlist = np.empty(K + 2, np.int64)
    seen = np.zeros(K, np.bool_); slist = np.empty(K + 2, np.int64)
    inE = np.zeros(K, np.bool_); Ev = np.zeros(K, np.int64); Ek = np.empty(K + 2, np.int64)
    Nv = np.zeros(K, np.int64); Nk = np.empty(K + 2, np.int64)
    while True:
        nm = 0; excnone = True; nE = 0; default = -1
        while True:
            ns = 0
            while True:
                src = 0 if np.random.random() < 0.5 else 1
                {draw}
                prior = marks[label]
                if prior == -1:
                    marks[label] = src; mlist[nm] = label; nm += 1
                elif prior < 2:
                    marks[label] = 2 + (1 if prior != src else 0)
                if seen[label]:
                    break
                seen[label] = True; slist[ns] = label; ns += 1
            winner = label
            seen[winner] = False
            # remove winner from slist
            for i in range(ns):
                if slist[i] == winner:
                    slist[i] = slist[ns - 1]; ns -= 1; break
            if excnone:
                default = winner
                for i in range(nE):
                    inE[Ek[i]] = False
                nE = 0
                for i in range(ns):
                    x = slist[i]; inE[x] = True; Ev[x] = x; Ek[nE] = x; nE += 1
                excnone = False
            else:
                nd = Ev[winner] if inE[winner] else default
                nn = 0
                for i in range(ns):
                    x = slist[i]; v = Ev[x] if inE[x] else default
                    if v != nd:
                        Nv[x] = v; Nk[nn] = x; nn += 1
                for i in range(nE):
                    inE[Ek[i]] = False
                nE = 0
                for i in range(nn):
                    x = Nk[i]; inE[x] = True; Ev[x] = Nv[x]; Ek[nE] = x; nE += 1
                default = nd
            for i in range(ns):
                seen[slist[i]] = False
            if nE == 0:
                break
        res = default
        ok = marks[res] == 3
        for i in range(nm):
            marks[mlist[i]] = -1
        if ok:
            for i in range(nE):
                inE[Ek[i]] = False
            return res
'''
exec(_TEMPLATE.format(name='cftp2_flat', draw="label = _cdf_draw(cdfs[a + src]); ctr[0] += 1"), globals())
exec(_TEMPLATE.format(name='cftp2_nested', draw="label = cftp2_flat(cdfs, 2 * src, 2 * src + 1, ctr)"), globals())

@njit(cache=True)
def cftp_run(cdfs, S, nout):
    """S=2: marked CFTP. S=4: nested (pi1*pi2) x (pi3*pi4). returns outs, costs"""
    outs = np.empty(nout, np.int64); costs = np.empty(nout, np.float64); ctr = np.zeros(1, np.int64)
    for r in range(nout):
        before = ctr[0]
        if S == 2:
            outs[r] = cftp2_flat(cdfs, 0, 1, ctr)
        else:
            outs[r] = cftp2_nested(cdfs, 0, 1, ctr)
        costs[r] = ctr[0] - before
    return outs, costs

def cdfs_of(sub):
    c = np.cumsum(np.asarray(sub), axis=1); c[:, -1] = 1.0; return np.ascontiguousarray(c)

def rejection_closed(sub):
    """early-abort paired rejection cost: (2 + sum_{m=2}^{S-1} P(first m agree)) / P(all agree)"""
    ps = [np.asarray(p, float) for p in sub]; S = len(ps); L = 2.0
    for mm in range(2, S): L += float(np.sum(np.prod(ps[:mm], axis=0)))
    return L / float(np.sum(np.prod(ps, axis=0)))

@njit(cache=True)
def ir_run(cdf1, w, N, nout):
    """importance resampling (self-normalised, NOT exact): N proposals from source 1, weights w (= prod_{s>=2} pi_s), resample one."""
    K = cdf1.shape[0]; outs = np.empty(nout, np.int64)
    ys = np.empty(N, np.int64); ws = np.empty(N)
    for r in range(nout):
        tot = 0.0
        for i in range(N):
            y = _cdf_draw(cdf1); ys[i] = y; ws[i] = w[y]; tot += ws[i]
        u = np.random.random() * tot; s = 0.0; pick = ys[N - 1]
        for i in range(N):
            s += ws[i]
            if u < s: pick = ys[i]; break
        outs[r] = pick
    return outs
