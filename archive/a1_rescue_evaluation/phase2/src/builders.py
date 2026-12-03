"""Phase 2 problem builders. Each returns dict(name, S, sub=[pi_1..pi_S] (K,), emb (K,d) numeric embedding, funcs {name: h(theta)->float over K states}, extra)."""
import itertools, math
import numpy as np
from scipy.special import gammaln, logsumexp

def _norm(lw):
    lw = lw - lw.max(); w = np.exp(lw); return w / w.sum()

# ---------- (a) variable selection ----------
def build_a(p=12, N=240, S=2, seed=20261202, g_mode='shard'):
    rng = np.random.default_rng(seed)
    Sig = 0.5 ** np.abs(np.subtract.outer(np.arange(p), np.arange(p)))
    X = rng.multivariate_normal(np.zeros(p), Sig, size=N)
    beta = np.zeros(p); beta[:4] = [0.4, -0.35, 0.3, 0.25]
    y = X @ beta + rng.normal(size=N)
    perm = rng.permutation(N); shards = np.array_split(perm, S)
    states = np.array(list(itertools.product([0, 1], repeat=p)), dtype=np.int8)  # K x p, state index = binary of gamma (first var = MSB)
    K = len(states); q = states.sum(1)
    def loglik(Xs, ys, g):
        n = len(ys); Xc = Xs - Xs.mean(0); yc = ys - ys.mean()
        G = Xc.T @ Xc; c = Xc.T @ yc; yy = yc @ yc
        out = np.empty(K)
        for i in range(K):
            idx = np.nonzero(states[i])[0]
            if len(idx) == 0: R2 = 0.0
            else:
                Gi = G[np.ix_(idx, idx)]; R2 = float(c[idx] @ np.linalg.solve(Gi, c[idx]) / yy)
            out[i] = (n - 1 - len(idx)) / 2 * math.log(1 + g) - (n - 1) / 2 * math.log(1 + g * (1 - R2))
        return out
    logprior = q * math.log(0.3) + (p - q) * math.log(0.7)
    lls = [loglik(X[s], y[s], len(s)) for s in shards]
    sub_lw = [logprior / S + ll for ll in lls]
    sub = [_norm(lw) for lw in sub_lw]
    full_lw = logprior + sum(lls)
    target = _norm(full_lw)
    # true full-data posterior (common beta, g=N)
    true_full = _norm(logprior + loglik(X, y, N))
    emb = states.astype(float)
    funcs = {'P(g1=1)': states[:, 0].astype(float), 'P(g5=1)': states[:, 4].astype(float), 'P(|g|=4)': (q == 4).astype(float), 'P(g1=g2=1)': (states[:, 0] * states[:, 1]).astype(float)}
    hC = {'P(g1=1)': lambda C: C[:, 0], 'P(g5=1)': lambda C: C[:, 4], 'P(|g|=4)': lambda C: (np.abs(C.sum(1) - 4) < 1e-9).astype(float), 'P(g1=g2=1)': lambda C: C[:, 0] * C[:, 1]}
    return dict(name='a_varsel_p12', S=S, K=K, sub=sub, target=target, emb=emb, funcs=funcs, hC=hC, loglik_sub=sub_lw, extra=dict(tv_product_vs_true_full=0.5 * float(np.abs(target - true_full).sum()), kind='binary'))

# ---------- partitions ----------
def set_partitions(n):
    """all restricted growth strings of length n"""
    out = []
    def rec(a, m):
        if len(a) == n: out.append(tuple(a)); return
        for v in range(m + 2):
            rec(a + [v], max(m, v))
    rec([0], 0)
    return np.array(out, dtype=np.int8)

def _coassoc(Z):
    n = Z.shape[1]
    return (Z[:, :, None] == Z[:, None, :]).astype(float)  # K x n x n

def _log_crp(Z, alpha=1.0):
    K = Z.max(1) + 1
    lp = np.zeros(len(Z))
    for i, z in enumerate(Z):
        cnt = np.bincount(z)
        lp[i] = len(cnt) * math.log(alpha) + gammaln(cnt).sum()
    return lp

def _log_block_marg(n_b, sx, sxx, tau2=4.0):
    return -0.5 * n_b * math.log(2 * math.pi) - 0.5 * math.log(1 + n_b * tau2) - 0.5 * (sxx - tau2 * sx ** 2 / (1 + n_b * tau2))

def _partition_funcs(Z, n):
    K = Z.max(1) + 1
    A = _coassoc(Z)
    funcs = {'P(K=3)': (K == 3).astype(float), 'P(0~1)': A[:, 0, 1], 'P(0~4)': A[:, 0, 4], 'E[K]': K.astype(float)}
    def hK(C):  # sum_i 1/(sum_j C_ij)
        return (1.0 / C.sum(2)).sum(1)
    hC = {'P(K=3)': lambda C: (np.abs(hK(C.reshape(len(C), n, n)) - 3) < 1e-6).astype(float), 'P(0~1)': lambda C: C[:, 0 * n + 1], 'P(0~4)': lambda C: C[:, 0 * n + 4], 'E[K]': lambda C: hK(C.reshape(len(C), n, n))}
    return funcs, hC, A.reshape(len(Z), -1)

# ---------- (b) mixture partition, horizontal shards of observations ----------
def build_b(m=9, S=2, nobs=4, seed=20261203):
    rng = np.random.default_rng(seed)
    Z = set_partitions(m); Kst = len(Z)
    true = np.array([0, 0, 0, 1, 1, 1, 2, 2, 2]); means = np.array([-1.5, 0.0, 1.5])
    data = [means[true][:, None] + rng.normal(size=(m, nobs)) for _ in range(S)]  # shard s: m x nobs
    lp = _log_crp(Z)
    sub_lw = []
    for s in range(S):
        sx = data[s].sum(1); sxx = (data[s] ** 2).sum(1)
        ll = np.zeros(Kst)
        for i, z in enumerate(Z):
            for b in range(z.max() + 1):
                mem = z == b
                ll[i] += _log_block_marg(mem.sum() * nobs, sx[mem].sum(), sxx[mem].sum())
        sub_lw.append(lp / S + ll)
    sub = [_norm(l) for l in sub_lw]
    target = _norm(sum(sub_lw))
    funcs, hC, emb = _partition_funcs(Z, m)
    return dict(name='b_mixture_partition_m9', S=S, K=Kst, sub=sub, target=target, emb=emb, funcs=funcs, hC=hC, loglik_sub=sub_lw,
                coarse=(Z.max(1) + 1).astype(np.int64) - 1, extra=dict(kind='partition', m=m, Z=Z))

# ---------- (d) VCI-style vertical shards ----------
def build_d(n=8, d=6, seed=20261205):
    rng = np.random.default_rng(seed)
    Z = set_partitions(n); Kst = len(Z)
    true = np.array([0, 0, 0, 1, 1, 1, 2, 2]); S = 2
    fm = np.array([[-1.5, 1.5, 1.5]] * 3 + [[-1.5, -1.5, 1.5]] * 3)  # d x 3
    Xd = np.stack([fm[f][true] + rng.normal(size=n) for f in range(d)], 1)  # n x d
    lp = _log_crp(Z)
    feat_ll = np.zeros((d, Kst))
    for f in range(d):
        x = Xd[:, f]
        for i, z in enumerate(Z):
            for b in range(z.max() + 1):
                mem = z == b
                feat_ll[f, i] += _log_block_marg(mem.sum(), x[mem].sum(), (x[mem] ** 2).sum())
    sub_lw = [lp / S + feat_ll[:3].sum(0), lp / S + feat_ll[3:].sum(0)]
    sub = [_norm(l) for l in sub_lw]
    target = _norm(lp + feat_ll.sum(0))
    assert np.allclose(target, _norm(sum(sub_lw)))
    funcs, hC, emb = _partition_funcs(Z, n)
    return dict(name='d_vci_partition_n8', S=S, K=Kst, sub=sub, target=target, emb=emb, funcs=funcs, hC=hC, loglik_sub=sub_lw,
                coarse=(Z.max(1) + 1).astype(np.int64) - 1, extra=dict(kind='partition', m=n, Z=Z))

# ---------- (c) conflicting shards ----------
def build_c(S=2, sigma=0.2, delta=0.8):
    th = np.linspace(-2, 2, 401); ms = np.linspace(-delta / 2, delta / 2, S)
    sub_lw = [-(th - m) ** 2 / (2 * sigma ** 2) for m in ms]
    sub = [_norm(l) for l in sub_lw]; target = _norm(sum(sub_lw))
    funcs = {'E[theta]': th, 'P(theta>0)': (th > 0).astype(float), 'E[theta^2]': th ** 2}
    hC = {'E[theta]': lambda C: C[:, 0], 'P(theta>0)': lambda C: (C[:, 0] > 1e-12).astype(float), 'E[theta^2]': lambda C: C[:, 0] ** 2}
    return dict(name='c_conflict_grid', S=S, K=401, sub=sub, target=target, emb=th[:, None], funcs=funcs, hC=hC, loglik_sub=sub_lw, extra=dict(kind='grid'))

def overlap(prob):
    return float(np.sum(np.prod(prob['sub'], axis=0)))

if __name__ == '__main__':
    for f in (build_a, build_b, build_c, build_d):
        P = f()
        print(P['name'], P['K'], 'overlap Z', overlap(P), 'top mass target', P['target'].max(), 'sub top', [float(s.max()) for s in P['sub']], P['extra'].get('tv_product_vs_true_full'))
        for k, h in P['funcs'].items(): print('  ', k, float(P['target'] @ h))
