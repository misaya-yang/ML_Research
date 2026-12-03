import json, numpy as np, a1core as ac, builders as B
P = B.build_c(S=4); cd = ac.cdfs_of(P['sub']); S = 4; K = P['K']; ac.seed(3)
dummy = np.zeros((S, 1), np.int32); pos = np.zeros(S, np.int64)
o, c = ac.a1_run(0, cd, dummy, pos, S, K, 300)
rej = ac.rejection_closed(P['sub']); w = np.prod(P['sub'][1:], axis=0); a = float(np.sum(P['sub'][0] * w) / w.max())
print(json.dumps(dict(name=P['name'], S=4, overlap_Z=float(np.sum(np.prod(P['sub'], axis=0))), A1_mean=float(c.mean()), A1_se=float(c.std() / np.sqrt(len(c))), reps=len(c), rejection_closed=rej, cross_accept=a, note='CFTP nested not completed (>12 min CPU, killed)')))
