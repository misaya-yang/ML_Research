"""Phase 2: approximations (hist product, consensus-style) at equal budget + PMC vs A1 averaging. usage: run_approx.py <cost_results.json> <out.json> [problem names...]"""
import sys, json, time, numpy as np
import a1core as ac, builders as B
costs = {(r['name'], r['S']): r for r in json.load(open(sys.argv[1]))}
OUT = sys.argv[2]; only = sys.argv[3:]
rng = np.random.default_rng(20261206)
def tv(a, b): return 0.5 * float(np.abs(a - b).sum())

def hist_prod_tv(P, Bs, reps):
    sub = P['sub']; tg = P['target']; out = []; empty = 0
    for _ in range(reps):
        prod = np.ones(P['K'])
        for s in sub: prod = prod * (rng.multinomial(Bs, s) / Bs)
        if prod.sum() <= 0: out.append(1.0); empty += 1
        else: out.append(tv(prod / prod.sum(), tg))
    return float(np.mean(out)), empty / reps

def consensus_tv(P, Bs, reps, cap):
    """discrete analogue of Consensus MC: inverse-variance (per coordinate) weighted average of paired draws, mapped to nearest valid state."""
    kind = P['extra']['kind']; E = P['emb']; sub = P['sub']; tg = P['target']; K = P['K']
    Be = int(min(Bs, cap)); out = []
    if kind == 'partition':
        m = P['extra']['m']; iu = np.triu_indices(m, 1); Eu = E.reshape(K, m, m)[:, iu[0], iu[1]]; Eu2 = (Eu ** 2).sum(1)
    for _ in range(reps):
        idx = [rng.choice(K, size=Be, p=s) for s in sub]
        X = [(E if kind != 'partition' else Eu)[i] for i in idx]
        v = [np.maximum(x.var(0), 1e-6) for x in X]; w = [1.0 / vv for vv in v]; ws = sum(w)
        comb = sum(wi / ws * x for wi, x in zip(w, X))
        if kind == 'binary':
            bits = (comb >= 0.5).astype(np.int64); st = bits @ (2 ** np.arange(bits.shape[1] - 1, -1, -1))
        elif kind == 'grid':
            th = E[:, 0]; st = np.clip(np.rint((comb[:, 0] - th[0]) / (th[1] - th[0])).astype(np.int64), 0, K - 1)
        else:
            uq, inv = np.unique(np.round(comb, 6), axis=0, return_inverse=True); inv = inv.ravel()
            nn = np.empty(len(uq), np.int64)
            for a in range(0, len(uq), 2000):
                d = Eu2[None, :] - 2 * uq[a:a + 2000] @ Eu.T
                nn[a:a + 2000] = d.argmin(1)
            st = nn[inv]
        out.append(tv(np.bincount(st, minlength=K) / Be, tg))
    return float(np.mean(out)), Be < Bs, Be

def pmc_estimates(P, T, reps, a1_cost, cd, deg2):
    """returns dict func -> (list of PMC deg1 estimates, deg2 estimates, A1 average estimates)"""
    S = 2; K = P['K']; sub = P['sub']; E = P['emb']; kind = P['extra']['kind']; names = list(P['funcs']); hC = P['hC']
    Bs = int(T // 2)
    if kind == 'partition':
        m = P['extra']['m']; iu = np.triu_indices(m, 1); Dcols = (iu[0] * m + iu[1])
    res = {f: dict(p1=[], p2=[], a1=[]) for f in names}; na = 0
    dummy = np.zeros((S, 1), np.int32); pos = np.zeros(S, np.int64)
    for r in range(reps):
        # PMC
        i1 = rng.choice(K, size=Bs, p=sub[0]); i2 = rng.choice(K, size=Bs, p=sub[1])
        XtX1 = None
        accs = {}
        chunks = range(0, Bs, 100000)
        for a in chunks:
            j1 = i1[a:a + 100000]; j2 = i2[a:a + 100000]
            C = (E[j1] + E[j2]) / 2; Dv = E[j2] - E[j1]
            if kind == 'partition': Dv = Dv[:, Dcols]
            F1 = np.concatenate([np.ones((len(C), 1)), Dv], 1)
            F2 = np.concatenate([F1, Dv ** 2], 1) if deg2 else None
            for f in names:
                h = hC[f](C)
                for key, F in (('p1', F1), ('p2', F2)):
                    if F is None: continue
                    if (f, key) not in accs: accs[(f, key)] = [np.zeros((F.shape[1], F.shape[1])), np.zeros(F.shape[1])]
                    accs[(f, key)][0] += F.T @ F; accs[(f, key)][1] += F.T @ h
        for (f, key), (A, b) in accs.items():
            beta = np.linalg.lstsq(A + 1e-9 * np.eye(len(A)) * np.trace(A) / len(A), b, rcond=None)[0]
            res[f][key].append(float(beta[0]))
        # A1 averaging within budget
        nout = int(2 * T / a1_cost) + 20
        o, c = ac.a1_run(0, cd, dummy, pos, S, K, nout)
        n = int(np.searchsorted(np.cumsum(c), T, side='right'))
        for f in names:
            res[f]['a1'].append(float(P['funcs'][f][o[:n]].mean()) if n > 0 else None)
        if n == 0: na += 1
    return res, na

if __name__ == '__main__':
    results = []
    t0 = time.time()
    for f, kw, cap in ((B.build_a, dict(S=2), 1000000), (B.build_b, dict(S=2), 50000), (B.build_c, dict(S=2), 1000000), (B.build_d, {}, 50000)):
        P = f(**kw)
        if only and P['name'] not in only: continue
        cr = costs[(P['name'], 2)]; c1 = cr['A1']['mean']; cd = ac.cdfs_of(P['sub']); ac.seed(5)
        R = dict(name=P['name'], A1_cost=c1, gate_budget_per_shard=None, approx={}, pmc={})
        for n_out in (10, 100, 1000, 10000):
            Bs = int(np.ceil(n_out * c1 / 2))
            h, emp = hist_prod_tv(P, Bs, 50)
            cs, capped, Be = consensus_tv(P, Bs, 20 if P['extra']['kind'] == 'partition' else 50, cap)
            floor_c = float(np.mean([tv(np.bincount(rng.choice(P['K'], size=Be, p=P['target']), minlength=P['K']) / Be, P['target']) for _ in range(5)]))
            R['approx'][str(n_out)] = dict(budget_per_shard=Bs, hist_prod_TV=h, hist_prod_empty_frac=emp, consensus_TV=cs, consensus_Beff=Be, consensus_capped=capped, consensus_noise_floor_at_Beff=floor_c)
            print(P['name'], 'n_out', n_out, R['approx'][str(n_out)], round(time.time() - t0), flush=True)
        names = list(P['funcs']); truth = {f: float(P['target'] @ P['funcs'][f]) for f in names}
        for T in (1000, 10000, 100000, 1000000):
            reps = 100 if T == 1000000 else 200
            if T == 1000000 and P['extra']['kind'] == 'partition': reps = 40
            res, na = pmc_estimates(P, T, reps, c1, cd, deg2=(P['extra']['kind'] != 'partition' or True))
            row = {}
            for f in names:
                r = {}
                for key in ('p1', 'p2', 'a1'):
                    v = np.array([x for x in res[f][key] if x is not None])
                    r[key] = dict(rmse=float(np.sqrt(np.mean((v - truth[f]) ** 2))) if len(v) else None, n=int(len(v)))
                row[f] = r
            R['pmc'][str(T)] = dict(truth=truth, no_A1_output_frac=na / reps, funcs=row)
            print(P['name'], 'T', T, {f: (round(row[f]['p1']['rmse'], 5), round(row[f]['p2']['rmse'], 5), None if row[f]['a1']['rmse'] is None else round(row[f]['a1']['rmse'], 5)) for f in names}, 'na', na, round(time.time() - t0), flush=True)
        results.append(R); json.dump(results, open(OUT, 'w'), indent=1, default=float)
