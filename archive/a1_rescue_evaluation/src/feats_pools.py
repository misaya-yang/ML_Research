"""Theory features per (pool, pid, k) from scored pool jsonl. usage: feats_pools.py <poolname> <scored.jsonl> <out.json>"""
import sys, json, numpy as np
from multiprocessing import Pool
sys.path.insert(0, '.')
import predict
from load_pools15 import load_scored_jsonl, law_array
def work(a):
    pool, pid, p = a
    out = []
    for k in range(2, 9):
        po, tau = predict.pred_ours(p, k)
        out.append(dict(pool=pool, pid=pid, k=k, pred_ours_v1=po, pred_tau_cost=k * tau, pred_rej=predict.rejection_cost(p, k), mu_k=predict.mu_k(p, k)))
    return out
if __name__ == '__main__':
    pool, src, dst = sys.argv[1:4]
    jobs = []
    for pr in load_scored_jsonl(src):
        if pr['n'] < 64: continue
        _, p, meta = law_array(pr, null_mode='singleton'); jobs.append((pool, pr['pid'], np.asarray(p, float)))
    with Pool(6) as pl: res = pl.map(work, jobs, chunksize=2)
    json.dump([r for x in res for r in x], open(dst, 'w'))
    print(pool, len(jobs), 'problems')
