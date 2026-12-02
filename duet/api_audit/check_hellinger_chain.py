"""Numerical check of the step behind Thm A (api_audit/NOTE.md):
    TV(P,Q)^2 <= 2 H^2(P,Q)   and   H^2(P,Q) <= C_n * S,   S = sum_t E_{h~P} H^2(P(.|h), Q(.|h)).
We report the largest observed ratio H^2/S over random and adversarially searched
autoregressive pairs on V^n (exhaustive enumeration, small V and n).
H^2 here is 1 - sum sqrt(pq) (no 1/2 factor), so TV <= sqrt(2) H holds as TV^2 <= 2 H^2... checked too.
"""
import itertools, numpy as np

def seq_probs(cond, n, V):
    # cond: dict prefix(tuple)->prob vector
    probs = {(): 1.0}
    for t in range(n):
        new = {}
        for h, ph in probs.items():
            c = cond[h]
            for v in range(V):
                new[h + (v,)] = ph * c[v]
        probs = new
    return probs

def rand_model(n, V, rng, conc):
    cond = {}
    for t in range(n):
        for h in itertools.product(range(V), repeat=t):
            cond[h] = rng.dirichlet(conc * np.ones(V))
    return cond

def quantities(P, Q, n, V):
    pP, pQ = seq_probs(P, n, V), seq_probs(Q, n, V)
    keys = list(pP)
    a = np.array([pP[k] for k in keys]); b = np.array([pQ[k] for k in keys])
    tv = 0.5 * np.abs(a - b).sum(); h2 = 1 - np.sqrt(a * b).sum()
    S = 0.0; ph = {(): 1.0}
    for t in range(n):
        new = {}
        for h, w in ph.items():
            S += w * (1 - np.sqrt(P[h] * Q[h]).sum())
            for v in range(V):
                new[h + (v,)] = w * P[h][v]
        ph = new
    return tv, h2, S

def perturb(model, rng, s):
    out = {}
    for h, c in model.items():
        x = np.log(c + 1e-12) + s * rng.standard_normal(len(c))
        e = np.exp(x - x.max()); out[h] = e / e.sum()
    return out

rng = np.random.default_rng(0)
worst = {}
for n in [2, 4, 6, 8]:
    V = 3 if n <= 6 else 2
    best = 0.0; tvcheck = 0.0
    for trial in range(150):
        P = rand_model(n, V, rng, conc=rng.choice([0.2, 1.0, 5.0]))
        Q = perturb(P, rng, s=rng.choice([0.05, 0.5, 2.0]))
        tv, h2, S = quantities(P, Q, n, V)
        if S > 1e-12: best = max(best, h2 / S)
        tvcheck = max(tvcheck, tv**2 - 2 * h2)
        # local adversarial search on Q to maximize h2/S
        cur = Q
        for it in range(20):
            cand = perturb(cur, rng, s=0.3)
            tv2, h22, S2 = quantities(P, cand, n, V)
            if S2 > 1e-12 and h22 / S2 > h2 / max(S, 1e-12):
                cur, h2, S = cand, h22, S2
                best = max(best, h2 / S)
    worst[n] = (best, tvcheck)
    print(f"n={n} V={V}: max H^2/S = {best:.3f}   max(TV^2-2H^2) = {tvcheck:.2e} (should be <=0)")
