"""Ablation 2: p=20 variable selection feasibility (sampler on MCMC pools). usage: p20.py <out.json>"""
import sys, json, math, time, numpy as np
from numba import njit
import a1core as ac

P_ = 20; N_ = 400; S_ = 2
def make_data(seed=20261204):
    rng = np.random.default_rng(seed)
    Sig = 0.5 ** np.abs(np.subtract.outer(np.arange(P_), np.arange(P_)))
    X = rng.multivariate_normal(np.zeros(P_), Sig, size=N_)
    beta = np.zeros(P_); beta[:5] = [0.4, -0.35, 0.3, 0.25, 0.2]
    y = X @ beta + rng.normal(size=N_)
    shards = np.array_split(rng.permutation(N_), S_)
    G = np.empty((S_, P_, P_)); c = np.empty((S_, P_)); yy = np.empty(S_); n = np.empty(S_)
    for s, idx in enumerate(shards):
        Xc = X[idx] - X[idx].mean(0); yc = y[idx] - y[idx].mean()
        G[s] = Xc.T @ Xc; c[s] = Xc.T @ yc; yy[s] = yc @ yc; n[s] = len(idx)
    return G, c, yy, n

@njit(cache=True)
def loglik_shard(mask, G, c, yy, n):
    idx = np.empty(20, np.int64); q = 0
    for j in range(20):
        if (mask >> (19 - j)) & 1:   # variable 0 = MSB
            idx[q] = j; q += 1
    if q == 0:
        R2 = 0.0
    else:
        L = np.zeros((q, q)); b = np.empty(q)
        for i in range(q):
            for j in range(i + 1):
                s = G[idx[i], idx[j]]
                for k in range(j): s -= L[i, k] * L[j, k]
                if i == j: L[i, i] = math.sqrt(s)
                else: L[i, j] = s / L[j, j]
        # solve L z = c_sub ; R2 = |z|^2 / yy
        z = np.empty(q)
        for i in range(q):
            s = c[idx[i]]
            for k in range(i): s -= L[i, k] * z[k]
            z[i] = s / L[i, i]
        R2 = (z @ z) / yy
    g = n
    return (n - 1 - q) / 2 * math.log(1 + g) - (n - 1) / 2 * math.log(1 + g * (1 - R2))

@njit(cache=True)
def logprior(mask):
    q = 0
    for j in range(20): q += (mask >> j) & 1
    return q * math.log(0.3) + (20 - q) * math.log(0.7)

@njit(cache=True)
def logtarget(mask, G, c, yy, n, which):
    """which>=0: sub-posterior of shard `which` (prior^{1/S} L_s); which=-1: product (prior * prod L_s)"""
    if which >= 0:
        return logprior(mask) / 2.0 + loglik_shard(mask, G[which], c[which], yy[which], n[which])
    t = logprior(mask)
    for s in range(G.shape[0]): t += loglik_shard(mask, G[s], c[s], yy[s], n[s])
    return t

@njit(cache=True)
def mh_chain(G, c, yy, n, which, nsteps, thin, burn, seed):
    np.random.seed(seed)
    mask = 0; lt = logtarget(mask, G, c, yy, n, which)
    nout = nsteps // thin; out = np.empty(nout, np.int32); k = 0; acc = 0
    for t in range(-burn, nsteps):
        if np.random.random() < 0.5:
            j = np.random.randint(0, 20); new = mask ^ (1 << j)
        else:
            inc = np.empty(20, np.int64); exc = np.empty(20, np.int64); ni = 0; ne = 0
            for j in range(20):
                if (mask >> j) & 1: inc[ni] = j; ni += 1
                else: exc[ne] = j; ne += 1
            if ni == 0 or ne == 0: continue
            a = inc[np.random.randint(0, ni)]; b = exc[np.random.randint(0, ne)]
            new = mask ^ (1 << a) ^ (1 << b)
        lt2 = logtarget(new, G, c, yy, n, which)
        if math.log(np.random.random()) < lt2 - lt:
            mask = new; lt = lt2; acc += 1
        if t >= 0 and (t + 1) % thin == 0 and k < nout:
            out[k] = mask; k += 1
    return out

def tv_counts(a, b): return 0.5 * float(np.abs(a - b).sum())

if __name__ == '__main__':
    out = {}; t0 = time.time()
    G, c, yy, n = make_data()
    L = 2_000_000
    pools = np.stack([mh_chain(G, c, yy, n, s, L * 10, 10, 200000, 100 + s) for s in range(S_)]).astype(np.int32)
    print('pools done', round(time.time() - t0), flush=True)
    ref = mh_chain(G, c, yy, n, -1, 40_000_000, 20, 400000, 7)
    refb = ((ref[:, None] >> np.arange(19, -1, -1)) & 1).astype(np.int8)
    ref_incl = refb.mean(0); ref_coarse = np.bincount(ref >> 15, minlength=32) / len(ref)
    # split-chain check of reference: first half vs second half
    h = len(ref) // 2
    out['reference'] = dict(len=len(ref), incl=ref_incl.tolist(), top_mass=float(np.bincount(ref).max() / len(ref)), n_distinct=int(len(np.unique(ref))),
                            half_diff_max_incl=float(np.abs(refb[:h].mean(0) - refb[h:].mean(0)).max()),
                            half_diff_coarse_TV=tv_counts(np.bincount(ref[:h] >> 15, minlength=32) / h, np.bincount(ref[h:] >> 15, minlength=32) / (len(ref) - h)))
    out['pool_stats'] = [dict(top_mass=float(np.bincount(pools[s]).max() / L), n_distinct=int(len(np.unique(pools[s]))),
                              coarse_marginal=(np.bincount(pools[s] >> 15, minlength=32) / L).tolist()) for s in range(S_)]
    K = 1 << 20; cmap = (np.arange(K) >> 15).astype(np.int64)
    cd = np.zeros((S_, 1)); streams = np.ascontiguousarray(pools)
    rng = np.random.default_rng(1)
    shuf = np.ascontiguousarray(np.stack([rng.permutation(pools[s]) for s in range(S_)]))
    runs = []
    for tag, stm in (('', streams), ('shuffled_', shuf)):
        runs += [(tag + 'A_full_label', stm, lambda pos, stm=stm: ac.a1_run(1, cd, stm, pos, S_, K, 10 ** 7)),
                 (tag + 'B_coarse_then_paired_exact', stm, lambda pos, stm=stm: ac.coarse_fine_run(1, cd, stm, pos, S_, K, cmap, 32, 10 ** 7, 0)),
                 (tag + 'C_coarse_then_A1_inexact', stm, lambda pos, stm=stm: ac.coarse_fine_run(1, cd, stm, pos, S_, K, cmap, 32, 10 ** 7, 1))]
    for name, _stm, fn in runs:
        ac.seed(11); pos = np.zeros(S_, np.int64); t1 = time.time()
        res = fn(pos)
        if 'A_full' in name: o, cs = res; tot = cs; extra = {}
        else:
            o, cm = res; tot = cm[:, 0]; extra = dict(stage1_per_output=float(cm[:, 1].mean()), stage2_scan_per_output=float(cm[:, 2].mean()), attempts_per_output=float(cm[:, 3].mean()))
        nout = len(o)
        d = dict(n_outputs=int(nout), mean_cost_per_output=float(tot.mean()) if nout else None, pool_consumed=pos.tolist(), seconds=round(time.time() - t1, 1), **extra)
        if nout >= 50:
            ob = ((o[:, None] >> np.arange(19, -1, -1)) & 1).astype(np.int8); incl = ob.mean(0)
            d['max_abs_err_incl'] = float(np.abs(incl - ref_incl).max()); d['err_incl_per_var'] = (incl - ref_incl).round(4).tolist()
            co = np.bincount(o >> 15, minlength=32) / nout; d['coarse_TV'] = tv_counts(co, ref_coarse)
            # noise floor: bootstrap nout draws from reference (thinned by 20 so ~independent-ish)
            fl = [tv_counts(np.bincount(rng.choice(ref >> 15, size=nout), minlength=32) / nout, ref_coarse) for _ in range(50)]
            fi = [np.abs(ref[rng.choice(len(ref), size=nout)][:, None] >> np.arange(19, -1, -1) & 1).mean(0) - ref_incl for _ in range(50)]
            d['coarse_TV_floor_bootstrap'] = float(np.mean(fl)); d['max_abs_err_incl_floor_bootstrap'] = float(np.mean([np.abs(x).max() for x in fi]))
        out[name] = d; print(name, {k: v for k, v in d.items() if k != 'err_incl_per_var'}, flush=True)
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
