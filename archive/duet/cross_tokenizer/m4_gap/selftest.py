"""Self-test of gapcore on toy random LMs (no torch, no downloads).
Brute force: enumerate every draft token path until the decoded string has at
least lmax bytes, giving the exact law of S truncated to lmax bytes; then
  alpha*  by the coupling LP (accept iff target string is a prefix of S),
  SLRS    by sum_t min(p(t), P(v(S) = t)),
  TLI     by its definition,
and compare with gapcore (K = whole target vocab, so tail = 0, prune = 0)."""
import itertools
import numpy as np
from scipy.optimize import linprog
import gapcore as gc

def run(seed):
    rng = np.random.default_rng(seed)
    alpha = b"abc"
    allstr = [bytes(x) for L in (1, 2, 3) for x in itertools.product(alpha, repeat=L)]
    T = list(rng.choice(len(allstr), size=int(rng.integers(3, 10)), replace=False))
    T = sorted({allstr[i] for i in T})
    D = sorted({allstr[i] for i in rng.choice(len(allstr), size=int(rng.integers(3, 9)), replace=False)})
    D = sorted(set(D) | {b"a", b"b", b"c"})       # draft can always emit something
    D_tb = [b""] + D                               # id 0 = EOS-like special
    lmax = max(len(t) for t in T)
    p = rng.dirichlet(np.ones(len(T)) * 0.6)
    pmap = dict(zip(T, p))
    cache = {}
    def draft_next(ids):
        if ids not in cache:
            r = np.random.default_rng(abs(hash((seed,) + ids)) % (2**32))
            v = r.dirichlet(np.ones(len(D_tb)) * 0.5)
            v[0] *= 0.05; v /= v.sum()
            cache[ids] = v
        return cache[ids]
    # brute-force law of S truncated to lmax bytes
    law = {}
    def rec(ids, s, w):
        if len(s) >= lmax:
            law[s[:lmax]] = law.get(s[:lmax], 0) + w; return
        q = draft_next(ids)
        for d, b in enumerate(D_tb):
            if q[d] == 0: continue
            if d == 0:
                law[s] = law.get(s, 0) + w * q[d]   # stopped early
            else:
                rec(ids + (d,), s + b, w * q[d])
    rec((), b"", 1.0)
    S = list(law); qs = np.array([law[s] for s in S])
    # LP over coupling pi(t, s)
    nT, nS = len(T), len(S)
    c = np.array([-(1.0 if S[j].startswith(T[i]) else 0.0) for i in range(nT) for j in range(nS)])
    A = []; bvec = []
    for i in range(nT):
        row = np.zeros(nT * nS); row[i*nS:(i+1)*nS] = 1; A.append(row); bvec.append(p[i])
    for j in range(nS):
        row = np.zeros(nT * nS); row[j::nS] = 1; A.append(row); bvec.append(qs[j])
    lp = linprog(c, A_ub=np.array(A), b_ub=np.array(bvec), bounds=(0, None), method="highs")
    a_star = -lp.fun
    def v(s):
        best = None
        for t in T:
            if s.startswith(t) and (best is None or len(t) > len(best)): best = t
        return best
    Qt = {t: 0.0 for t in T}
    for s, w in law.items():
        if v(s) is not None: Qt[v(s)] += w
    slrs = sum(min(pmap[t], Qt[t]) for t in T)
    tli_b = gc.tli(pmap, draft_next(()), D_tb)
    dv = gc.DraftVocab(D_tb)
    r = gc.measure_context(pmap, draft_next, dv, D_tb, cover=1.01, kmax=10**6, prune=0.0)
    return a_star, slrs, tli_b, r

if __name__ == "__main__":
    worst = 0.0
    gaps = []
    gaps_tli = []
    for seed in range(200):
        a, s, t, r = run(seed)
        err = max(abs(a - r["alphaK"]), abs(s - r["slrsK"]), abs(t - r["tli"]))
        assert r["alphaK_shared"] >= r["tli"] - 1e-12, (seed, r["alphaK_shared"], r["tli"])
        gaps_tli.append(r["alphaK_shared"] - r["tli"])
        worst = max(worst, err)
        gaps.append(a - s)
        assert r["tail"] < 1e-12 and r["cut"] == 0.0, (r["tail"], r["cut"])
    print(f"200 toy instances: max |core - brute force| = {worst:.2e}")
    print(f"alpha*(Q) - SLRS: mean {np.mean(gaps):.3f}, max {np.max(gaps):.3f}")
    print(f"alpha*(Q') - TLI (TLI's restricted drafter): mean {np.mean(gaps_tli):.3f}, max {np.max(gaps_tli):.3f}; TLI <= alpha*(Q') in all 200")
    assert worst < 1e-9
    print("selftest OK")
