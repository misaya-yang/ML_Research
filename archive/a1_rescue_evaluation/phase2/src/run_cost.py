"""Phase 2 cost + exactness + cross-evaluation baseline. usage: run_cost.py <out.json>"""
import sys, os, json, time, numpy as np
import a1core as ac, builders as B
OUT = sys.argv[1]
def tv_emp(outs, truth):
    h = np.bincount(outs, minlength=len(truth)) / len(outs); return 0.5 * np.abs(h - truth).sum()
def floor(truth, N, reps=10, seed=1):
    rng = np.random.default_rng(seed); return float(np.mean([tv_emp(rng.choice(len(truth), size=N, p=truth), truth) for _ in range(reps)]))
def adaptive(fn, target=0.05, rmin=500, rmax=200000, chunk=1000):
    xs = fn(rmin)
    while True:
        m = xs.mean(); se = xs.std(ddof=1) / np.sqrt(len(xs))
        if se / m <= target or len(xs) >= rmax: return float(m), float(se), int(len(xs)), bool(se / m > target)
        xs = np.concatenate([xs, fn(min(max(chunk, len(xs)), rmax - len(xs)))])
def run(P, nex=20000, seed0=11):
    S = P['S']; K = P['K']; sub = P['sub']; truth = P['target']; cd = ac.cdfs_of(sub)
    dummy = np.zeros((S, 1), np.int32); pos = np.zeros(S, np.int64)
    res = dict(name=P['name'], S=S, K=K, overlap_Z=float(np.sum(np.prod(sub, axis=0))), target_top_mass=float(truth.max()), extra={k: v for k, v in P['extra'].items() if k in ('tv_product_vs_true_full',)})
    ac.seed(seed0)
    a1 = adaptive(lambda r: ac.a1_run(0, cd, dummy, pos, S, K, r)[1]); res['A1'] = dict(zip(('mean', 'se', 'reps', 'capped'), a1))
    rej = ac.rejection_closed(sub); res['rejection_closed'] = rej
    RM = int(os.environ.get('CFTP_RMAX', 20000)); cf = adaptive(lambda r: ac.cftp_run(cd, S, r)[1], rmin=min(300, RM), rmax=RM, chunk=500); res['CFTP'] = dict(zip(('mean', 'se', 'reps', 'capped'), cf))
    base = min(rej, cf[0]); res['cheapest_exact_baseline'] = base; res['ratio_A1_over_cheapest'] = a1[0] / base
    # exactness
    o, c = ac.a1_run(0, cd, dummy, pos, S, K, nex); res['exact_A1'] = dict(N=len(o), TV=tv_emp(o, truth), floor=floor(truth, len(o)))
    o, c = ac.cftp_run(cd, S, min(nex, 5000)); res['exact_CFTP'] = dict(N=len(o), TV=tv_emp(o, truth), floor=floor(truth, len(o)))
    n = int(min(5000, max(500, 2e6 / max(rej, 1)))); o, c = ac.paired_run(0, cd, dummy, pos, S, n); res['paired_sim'] = dict(N=len(o), mean_cost=float(c.mean()), TV=tv_emp(o, truth), floor=floor(truth, len(o)))
    # cross-evaluation baseline (rejection with known bound)
    w = np.prod(sub[1:], axis=0); a = float(np.sum(sub[0] * w) / w.max())
    res['cross_eval'] = dict(accept_prob=a, sample_cost=1 / a, score_cost_units=(S - 1) / a,
                             total_cost={str(rho): (1 / a) * (1 + (S - 1) * rho) for rho in (1, 10, 100)},
                             A1_over_cross={str(rho): a1[0] / ((1 / a) * (1 + (S - 1) * rho)) for rho in (1, 10, 100)},
                             breakeven_rho=(a1[0] * a - 1) / (S - 1))
    if S == 2:
        ac.seed(seed0 + 1); oi = ac.ir_run(cd[0], w.copy(), 1000, 100000); res['IR_N1000'] = dict(N=len(oi), TV=tv_emp(oi, truth), floor=floor(truth, len(oi)))
    # coarse-to-fine
    if 'coarse' in P and S == 2:
        cm = P['coarse'].astype(np.int64); Kc = int(cm.max()) + 1
        qs = [np.bincount(cm, weights=s, minlength=Kc) for s in sub]
        res['coarse_levels'] = dict(Kc=Kc, coarse_overlap=float(np.sum(qs[0] * qs[1])), coarse_A1_cost_only=None)
        # coarse-level A1 cost on coarse labels alone
        cdc = ac.cdfs_of(np.array(qs)); dc = np.zeros((S, 1), np.int32)
        res['coarse_levels']['coarse_A1_cost_only'] = float(ac.a1_run(0, cdc, dc, pos, S, Kc, 5000)[1].mean())
        for variant, nm in ((0, 'exact_paired_stage2'), (1, 'A1_stage2_inexact')):
            ac.seed(seed0 + 2 + variant)
            nn = 20000
            o, cs = ac.coarse_fine_run(0, cd, dummy, pos, S, K, cm, Kc, nn, variant)
            res['coarse_levels'][nm] = dict(N=len(o), total_cost=float(cs[:, 0].mean()), total_se=float(cs[:, 0].std() / np.sqrt(len(o))), stage1_draws=float(cs[:, 1].mean()), stage2_scan=float(cs[:, 2].mean()),
                                            attempts=float(cs[:, 3].mean()), TV=tv_emp(o, truth), floor=floor(truth, len(o)),
                                            ratio_vs_cheapest=float(cs[:, 0].mean() / base), ratio_vs_directA1=float(cs[:, 0].mean() / a1[0]))
    return res
if __name__ == '__main__':
    out = []
    t0 = time.time()
    plan = ((B.build_a, dict(S=2)), (B.build_b, dict(S=2)), (B.build_c, dict(S=2)), (B.build_d, {}),
                  (B.build_a, dict(S=4)), (B.build_b, dict(S=4)), (B.build_c, dict(S=4)))
    if os.environ.get('ONLY'): plan = tuple(plan[int(i)] for i in os.environ['ONLY'].split(','))
    for f, kw in plan:
        P = f(**kw); r = run(P); out.append(r)
        print(P['name'], 'S', P['S'], 'Z', round(r['overlap_Z'], 6), 'A1', round(r['A1']['mean'], 1), 'rej', round(r['rejection_closed'], 1), 'CFTP', round(r['CFTP']['mean'], 1),
              'ratio', round(r['ratio_A1_over_cheapest'], 3), 'TV A1', round(r['exact_A1']['TV'], 4), 'fl', round(r['exact_A1']['floor'], 4), round(time.time() - t0), 's', flush=True)
        json.dump(out, open(OUT, 'w'), indent=1, default=float)
