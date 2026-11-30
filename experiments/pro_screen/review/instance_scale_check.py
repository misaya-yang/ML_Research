"""Numerical consistency check for theory/proofs/two_source_instance_optimality.md.

For each instance it reports
  * tau      = min{t : t^2 Z >= C0 (1 + E M_t)}  (Monte Carlo E M_t, C0 = 16),
  * S        = max{1/sqrt Z, m/Z, H_p, H_q}      (explicit scale of the corollary),
  * E0       = max{1/sqrt Z, m/Z}                 (elementary witness/collision scale),
  * cls      = s/sqrt Z                           (class-wise bound of the main theorem),
  * ET       = mean total draws of the dyadic equality-matching batch sampler.
The theory predicts ET/tau, tau/S and ET/S bounded above and below by absolute constants
as N grows; ET/E0 may grow without bound.

Distributions are unions of disjoint integer blocks with constant per-label mass, so large
supports never need to be materialized. Written independently of experiments/pro_screen code.

Usage: python instance_scale_check.py OUT_DIR [--quick]
"""
import json, math, os, sys, time
import numpy as np

C0 = 16.0
rng = np.random.default_rng(20261130)


class Dist:
    def __init__(self, blocks):
        blocks = sorted(blocks)
        self.st = np.array([b[0] for b in blocks], dtype=np.int64)
        self.ln = np.array([b[1] for b in blocks], dtype=np.int64)
        self.ms = np.array([b[2] for b in blocks], dtype=float)
        w = self.ln * self.ms
        assert abs(w.sum() - 1) < 1e-9, w.sum()
        for i in range(len(blocks) - 1):
            assert self.st[i] + self.ln[i] <= self.st[i + 1], "blocks must be disjoint"
        self.cdf = np.cumsum(w / w.sum())
        self.cdf[-1] = 1.0

    def sample(self, t):
        if len(self.st) == 1:
            return self.st[0] + rng.integers(0, self.ln[0], t)
        b = np.searchsorted(self.cdf, rng.random(t), side="right")
        return self.st[b] + (rng.random(t) * self.ln[b]).astype(np.int64)

    def peak(self):
        return float(self.ms.max())

    def levels(self):
        """[(mu, N(mu))] for each distinct per-label mass mu, N(mu) = #labels with mass >= mu."""
        order = np.argsort(-self.ms)
        out, cnt = [], 0
        ms, ln = self.ms[order], self.ln[order]
        i = 0
        while i < len(ms):
            j = i
            while j < len(ms) and ms[j] == ms[i]:
                cnt += int(ln[j]); j += 1
            out.append((float(ms[i]), cnt)); i = j
        return out


def overlap_Z(P, Q):
    i = j = 0; Z = 0.0
    while i < len(P.st) and j < len(Q.st):
        a0, a1 = P.st[i], P.st[i] + P.ln[i]
        b0, b1 = Q.st[j], Q.st[j] + Q.ln[j]
        ov = min(a1, b1) - max(a0, b0)
        if ov > 0:
            Z += ov * P.ms[i] * Q.ms[j]
        if a1 <= b1: i += 1
        else: j += 1
    return Z


def hiding_scale(P, Z):
    """H = sup{t : exists mu, t^2 Z log(e + tZ/mu) <= log N(mu)}."""
    best = 0.0
    for mu, n in P.levels():
        if n <= 1:
            continue
        f = lambda t: t * t * Z * math.log(math.e + t * Z / mu) - math.log(n)
        lo, hi = 0.0, 1.0 / Z
        if f(hi) <= 0:
            best = max(best, hi); continue
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            if f(mid) <= 0: lo = mid
            else: hi = mid
        best = max(best, lo)
    return best


def class_bound(m, Z):
    r, L = m / math.sqrt(Z), math.log(math.e / m)
    g = lambda u: u * u * math.log(math.e * u / r) - L
    lo = max(1.0, r)
    if g(lo) >= 0:
        return lo / math.sqrt(Z)
    hi = lo
    while g(hi) < 0: hi *= 2
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if g(mid) >= 0: hi = mid
        else: lo = mid
    return hi / math.sqrt(Z)


def max_occupancy(P, Q, t, reps):
    s = 0
    for _ in range(reps):
        _, c = np.unique(np.concatenate([P.sample(t), Q.sample(t)]), return_counts=True)
        s += int(c.max())
    return s / reps


def tau_mc(P, Q, Z, reps):
    ok = lambda t: t * t * Z >= C0 * (1 + max_occupancy(P, Q, t, reps))
    lo, hi = 1, max(2, int(math.sqrt(C0 / Z)))
    while not ok(hi):
        lo, hi = hi, hi * 2
    while hi - lo > max(1, int(0.02 * hi)):
        mid = (lo + hi) // 2
        if ok(mid): hi = mid
        else: lo = mid
    return hi


def batch_sampler_cost(P, Q, outputs):
    costs = np.empty(outputs)
    for k in range(outputs):
        tot, t = 0, 1
        while True:
            L, R = P.sample(t), Q.sample(t)
            tot += 2 * t
            u, inv = np.unique(np.concatenate([L, R]), return_inverse=True)
            a = np.bincount(inv[:t], minlength=len(u)); b = np.bincount(inv[t:], minlength=len(u))
            ab = a * b; C = int(ab.sum())
            if C > 0:
                i = int(np.searchsorted(np.cumsum(ab), rng.integers(1, C + 1), side="left"))
                occ = a + b; occ[i] -= 2
                D = (C - a[i] - b[i] + 1) + 1 + int(occ.max())
                assert C <= D
                if rng.integers(0, D) < C:
                    break
            t *= 2
        costs[k] = tot
    return float(costs.mean()), float(costs.std(ddof=1) / math.sqrt(outputs))


def families(quick):
    F = {}
    Ns = [2 ** 8, 2 ** 10, 2 ** 12] if quick else [2 ** 8, 2 ** 10, 2 ** 12, 2 ** 14]
    # F1: two uniform supports of size N sharing one label.
    F["flat_k1"] = [(N, Dist([(0, N, 1 / N)]), Dist([(N - 1, N, 1 / N)])) for N in Ns]
    # F2: two uniform supports sharing k = floor(sqrt N) labels.
    F["flat_ksqrt"] = [(N, Dist([(0, N, 1 / N)]), Dist([(N - int(math.isqrt(N)), N, 1 / N)])) for N in Ns]
    # F3: p has a heavy level (N labels, half the mass) and a light level (N^2 labels, half the
    # mass); q is uniform on N labels sharing one label with the heavy level. Hiding happens at
    # the heavy level, not at the smallest mass.
    N3 = [2 ** 6, 2 ** 8, 2 ** 10] if quick else [2 ** 6, 2 ** 8, 2 ** 10, 2 ** 12]
    F["two_level"] = [(N, Dist([(0, N, 0.5 / N), (N, N * N, 0.5 / (N * N))]),
                       Dist([(N - 1, 1, 1 / N), (N + N * N, N - 1, 1 / N)])) for N in N3]
    # F4: heavy shared label on q (mass 1/2), light on p (mass 1/N): m/Z dominates.
    F["heavy_peak"] = [(N, Dist([(0, 1, 1 / N), (1, N, (1 - 1 / N) / N)]),
                        Dist([(0, 1, 0.5), (N + 1, N, 0.5 / N)])) for N in Ns]
    # F5: reversed Zipf(1.1) on a common support of N labels (non-flat, all labels shared).
    NZ = [2 ** 8, 2 ** 10, 2 ** 12] if quick else [2 ** 8, 2 ** 10, 2 ** 12, 2 ** 14]
    def zipf_pair(N):
        w = (np.arange(1, N + 1, dtype=float)) ** -1.1; w /= w.sum()
        return Dist([(i, 1, w[i]) for i in range(N)]), Dist([(i, 1, w[N - 1 - i]) for i in range(N)])
    F["zipf_reversed"] = [(N, *zipf_pair(N)) for N in NZ]
    # F6: one shared label of mass 1/N on both sides; the rest of each side is spread over N^3
    # private labels. r = m/sqrt(Z) = 1, so the class-wise bound is N sqrt(log N/log log N),
    # but there is nowhere heavy to hide a plant: the instance scale is Theta(N).
    F["sparse_peak"] = [(N, Dist([(0, 1, 1 / N), (1, N ** 3, (1 - 1 / N) / N ** 3)]),
                         Dist([(0, 1, 1 / N), (1 + N ** 3, N ** 3, (1 - 1 / N) / N ** 3)])) for N in Ns]
    return F


def main():
    out = sys.argv[1]; quick = "--quick" in sys.argv
    os.makedirs(out, exist_ok=True)
    reps, outputs = (24, 100) if quick else (48, 300)
    rows = []
    for fam, insts in families(quick).items():
        for N, P, Q in insts:
            t0 = time.time()
            Z = overlap_Z(P, Q); m = max(P.peak(), Q.peak())
            Hp, Hq = hiding_scale(P, Z), hiding_scale(Q, Z)
            E0 = max(1 / math.sqrt(Z), m / Z); S = max(E0, Hp, Hq)
            tau = tau_mc(P, Q, Z, reps)
            ET, se = batch_sampler_cost(P, Q, outputs)
            row = dict(family=fam, N=N, Z=Z, m=m, inv_sqrtZ=1 / math.sqrt(Z), m_over_Z=m / Z,
                       H_p=Hp, H_q=Hq, S=S, E0=E0, class_bound=class_bound(m, Z), tau=tau,
                       ET=ET, ET_se=se, ET_over_tau=ET / tau, tau_over_S=tau / S, ET_over_S=ET / S,
                       ET_over_E0=ET / E0, seconds=round(time.time() - t0, 1))
            rows.append(row)
            print(json.dumps(row), flush=True)
    json.dump(dict(C0=C0, seed=20261130, reps=reps, outputs=outputs, rows=rows),
              open(os.path.join(out, "instance_scale.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
