"""Phase 1 theory predictors (single source, integer power k). No sampling, no fitted constants except kappa_k (calibrated on B0, see PROTOCOL).

pred_ours(p,k): plug-in of the per-instance bound of theory_review_20261130/exact_monomial_instance_optimality_full.md (Thm 1):
  A(n)=C(kn,k), g(c)=C(c+k,k)-C(c,k), B(n)=E max_x g(C_x), C~Multinomial(kn,p) (Poissonised: C_x~Pois(k n p_x)),
  Z=sum p^k, stage success P_n = A Z/(A Z + B)  (the Jensen step of the proof), dyadic n=1,2,4,...
  expected cost = sum_j k*n_j * prod_{i<j}(1-P_{n_i}).
pred_rej(p,k): exact closed form (ICLR'27 App C.2).
mu_k(p): exact expected first k-fold-collision time (Poissonised integral); pred_cftp = kappa_k * mu_k.
"""
import math
import numpy as np
from scipy.special import gammaincc, gammaln
from scipy.stats import poisson


def comb_k(c, k):
    """C(c,k) for float array c (>=0), exact polynomial product (c may be non-integer big)."""
    c = np.asarray(c, float)
    r = np.ones_like(c)
    for i in range(k):
        r = r * np.maximum(c - i, 0.0) / (i + 1)
    return r


def pred_ours(p, k, tol=1e-12, max_stage=60):
    p = np.asarray(p, float)
    Z = float(np.sum(p ** k))
    tot = 0.0; surv = 1.0; n = 1; tau = None
    for _ in range(max_stage):
        lam = k * n * p
        A = float(comb_k(np.array([k * n], float), k)[0])
        # distribution of M = max_x C_x under Poissonisation
        lmax = lam.max(); sd = math.sqrt(max(lmax, 1.0))
        lo = max(0, int(lmax - 14 * sd - 5)); hi = int(lmax + 14 * sd + 30)
        m = np.arange(lo, hi + 1)
        # P(M<=m) = prod_x F(m;lam_x); use only labels with non-negligible lam (others F~1)
        keep = lam > 1e-9
        logF = np.zeros(len(m))
        up, mult = np.unique(lam[keep], return_counts=True)   # identical laws (equal counts) share cdf
        for s in range(0, len(up), 256):
            logF += (poisson.logcdf(m[None, :], up[s:s + 256, None]) * mult[s:s + 256, None]).sum(0)
        us, ms = np.unique(lam[~keep], return_counts=True)
        if len(us):
            logF += -np.sum(ms[:, None] * np.exp((m[None, :] + 1) * np.log(us[:, None]) - gammaln(m[None, :] + 2)), axis=0)
        F = np.exp(logF)
        pm = np.diff(np.concatenate([[0.0], F]))  # P(M=m) for m>lo... (mass below lo is ~0)
        gm = comb_k(m + k, k) - comb_k(m.astype(float), k)
        B = float(np.sum(pm * gm))
        if lo > 0:  # mass at <lo negligible by construction; renormalise
            s = pm.sum()
            if s > 0: B = B / s
        B = max(B, 1.0)  # g>=1 always (unseen label contributes g(0)=1)
        P = A * Z / (A * Z + B)
        if tau is None and A * Z >= 16 * B:
            tau = n
        tot += surv * k * n
        surv *= (1 - P)
        if surv < tol:
            break
        n *= 2
    return tot, (tau if tau is not None else n)


def rejection_cost(p, k):
    p = np.asarray(p, float)
    S = lambda j: float(np.sum(p ** j))
    return (2 + sum(S(j) for j in range(2, k))) / S(k)


def mu_k(p, k):
    """E[first k-fold collision time] = int_0^inf prod_x P(Pois(p_x t) <= k-1) dt  (Poissonisation is exact for E[#draws])."""
    p = np.asarray(p, float)
    p = p[p > 0]
    up, mult = np.unique(p, return_counts=True)
    # integrate on log grid; integrand ~1 for small t, decays after t ~ (k-1)/pmax * few
    tmax = 60.0 * k / p.max() + 50.0 * k
    lt = np.linspace(np.log(1e-9), np.log(tmax), 4000)
    t = np.exp(lt)
    logI = np.zeros_like(t)
    for s in range(0, len(up), 256):
        pc = up[s:s + 256]
        # P(Pois(lam)<=k-1) = gammaincc(k, lam)
        v = gammaincc(k, pc[:, None] * t[None, :])
        logI += (np.log(np.maximum(v, 1e-300)) * mult[s:s + 256, None]).sum(0)
    I = np.exp(logI)
    # integral over t of I(t) dt = integral I(t) t dlt
    f = I * t
    return float(np.trapezoid(f, lt) + 1e-9 * 1.0)  # [0,1e-9] contributes ~1e-9
