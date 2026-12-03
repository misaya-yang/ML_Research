import numpy as np, a1core as ac, builders as B
P = B.build_a(S=2); cd = ac.cdfs_of(P['sub']); K = P['K']; tg = P['target']
dummy = np.zeros((2, 1), np.int32); pos = np.zeros(2, np.int64)
def tv(o): return 0.5 * np.abs(np.bincount(o, minlength=K) / len(o) - tg).sum()
rng = np.random.default_rng(0)
for N in (20000, 200000, 2000000):
    t = []; f = []
    for sd in range(8):
        ac.seed(100 + sd); o, c = ac.a1_run(0, cd, dummy, pos, 2, K, N); t.append(tv(o)); f.append(tv(rng.choice(K, size=N, p=tg)))
    print(N, 'A1 TV mean %.5f sd %.5f' % (np.mean(t), np.std(t)), 'floor mean %.5f sd %.5f' % (np.mean(f), np.std(f)), flush=True)
