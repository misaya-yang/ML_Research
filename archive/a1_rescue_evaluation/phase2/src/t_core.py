import numpy as np, sys, time
import a1core as ac, builders as B
def tv_emp(outs, truth, K):
    h = np.bincount(outs, minlength=K) / len(outs); return 0.5 * np.abs(h - truth).sum()
def floor(truth, N, reps=20, seed=1):
    rng = np.random.default_rng(seed); K = len(truth)
    return float(np.mean([tv_emp(rng.choice(K, size=N, p=truth), truth, K) for _ in range(reps)]))
for P in (B.build_c(), B.build_a()):
    sub = P['sub']; cd = ac.cdfs_of(sub); S = P['S']; K = P['K']; ac.seed(1)
    dummy = np.zeros((S, 1), np.int32); pos = np.zeros(S, np.int64)
    t = time.time(); o, c = ac.a1_run(0, cd, dummy, pos, S, K, 20000); print(P['name'], 'A1 cost', c.mean(), 'se', c.std() / np.sqrt(len(c)), 'TV', tv_emp(o, P['target'], K), 'floor', floor(P['target'], 20000), round(time.time() - t, 1), 's')
    o, c = ac.paired_run(0, cd, dummy, pos, S, 2000); print('  paired sim cost', c.mean(), 'closed', ac.rejection_closed(sub), 'TV', tv_emp(o, P['target'], K), 'floor', floor(P['target'], 2000))
    o, c = ac.cftp_run(cd, S, 5000); print('  CFTP cost', c.mean(), 'se', c.std() / np.sqrt(len(c)), 'TV', tv_emp(o, P['target'], K), 'floor', floor(P['target'], 5000))
