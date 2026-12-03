"""Entropy-regularised Wasserstein barycentre merging (simplified VCI baseline) on problem (d). usage: vci_baseline.py <out.json>"""
import sys, json, numpy as np
from numba import njit, prange
import builders as B

@njit(parallel=True, cache=True)
def vi_matrix(Z):
    K, n = Z.shape; out = np.zeros((K, K))
    for a in prange(K):
        za = Z[a]
        for b in range(K):
            zb = Z[b]
            tab = np.zeros((9, 9))
            for i in range(n): tab[za[i], zb[i]] += 1.0
            ra = tab.sum(1); rb = tab.sum(0); v = 0.0
            for i in range(9):
                for j in range(9):
                    if tab[i, j] > 0:
                        pij = tab[i, j] / n
                        v -= pij * (np.log(tab[i, j] / ra[i]) + np.log(tab[i, j] / rb[j]))
            out[a, b] = v
    return out

def barycentre(ps, Cm, eps, iters=2000, lam=None):
    S = len(ps); lam = np.ones(S) / S if lam is None else lam
    Km = np.exp(-Cm / eps)
    v = [np.ones(len(ps[0])) for _ in range(S)]
    for it in range(iters):
        u = [ps[s] / np.maximum(Km @ v[s], 1e-300) for s in range(S)]
        Ktu = [Km.T @ u[s] for s in range(S)]
        b = np.exp(sum(lam[s] * np.log(np.maximum(Ktu[s], 1e-300)) for s in range(S)))
        v = [b / np.maximum(Ktu[s], 1e-300) for s in range(S)]
    # residual: first marginal violation
    res = max(float(np.abs(u[s] * (Km @ v[s]) - ps[s]).sum()) for s in range(S))
    return b / b.sum(), res

if __name__ == '__main__':
    P = B.build_d(); Z = P['extra']['Z'].astype(np.int64); tg = P['target']; sub = P['sub']; K = P['K']
    Cm = vi_matrix(Z); print('VI matrix', Cm.shape, 'max', Cm.max(), 'sym err', np.abs(Cm - Cm.T).max(), flush=True)
    rng = np.random.default_rng(20261207)
    tv = lambda a, b: 0.5 * float(np.abs(a - b).sum())
    out = dict(K=K, VI_max=float(Cm.max()))
    hp = sub[0] * sub[1]; hp = hp / hp.sum()
    out['TV_exact_subposterior_product_vs_target'] = tv(hp, tg)
    out['TV_subposterior_1_vs_target'] = tv(sub[0], tg); out['TV_subposterior_2_vs_target'] = tv(sub[1], tg)
    for eps in (0.05, 0.2, 1.0):
        b, res = barycentre(sub, Cm, eps)
        row = dict(TV_exact_inputs=tv(b, tg), residual=res, bary_top_mass=float(b.max()), bary_mode_equals_target_mode=bool(b.argmax() == tg.argmax()))
        tvs = []; 
        for rep in range(10):
            hs = [rng.multinomial(1000, s) / 1000.0 for s in sub]
            bb, rr = barycentre(hs, Cm, eps, iters=500)
            tvs.append(tv(bb, tg))
        row['TV_1000_samples_per_shard_mean_of_10'] = float(np.mean(tvs)); row['TV_1000_samples_sd'] = float(np.std(tvs))
        out[f'eps={eps}'] = row; print(eps, row, flush=True)
    # histogram-product with 1000 samples per shard for context
    tvh = []
    for rep in range(50):
        pr = np.prod([rng.multinomial(1000, s) / 1000.0 for s in sub], axis=0)
        tvh.append(1.0 if pr.sum() == 0 else tv(pr / pr.sum(), tg))
    out['TV_histprod_1000_per_shard_mean_of_50'] = float(np.mean(tvh))
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
