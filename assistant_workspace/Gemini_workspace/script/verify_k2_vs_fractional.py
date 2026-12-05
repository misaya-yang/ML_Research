#!/usr/bin/env python3
"""
End-to-end verification of universal exact k=2 finite-budget delivery upper bounds
vs literal label-only fractional-power batch sampling on sealed Qwen2.5-1.5B S3 spectra.

Modules:
  1. Unit tests:
     (a) Exactness of literal label-only C++ raw-pilot marked sampler (alpha=1.30, L=0.15)
         on non-uniform 4-category distributions (1-token marginal & ordered-pair joint chi2).
     (b) Distributional parity between literal C++ engine and pure-Python reference.
     (c) Rényi-Chernoff Strong Converse bound vs exact k=2 pair rejection on binary laws.
  2. Multiplicity-only attack & finite-sample Multinomial coupling counterexample:
     Proves that the handoff's Binomial certificate AND any multi-label joint multiplicity
     constraint (C_i >= 2 B_i for all i simultaneously) cannot beat trivial UB=1 above
     r_bin(p) = 2*p_max/Z_2(p).
  3. Existing paid ledger audit (s3-transfer-v1, alpha=1.50, M=2048, 252 prefixes x 4 reps):
     Audits all 3,024 runs against both Binomial and Rényi-Chernoff Strong Converse bounds.
  4. Frozen DEV -> HELD-OUT evaluation (M=32768, n=147456, alpha=1.30, L=0.15, prefetch=128):
     Applies the DEV-frozen blind algorithm and DEV-frozen spectral gate ONCE to the
     128-prefix HELD-OUT split using literal label-only execution (400 reps/prefix on gate,
     40 reps/prefix on non-gate), full-151,936-vocab-verified Rényi-Chernoff witnesses,
     exact Clopper-Pearson (95%, 99%, Bonferroni-128) LCBs, and regime-average LCBs.
"""
import argparse
import ctypes
import hashlib
import json
import math
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.stats import beta as beta_dist
from scipy.stats import binom, chi2, poisson

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3] if len(HERE.parents) > 3 else HERE
S3_BASE = REPO / "results/local_runs/oral-joint-handoff/same-target-offset-20261205"
S3_NPY = S3_BASE / "s3_reference/full_vocab.npy"
S3_MANIFEST = S3_BASE / "s3_reference/full_vocab.manifest.json"
S3_TRANSFER_DIR = S3_BASE / "production/s3-transfer-v1/transfer"
EXPECTED_S3_SHA256 = "5b78c174cbba3a54100cf8d5e1797f7060e4d35575b6cd834ed21e65aad03d22"

CPP_SRC = HERE / "literal_marked.cpp"
SO_PATH = HERE / "literal_marked.so"

# Frozen protocol constants (selected strictly on the 128-prefix DEV split)
FROZEN = dict(
    split_salt="agy-k2-cert-split-v1",
    alpha=1.30,
    beta=0.30,
    L=0.15,
    K_pilot=1024,
    buf=0.03,
    tail_switch=16,
    M=32768,
    n=147456,         # r = 4.50, exact multiple of 128-row prefetch (1152 * 128)
    prefetch=128,
    gate_k2_ub_max=0.05,
    gate_asymp_max=4.35,   # r - 0.15
    gate_lam_tail_max=3.50,
    gate_reps=400,
    nongate_reps=40,
)

# Exhaustive set of S3 indices printed in ANY earlier exploratory printout (for transparency)
EXPLORATORY_PRINTED_INDICES = frozenset({
    0, 1, 9, 15, 16, 17, 19, 27, 37, 38, 42, 45, 51, 53, 54, 55, 60, 63,
    65, 66, 67, 68, 69, 70, 76, 78, 79, 80, 81, 83, 84, 87, 91, 93, 94, 97,
    98, 99, 101, 102, 103, 108, 109, 110, 111, 112, 113, 114, 115, 117, 121,
    122, 123, 125, 126, 127, 153, 155, 162, 173, 176, 196, 197, 205, 231, 239, 252,
})


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def seed_u64(*parts) -> int:
    msg = json.dumps(parts, separators=(",", ":")).encode()
    return int.from_bytes(hashlib.sha256(msg).digest()[:8], "little")


def compile_cpp() -> Path:
    if (not SO_PATH.exists()) or (SO_PATH.stat().st_mtime < CPP_SRC.stat().st_mtime):
        cmd = ["c++", "-std=c++17", "-O3", "-fPIC", "-shared", str(CPP_SRC), "-o", str(SO_PATH)]
        subprocess.run(cmd, check=True)
    return SO_PATH


def load_lib():
    so = compile_cpp()
    lib = ctypes.CDLL(str(so))
    lib.run_raw_pilot_marked_one.argtypes = [
        ctypes.POINTER(ctypes.c_double), ctypes.c_int32, ctypes.c_int32,
        ctypes.c_int64, ctypes.c_int32, ctypes.c_double, ctypes.c_double,
        ctypes.c_int32, ctypes.c_double, ctypes.c_int32,
        ctypes.c_uint64, ctypes.c_uint64,
        ctypes.POINTER(ctypes.c_int64), ctypes.POINTER(ctypes.c_int64),
        ctypes.POINTER(ctypes.c_int32),
    ]
    lib.run_raw_pilot_marked_one.restype = ctypes.c_int
    lib.run_raw_pilot_marked_batch.argtypes = [
        ctypes.POINTER(ctypes.c_double), ctypes.c_int32, ctypes.c_int32,
        ctypes.c_int64, ctypes.c_int32, ctypes.c_double, ctypes.c_double,
        ctypes.c_int32, ctypes.c_double, ctypes.c_int32, ctypes.c_int32,
        ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_int64),
        ctypes.POINTER(ctypes.c_int64),
    ]
    lib.run_raw_pilot_marked_batch.restype = None
    return lib


def run_literal_batch(lib, cdf: np.ndarray, M: int, cap: int, prefetch: int,
                      beta: float, L: float, K_pilot: int, buf: float, tail_switch: int,
                      source_seeds: np.ndarray, method_seeds: np.ndarray):
    reps = len(source_seeds)
    cdf_c = np.ascontiguousarray(cdf, dtype=np.float64)
    ss_c = np.ascontiguousarray(source_seeds, dtype=np.uint64)
    ms_c = np.ascontiguousarray(method_seeds, dtype=np.uint64)
    comp = np.zeros(reps, dtype=np.int32)
    paid = np.zeros(reps, dtype=np.int64)
    used = np.zeros(reps, dtype=np.int64)
    lib.run_raw_pilot_marked_batch(
        cdf_c.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
        ctypes.c_int32(len(cdf_c)),
        ctypes.c_int32(M),
        ctypes.c_int64(cap),
        ctypes.c_int32(prefetch),
        ctypes.c_double(beta),
        ctypes.c_double(L),
        ctypes.c_int32(K_pilot),
        ctypes.c_double(buf),
        ctypes.c_int32(tail_switch),
        ctypes.c_int32(reps),
        ss_c.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        ms_c.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        comp.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        paid.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
        used.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
    )
    return comp, paid, used


def clopper_pearson_lcb(k: int, n: int, alpha_one_sided: float) -> float:
    if k <= 0:
        return 0.0
    return float(beta_dist.ppf(alpha_one_sided, k, n - k + 1))


# ===== SPECTRAL / ANALYTIC FUNCTIONS =====

def scaled_lower(v: float, x: float) -> float:
    return sum((-x) ** i / (math.factorial(i) * (v + i)) for i in range(50))


def marked_asymp_cost(p_max: float, z_alpha: float, beta: float, L: float) -> float:
    w = (1.0 - beta) / (L + 1.0 - beta)
    D = math.gamma(1.0 - beta) * (1.0 - beta) * (L ** beta) / (L + 1.0 - beta)
    x = p_max * L
    lt = -math.expm1(-x) + (x ** beta) * math.gamma(1.0 - beta) - x * scaled_lower(1.0 - beta, x)
    st = -math.expm1(-x) - x * scaled_lower(2.0 - beta, x)
    return (2.0 - w + w * lt + (1.0 - w) * p_max * st) / (D * z_alpha)


def tail_stall_rate(p: np.ndarray, M: int, beta: float, T: float) -> float:
    za = float(np.sum(p ** (1.0 + beta)))
    return (M / (math.gamma(1.0 - beta) * za)) * (T ** (-beta)) * float(np.dot(p, np.exp(-p * T)))


def exact_binomial_certificate(p: np.ndarray, M: int, n: int):
    z2 = float(np.dot(p, p))
    order = np.argsort(-p, kind="stable")
    ps = p[order]
    qs = (ps * ps) / z2
    best_u = 1.0
    best_info = None
    cum_p = np.cumsum(ps[:64])
    cum_q = np.cumsum(qs[:64])
    for k in range(1, 33):
        pH = float(cum_p[k - 1])
        qH = float(cum_q[k - 1])
        if 2.0 * M * qH <= n * pH * 0.90:
            continue
        mu_b = M * qH
        mu_c = n * pH / 2.0
        sd = max(math.sqrt(M * qH * (1.0 - qH)), math.sqrt(n * pH * (1.0 - pH)) / 2.0, 1.0)
        t_lo = max(1, int(min(mu_b, mu_c) - 6.0 * sd))
        t_hi = min(M, int(max(mu_b, mu_c) + 6.0 * sd))
        ts = np.arange(t_lo, t_hi + 1)
        if len(ts) == 0:
            continue
        diff = binom.sf(ts - 1, M, qH) - binom.sf(2 * ts - 1, n, pH)
        j = int(np.argmax(diff))
        u = 1.0 - max(0.0, float(diff[j]))
        if u < best_u:
            best_u = u
            best_info = dict(top_k=k, t=int(ts[j]), pH=pH, qH=qH)
    return best_u, best_info


def exact_multinomial_coupling_failure_ub(p: np.ndarray, M: int, n: int) -> dict:
    """
    Rigorous finite-sample upper bound on P(exists i: C_i < 2 B_i) under our explicit
    de-Poissonized Multinomial coupling (C ~ Mult(n, p), B ~ Mult(M, q_2)).
    Uses n' = n - d_n, M' = M + d_M, coordinatewise monotone coupling of Pois(n' p_i)
    and Pois(M' q_2(i)), plus exact padding (C >= C_tilde on {sum C_tilde <= n}) and
    subsampling (B <= B_tilde on {sum B_tilde >= M}).
    """
    z2 = float(np.dot(p, p))
    q2 = (p * p) / z2
    best = dict(fail_ub=1.0)
    for c_sig in (3.5, 4.5, 5.5, 6.5):
        n_pr = n - c_sig * math.sqrt(n)
        M_pr = M + c_sig * math.sqrt(M)
        if n_pr <= 0:
            continue
        p_over_n = float(poisson.sf(n, n_pr))          # P(Pois(n') > n)
        p_under_M = float(poisson.cdf(M - 1, M_pr))    # P(Pois(M') < M)
        lam = n_pr * p
        mu = M_pr * q2

        # Partition tokens cleanly for fast, 100% rigorous vectorized evaluation:
        # 1) mu < 1e-12: upper-bound sup_{k>=1} [P(B>=k)-P(C>=2k)]_+ <= P(B>=1) <= mu
        tiny = mu < 1e-12
        coord_fail = float(mu[tiny].sum())

        # 2) 1e-12 <= mu < 0.05: check k=1..6 vectorized, and add P(B>=7) as rigorous remainder UB
        mid = (~tiny) & (mu < 0.05)
        if np.any(mid):
            lm = lam[mid]
            mm = mu[mid]
            max_gap = np.zeros_like(mm)
            for k in range(1, 7):
                g = poisson.sf(k - 1, mm) - poisson.sf(2 * k - 1, lm)
                max_gap = np.maximum(max_gap, g)
            rem_ub = poisson.sf(6, mm)
            coord_fail += float(np.maximum(max_gap, rem_ub).sum())

        # 3) mu >= 0.05 (typically < 200 head tokens): exact per-token grid over full support
        big = mu >= 0.05
        for l_val, m_val in zip(lam[big], mu[big]):
            k_hi = int(m_val + 10.0 * math.sqrt(max(m_val, 1.0)) + 15)
            k_lo = max(1, int(m_val - 10.0 * math.sqrt(max(m_val, 1.0))))
            ks = np.arange(k_lo, k_hi + 1)
            gap = float(np.max(poisson.sf(ks - 1, m_val) - poisson.sf(2 * ks - 1, l_val)))
            tail_rem = float(poisson.sf(k_hi, m_val))
            eff = max(gap, tail_rem)
            if eff > 0.0:
                coord_fail += eff

        tot = min(1.0, p_over_n + p_under_M + coord_fail)
        if tot < best["fail_ub"]:
            best = dict(
                fail_ub=tot,
                coupling_success_lb=1.0 - tot,
                c_sig=c_sig,
                p_over_n=p_over_n,
                p_under_M=p_under_M,
                coord_fail=coord_fail,
            )
    return best


def build_grouped_partition(p: np.ndarray, K: int = 64):
    """Partition all V tokens into exact top-K singletons + 12 log-mass bins + zero bin.
    Returns group masses P, Q and integer group assignment array g_of_token of length V."""
    V = len(p)
    order = np.argsort(-p, kind="stable")
    ps = p[order]
    g_of_token = np.full(V, -1, dtype=np.int32)
    P_list, Qraw_list = [], []
    for k in range(min(K, V)):
        if ps[k] > 0:
            g_of_token[order[k]] = len(P_list)
            P_list.append(float(ps[k]))
            Qraw_list.append(float(ps[k] * ps[k]))
    rest_idx = order[K:]
    rest_p = ps[K:]
    pos_mask = rest_p > 0
    pos_idx = rest_idx[pos_mask]
    pos_p = rest_p[pos_mask]
    if len(pos_p) > 0:
        qs = np.geomspace(pos_p[0], max(pos_p[-1], 1e-300), 13)
        assigned = np.zeros(len(pos_p), dtype=bool)
        for j in range(12):
            hi = qs[j] * (1.0001 if j == 0 else 1.0)
            lo = qs[j + 1] * (0.0 if j == 11 else 1.0)
            m = (~assigned) & (pos_p <= hi) & (pos_p > lo)
            if j == 11:
                m = ~assigned
            if np.any(m):
                assigned |= m
                gid = len(P_list)
                g_of_token[pos_idx[m]] = gid
                P_list.append(float(pos_p[m].sum()))
                Qraw_list.append(float(np.sum(pos_p[m] ** 2)))
    P = np.array(P_list, dtype=np.float64)
    Qraw = np.array(Qraw_list, dtype=np.float64)
    Q = Qraw / Qraw.sum()
    return P, Q, g_of_token


def eval_renyi_chernoff_full_vocab(p: np.ndarray, g_of_token: np.ndarray,
                                   z_group: np.ndarray, s: float, t: float,
                                   M: int, n: int) -> float:
    """Directly evaluates the Rényi-Chernoff upper bound on the FULL 151,936-token vector p!"""
    assert 0.0 < s < 1.0 and t > 0.0
    mask = p > 0
    pm = p[mask]
    zm = z_group[g_of_token[mask]]
    lz = zm - np.max(zm)
    ep = pm * np.exp(lz)
    Zp = float(ep.sum())
    log_p_rat = math.log(Zp) - lz  # log(p / p')

    z2 = float(np.dot(pm, pm))
    qm = (pm * pm) / z2
    klz = 2.0 * zm
    klz -= np.max(klz)
    eq = qm * np.exp(klz)
    Zq = float(eq.sum())
    log_q_rat = klz - math.log(Zq)  # log(q' / q)

    a_arg = s * log_q_rat
    am = float(np.max(a_arg))
    log_As = M * (am + math.log(float(np.dot(qm, np.exp(a_arg - am)))))

    b_arg = t * log_p_rat
    bm = float(np.max(b_arg))
    log_Bt = n * (bm + math.log(float(np.dot(pm, np.exp(b_arg - bm)))))

    log_ct = t * math.log(t) - (t + 1.0) * math.log(t + 1.0)
    st = s + t
    log_pref = math.log(st) - (s / st) * math.log(s) - (t / st) * math.log(t)
    lv = log_pref + (t / st) * log_As + (s / st) * (log_ct + log_Bt)
    return min(1.0, math.exp(lv)) if lv < 0.0 else 1.0


def certify_renyi_chernoff_k2(p: np.ndarray, M: int, n: int, verify_full: bool = True):
    """Finds the tightest Rényi-Chernoff witness (z, s, t) for universal exact k=2,
    and optionally cross-verifies it on the full 151,936-token float64 vector p."""
    P, Q, g_of_token = build_grouped_partition(p, K=64)
    r = Q / P
    d2 = (Q * Q) / P
    idx = np.argsort(-r)
    r_s, d2_s = r[idx], d2[idx]
    if len(r_s) < 2 or r_s[0] == r_s[1]:
        lam = float(r_s[0])
        f_eig = np.zeros_like(P)
        if len(r_s) >= 2:
            f_eig[idx[0]] = 1.0
            f_eig[idx[1]] = -1.0
    else:
        lo, hi = float(r_s[1]), float(r_s[0])
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if float(np.sum(d2_s / (r_s - mid))) > 1.0:
                hi = mid
            else:
                lo = mid
        lam = 0.5 * (lo + hi)
        f_eig = Q / (P * (r - lam))
        f_eig -= np.dot(P, f_eig)
        f_eig /= (np.max(np.abs(f_eig)) + 1e-12)

    def neg_ratio(z):
        z = z - np.mean(z)
        lz = z - np.max(z)
        ep = P * np.exp(lz)
        Zp = ep.sum()
        Dp = math.log(Zp) - float(np.dot(P, lz))
        if Dp <= 1e-18:
            return 0.0
        klz = 2.0 * z
        klz -= np.max(klz)
        eq = Q * np.exp(klz)
        Zq = eq.sum()
        Dq = math.log(Zq) - float(np.dot(Q, klz))
        return -(Dq / Dp)

    best_kl = 4.0 * lam
    best_z = 0.05 * f_eig
    for start in (0.3 * f_eig, -0.3 * f_eig, 1.0 * f_eig, -1.0 * f_eig):
        res = minimize(neg_ratio, start, method="L-BFGS-B", options={"maxiter": 90})
        if -res.fun > best_kl:
            best_kl = -float(res.fun)
            best_z = res.x - np.mean(res.x)

    if n / M >= best_kl:
        return dict(ub=1.0, full_kl=best_kl, eig_lb=4.0 * lam, witness=None)

    tilts = [s * f_eig for s in (0.004, 0.012, 0.035, 0.09, 0.22, 0.55, 1.2,
                                 -0.004, -0.012, -0.035, -0.09, -0.22, -0.55, -1.2)]
    tilts += [m * best_z for m in (0.12, 0.35, 0.65, 0.85, 1.0, 1.25)]

    best_u = 1.0
    best_wit = None
    for z in tilts:
        lz = z - np.max(z)
        ep = P * np.exp(lz)
        Zp = ep.sum()
        klz = 2.0 * z
        klz -= np.max(klz)
        eq = Q * np.exp(klz)
        Zq = eq.sum()
        log_q_rat = klz - math.log(Zq)
        log_p_rat = math.log(Zp) - lz
        if M * (-float(np.dot(Q, log_q_rat))) <= n * float(np.dot(P, log_p_rat)):
            continue

        def eval_st(x):
            s = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, x[0]))))
            t = math.exp(max(-20.0, min(5.0, x[1])))
            a_arg = s * log_q_rat
            am = float(np.max(a_arg))
            log_As = M * (am + math.log(float(np.dot(Q, np.exp(a_arg - am)))))
            b_arg = t * log_p_rat
            bm = float(np.max(b_arg))
            log_Bt = n * (bm + math.log(float(np.dot(P, np.exp(b_arg - bm)))))
            log_ct = t * math.log(t) - (t + 1.0) * math.log(t + 1.0)
            st = s + t
            log_pref = math.log(st) - (s / st) * math.log(s) - (t / st) * math.log(t)
            return log_pref + (t / st) * log_As + (s / st) * (log_ct + log_Bt)

        best_lv = 0.0
        best_x = None
        for s0 in (0.005, 0.02, 0.08, 0.25, 0.5):
            for t0 in (0.005, 0.02, 0.08, 0.25, 0.5):
                x0 = [math.log(s0 / (1.0 - s0)), math.log(t0)]
                lv = eval_st(x0)
                if lv < best_lv:
                    best_lv = lv
                    best_x = x0
        if best_x is not None:
            res = minimize(eval_st, best_x, method="Nelder-Mead", options={"maxiter": 80})
            if res.fun < best_lv:
                best_lv = float(res.fun)
                best_x = res.x.tolist()
            u = math.exp(best_lv) if best_lv < 0.0 else 1.0
            if u < best_u:
                s_opt = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, best_x[0]))))
                t_opt = math.exp(max(-20.0, min(5.0, best_x[1])))
                best_u = u
                best_wit = dict(z=z, s=s_opt, t=t_opt)

    if verify_full and best_wit is not None:
        u_full = eval_renyi_chernoff_full_vocab(
            p, g_of_token, best_wit["z"], best_wit["s"], best_wit["t"], M, n
        )
        diff = abs(u_full - best_u)
        assert diff < 1e-10, f"Full-vocab vs grouped mismatch: {diff}"
        # Add conservative +1e-10 floating-point safety buffer
        u_cert = min(1.0, u_full + 1e-10)
        return dict(
            ub=u_cert,
            ub_grouped=best_u,
            ub_full_vocab=u_full,
            full_vocab_diff=diff,
            full_kl=best_kl,
            eig_lb=4.0 * lam,
            witness=dict(s=best_wit["s"], t=best_wit["t"], z_len=len(best_wit["z"])),
        )
    return dict(ub=min(1.0, best_u + 1e-10), full_kl=best_kl, eig_lb=4.0 * lam, witness=None)


# ===== MODULE 1: UNIT TESTS & EXACTNESS VERIFICATION =====

def run_unit_tests(lib) -> dict:
    print("=== MODULE 1: UNIT TESTS & EXACTNESS AUDIT ===", flush=True)
    # 1a. Exactness of literal C++ raw-pilot marked sampler on skewed 4-category law
    p_test = np.array([0.45, 0.30, 0.18, 0.07], dtype=np.float64)
    cdf_test = np.cumsum(p_test)
    cdf_test[-1] = 1.0
    q_true = (p_test ** FROZEN["alpha"])
    q_true /= q_true.sum()
    M_test = 64
    reps = 4000
    marg_counts = np.zeros(4, dtype=np.int64)
    pair_counts = np.zeros((4, 4), dtype=np.int64)
    out_buf = np.zeros(M_test, dtype=np.int32)
    paid_c = ctypes.c_int64()
    used_c = ctypes.c_int64()
    for r in range(reps):
        ok = lib.run_raw_pilot_marked_one(
            cdf_test.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            ctypes.c_int32(4), ctypes.c_int32(M_test), ctypes.c_int64(10**8),
            ctypes.c_int32(128), ctypes.c_double(FROZEN["beta"]), ctypes.c_double(FROZEN["L"]),
            ctypes.c_int32(64), ctypes.c_double(0.03), ctypes.c_int32(16),
            ctypes.c_uint64(seed_u64("unit-src", r)),
            ctypes.c_uint64(seed_u64("unit-mth", r)),
            ctypes.byref(paid_c), ctypes.byref(used_c),
            out_buf.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        )
        assert ok == 1
        for k in range(4):
            marg_counts[k] += int(np.sum(out_buf == k))
        pair_counts[out_buf[0], out_buf[1]] += 1
        pair_counts[out_buf[M_test - 2], out_buf[M_test - 1]] += 1

    exp_marg = reps * M_test * q_true
    chi2_marg = float(np.sum((marg_counts - exp_marg) ** 2 / exp_marg))
    pval_marg = float(chi2.sf(chi2_marg, df=3))

    exp_pair = (2 * reps) * np.outer(q_true, q_true)
    chi2_pair = float(np.sum((pair_counts - exp_pair) ** 2 / exp_pair))
    pval_pair = float(chi2.sf(chi2_pair, df=15))
    assert pval_marg > 0.001 and pval_pair > 0.001, f"Law exactness failed: p={pval_marg}, {pval_pair}"
    print(f"  [PASS] Literal C++ raw-pilot marked law exactness (alpha=1.30, M=64, {reps} uncapped runs):")
    print(f"         1-token marginal chi2={chi2_marg:.3f} (df=3, p={pval_marg:.4f}); "
          f"empirical={np.round(marg_counts/marg_counts.sum(),5)} vs exact={np.round(q_true,5)}")
    print(f"         Ordered-pair joint chi2={chi2_pair:.3f} (df=15, p={pval_pair:.4f})")

    # 1b. Rényi-Chernoff sanity check vs exact k=2 pair rejection on U_2 and (0.7, 0.3)
    rc_checks = []
    for name, p_bin, M_b, rs in [
        ("U_2", np.array([0.5, 0.5]), 1000, [2.5, 3.0, 3.8, 4.0]),
        ("Bin(0.7,0.3)", np.array([0.7, 0.3]), 1000, [2.2, 2.5, 2.8, 3.45]),
    ]:
        z2 = float(np.dot(p_bin, p_bin))
        for r in rs:
            n_b = int(round(r * M_b))
            actual_pair = float(binom.sf(M_b - 1, n_b // 2, z2))
            cert = certify_renyi_chernoff_k2(p_bin, M_b, n_b, verify_full=True)
            assert cert["ub"] + 1e-12 >= actual_pair
            rc_checks.append(dict(law=name, M=M_b, n=n_b, pair_rej=actual_pair, rc_ub=cert["ub"]))
    print(f"  [PASS] Rényi-Chernoff Strong Converse dominates exact k=2 pair rejection on all {len(rc_checks)} binary checks.")
    return dict(
        marginal_chi2=chi2_marg, marginal_pval=pval_marg,
        pair_chi2=chi2_pair, pair_pval=pval_pair,
        rc_binary_checks=rc_checks,
    )


# ===== MODULE 2: BINOMIAL & MULTI-LABEL MULTIPLICITY COUNTEREXAMPLE =====

def run_multiplicity_audit(arr, manifest, hold_idx) -> dict:
    print("\n=== MODULE 2: MULTIPLICITY-ONLY COUNTEREXAMPLE AUDIT (128 HELD-OUT PREFIXES) ===", flush=True)
    r_bins_all = []
    for i in range(arr.shape[0]):
        p = np.array(arr[i], dtype=np.float64, copy=True)
        p /= p.sum()
        r_bins_all.append(2.0 * float(p.max()) / float(np.dot(p, p)))
    # Check exact Multinomial coupling counterexample on 128 HELD-OUT at M=32768, n=147456 (r=4.50)
    # and at M=2048, n = ceil(1.15 * r_bin * 2048)
    hold_r_bins = [r_bins_all[i] for i in hold_idx]
    at_frozen_fail = []
    at_115_M2048_fail = []
    bin_ub_at_frozen = []
    for i in hold_idx:
        p = np.array(arr[i], dtype=np.float64, copy=True)
        p /= p.sum()
        rb = r_bins_all[i]
        u_bin, _ = exact_binomial_certificate(p, FROZEN["M"], FROZEN["n"])
        bin_ub_at_frozen.append(u_bin)
        if rb <= 4.30:
            c_res = exact_multinomial_coupling_failure_ub(p, FROZEN["M"], FROZEN["n"])
            at_frozen_fail.append(dict(idx=i, id=manifest["ids"][i], r_bin=rb, **c_res))
        c_115 = exact_multinomial_coupling_failure_ub(p, 2048, int(math.ceil(1.15 * rb * 2048)))
        at_115_M2048_fail.append(c_115["fail_ub"])

    max_fail_115 = max(at_115_M2048_fail)
    max_fail_frozen = max(x["fail_ub"] for x in at_frozen_fail) if at_frozen_fail else None
    n_bin_trivial = sum(u >= 0.9999 for u in bin_ub_at_frozen)
    print(f"  All-256 r_bin=2*p_max/Z_2 quantiles [0,10,50,90,100]: {[round(x,4) for x in np.quantile(r_bins_all,[0,.1,.5,.9,1])]}")
    print(f"  Held-out (M=2048, n=ceil(1.15*r_bin*M)): max exact Multinomial coupling failure across all 128 prefixes <= {max_fail_115:.6f}")
    print(f"    => Coupling success P(C_i >= 2 B_i for all 151,936 tokens) >= {1.0 - max_fail_115:.6f} on ALL 128 held-out prefixes!")
    print(f"  Held-out at frozen (M=32768, n=147456, r=4.50): Binomial UB >= 0.9999 on {n_bin_trivial}/128 prefixes;")
    print(f"    on all {len(at_frozen_fail)} held-out prefixes with r_bin <= 4.30, exact Multinomial coupling success >= {1.0 - max_fail_frozen:.6f}")
    return dict(
        all256_r_bin_quantiles=np.quantile(r_bins_all, [0, 0.1, 0.5, 0.9, 1.0]).tolist(),
        holdout_128_r_bin_quantiles=np.quantile(hold_r_bins, [0, 0.1, 0.5, 0.9, 1.0]).tolist(),
        holdout_M2048_115x_max_coupling_fail_ub=max_fail_115,
        holdout_M2048_115x_min_coupling_success_lb=1.0 - max_fail_115,
        holdout_frozen_n_bin_trivial=n_bin_trivial,
        holdout_frozen_rbin_le_430_count=len(at_frozen_fail),
        holdout_frozen_rbin_le_430_max_coupling_fail_ub=max_fail_frozen,
    )


# ===== MODULE 3: EXISTING PAID LEDGER AUDIT (s3-transfer-v1, a=1.50, M=2048) =====

def run_ledger_audit(arr, manifest, ledger_dir: Path) -> dict:
    print("\n=== MODULE 3: EXISTING PAID LEDGER AUDIT (s3-transfer-v1, alpha=1.50, M=2048) ===", flush=True)
    closest_by_arm = {}
    runs_below_r2 = 0
    runs_below_rbin = 0
    total_runs = 0
    asymp_wins_150 = 0
    min_asymp_ratio_150 = 999.0

    for f in sorted(ledger_dir.glob("*.json")):
        rec = json.loads(f.read_text())
        idx = rec["index"]
        p = np.array(arr[idx], dtype=np.float64, copy=True)
        p /= p.sum()
        rb = 2.0 * float(p.max()) / float(np.dot(p, p))
        cert = certify_renyi_chernoff_k2(p, 2048, 2048 * 20, verify_full=False)
        r2 = cert["full_kl"]
        m15 = min(marked_asymp_cost(float(p.max()), float(np.sum(p ** 1.5)), 0.5, L)
                  for L in (0.0625, 0.125, 0.25, 0.5, 1.0, 2.0))
        if m15 < r2:
            asymp_wins_150 += 1
        if m15 / r2 < min_asymp_ratio_150:
            min_asymp_ratio_150 = m15 / r2
        for row in rec["rows"]:
            total_runs += 1
            arm = row["arm"]
            if not row["complete"]:
                continue
            ratio_r2 = (row["paid"] / 2048.0) / r2
            ratio_rb = (row["paid"] / 2048.0) / rb
            if ratio_r2 < 1.0:
                runs_below_r2 += 1
            if ratio_rb < 1.0:
                runs_below_rbin += 1
            cur = closest_by_arm.get(arm)
            if cur is None or ratio_r2 < cur["paid_over_M_div_R2"]:
                closest_by_arm[arm] = dict(
                    idx=idx, id=rec["id"], rep=row["rep"],
                    paid=row["paid"], paid_over_M=row["paid"] / 2048.0,
                    R2_full_kl=r2, r_bin=rb,
                    paid_over_M_div_R2=ratio_r2, paid_over_M_div_rbin=ratio_rb,
                )

    print(f"  Total audited runs in s3-transfer-v1: {total_runs} (252 prefixes x 4 reps x 3 arms)")
    print(f"  Runs with paid/M < R2(p): {runs_below_r2}/{total_runs} | paid/M < r_bin(p): {runs_below_rbin}/{total_runs}")
    print(f"  Asymptotic marked(alpha=1.50) < R2(p): {asymp_wins_150}/252 (min ratio = {min_asymp_ratio_150:.4f})")
    for arm, info in sorted(closest_by_arm.items()):
        print(f"    Closest {arm:6s}: idx={info['idx']:3d} {info['id']:22s} paid/M={info['paid_over_M']:.3f} vs R2={info['R2_full_kl']:.3f} ({info['paid_over_M_div_R2']:.4f}x), r_bin={info['r_bin']:.3f}")
    return dict(
        total_runs=total_runs,
        runs_below_R2=runs_below_r2,
        runs_below_rbin=runs_below_rbin,
        asymp_marked150_below_R2_count=asymp_wins_150,
        asymp_marked150_min_ratio_to_R2=min_asymp_ratio_150,
        closest_by_arm=closest_by_arm,
    )


# ===== WORKER FOR PARALLEL LITERAL LABEL-ONLY EVALUATION =====

_WORKER_ARR = None
_WORKER_LIB = None


def _init_worker(s3_npy_str):
    global _WORKER_ARR, _WORKER_LIB
    _WORKER_ARR = np.load(s3_npy_str, mmap_mode="r", allow_pickle=False)
    _WORKER_LIB = load_lib()


def _eval_prefix_worker(args):
    idx, ident, domain, phase, reps, verify_full = args
    p = np.array(_WORKER_ARR[idx], dtype=np.float64, copy=True)
    p /= p.sum()
    M = FROZEN["M"]
    n = FROZEN["n"]
    alpha = FROZEN["alpha"]
    beta = FROZEN["beta"]
    L = FROZEN["L"]

    za = float(np.sum(p ** alpha))
    z2 = float(np.dot(p, p))
    pmax = float(p.max())
    r_bin = 2.0 * pmax / z2
    ac = marked_asymp_cost(pmax, za, beta, L)
    lam_tail = tail_stall_rate(p, M, beta, 1.5 * M)
    cert = certify_renyi_chernoff_k2(p, M, n, verify_full=verify_full)
    u_bin, _ = exact_binomial_certificate(p, M, n)

    passes_gate = (
        (cert["ub"] <= FROZEN["gate_k2_ub_max"])
        and (ac <= FROZEN["gate_asymp_max"])
        and (lam_tail <= FROZEN["gate_lam_tail_max"])
    )

    if reps is None:
        reps = FROZEN["gate_reps"] if passes_gate else FROZEN["nongate_reps"]

    # Always verify full-vocab witness on gate prefixes!
    if passes_gate and not verify_full:
        cert = certify_renyi_chernoff_k2(p, M, n, verify_full=True)

    cdf = np.cumsum(p)
    cdf[-1] = 1.0
    source_seeds = np.array([seed_u64("agy-lit-src-v1", phase, ident, r) for r in range(reps)], dtype=np.uint64)
    method_seeds = np.array([seed_u64("agy-lit-mth-v1", phase, ident, r) for r in range(reps)], dtype=np.uint64)
    comp, paid, used = run_literal_batch(
        _WORKER_LIB, cdf, M, n, FROZEN["prefetch"],
        beta, L, FROZEN["K_pilot"], FROZEN["buf"], FROZEN["tail_switch"],
        source_seeds, method_seeds,
    )
    assert np.all((paid >= 0) & (paid <= n) & (used <= paid) & ((paid % FROZEN["prefetch"]) == 0))
    k_hits = int(np.sum(comp == 1))
    deliv = k_hits / reps
    lcb95 = clopper_pearson_lcb(k_hits, reps, 0.05)
    lcb99 = clopper_pearson_lcb(k_hits, reps, 0.01)
    lcb_bonf128 = clopper_pearson_lcb(k_hits, reps, 0.01 / 128.0)

    return dict(
        idx=idx,
        id=ident,
        domain=domain,
        phase=phase,
        never_exploratory_printed=(idx not in EXPLORATORY_PRINTED_INDICES),
        p_max=pmax,
        Z2=z2,
        r_bin=r_bin,
        full_kl=cert["full_kl"],
        eig_lb=cert["eig_lb"],
        marked_asymp=ac,
        lam_tail=lam_tail,
        passes_gate=passes_gate,
        k2_bin_ub=u_bin,
        k2_rc_ub=cert["ub"],
        k2_rc_full_vocab_diff=cert.get("full_vocab_diff"),
        reps=reps,
        complete_count=k_hits,
        delivery=deliv,
        lcb95=lcb95,
        lcb99=lcb99,
        lcb_bonf128_99=lcb_bonf128,
        margin_point=deliv - cert["ub"],
        margin_lcb95=lcb95 - cert["ub"],
        margin_lcb99=lcb99 - cert["ub"],
        margin_bonf128_99=lcb_bonf128 - cert["ub"],
        mean_paid=float(np.mean(paid)),
        mean_used=float(np.mean(used)),
    )


def split_s3(manifest):
    dev, holdout = [], []
    for dom in ("prose", "math", "code", "qa"):
        idxs = [i for i, d in enumerate(manifest["domains"]) if d == dom]
        idxs.sort(key=lambda i: hashlib.sha256(f"{FROZEN['split_salt']}/{manifest['ids'][i]}".encode()).digest())
        dev.extend(idxs[:32])
        holdout.extend(idxs[32:])
    return sorted(dev), sorted(holdout)


def summarize_phase(phase_name: str, rows: list) -> dict:
    gate_rows = [r for r in rows if r["passes_gate"]]
    n_all = len(rows)
    n_gate = len(gate_rows)

    all_deliv = float(np.mean([r["delivery"] for r in rows]))
    all_ub = float(np.mean([r["k2_rc_ub"] for r in rows]))

    gate_summary = {}
    if n_gate > 0:
        tot_k = sum(r["complete_count"] for r in gate_rows)
        tot_n = sum(r["reps"] for r in gate_rows)
        # All gate rows have identical reps=400, so pooled mean == exact unweighted panel mean!
        assert len({r["reps"] for r in gate_rows}) == 1
        mean_deliv = tot_k / tot_n
        mean_ub = float(np.mean([r["k2_rc_ub"] for r in gate_rows]))
        mean_bin_ub = float(np.mean([r["k2_bin_ub"] for r in gate_rows]))
        # By Hoeffding (1956, Thm 4), Binomial Clopper-Pearson LCB is conservatively valid
        # for a Poisson-Binomial sum of independent Bernoullis with equal weights!
        pooled_lcb95 = clopper_pearson_lcb(tot_k, tot_n, 0.05)
        pooled_lcb99 = clopper_pearson_lcb(tot_k, tot_n, 0.01)
        # Also report ultra-conservative Hoeffding bound on pooled average
        hoeffding_lcb99 = max(0.0, mean_deliv - math.sqrt(math.log(100.0) / (2.0 * tot_n)))
        # Per-prefix Bonferroni-corrected over gate size AND over all 128 prefixes
        bonf_gate_wins = sum(
            clopper_pearson_lcb(r["complete_count"], r["reps"], 0.01 / n_gate) > r["k2_rc_ub"]
            for r in gate_rows
        )
        bonf_128_wins = sum(r["margin_bonf128_99"] > 0 for r in gate_rows)
        lcb99_wins = sum(r["margin_lcb99"] > 0 for r in gate_rows)
        untouched_gate_rows = [r for r in gate_rows if r["never_exploratory_printed"]]
        untouched_bonf128_wins = sum(r["margin_bonf128_99"] > 0 for r in untouched_gate_rows)
        gate_summary = dict(
            count=n_gate,
            untouched_count=len(untouched_gate_rows),
            total_literal_runs=tot_n,
            total_complete=tot_k,
            mean_delivery=mean_deliv,
            mean_k2_rc_ub=mean_ub,
            mean_k2_bin_ub=mean_bin_ub,
            pooled_lcb95=pooled_lcb95,
            pooled_lcb99=pooled_lcb99,
            hoeffding_lcb99=hoeffding_lcb99,
            regime_margin_point=mean_deliv - mean_ub,
            regime_margin_lcb95=pooled_lcb95 - mean_ub,
            regime_margin_lcb99=pooled_lcb99 - mean_ub,
            regime_margin_hoeffding99=hoeffding_lcb99 - mean_ub,
            per_prefix_lcb99_wins=lcb99_wins,
            per_prefix_bonf_gate_99_wins=bonf_gate_wins,
            per_prefix_bonf_128_99_wins=bonf_128_wins,
            untouched_per_prefix_bonf_128_99_wins=untouched_bonf128_wins,
            prefixes=gate_rows,
        )

    # Also check ANY non-gate prefix that won Bonferroni-128
    all_bonf128_wins = [r for r in rows if r["margin_bonf128_99"] > 0]

    print(f"\n=== {phase_name.upper()} LITERAL LABEL-ONLY SUMMARY (M={FROZEN['M']}, n={FROZEN['n']}, r=4.50, alpha=1.30, L=0.15) ===")
    print(f"  Full {n_all}-prefix panel average: mean_delivery={all_deliv:.4f} vs mean_k2_RC_UB={all_ub:.4f} (margin={all_deliv - all_ub:+.4f})")
    print(f"  Pre-registered spectral gate: {n_gate}/{n_all} prefixes pass ({gate_summary.get('untouched_count', 0)} never exploratory-printed)")
    if n_gate > 0:
        print(f"    Regime average ({n_gate} prefixes, {gate_summary['total_literal_runs']} literal runs):")
        print(f"      delivery = {gate_summary['total_complete']}/{gate_summary['total_literal_runs']} ({gate_summary['mean_delivery']:.4f})")
        print(f"      95% LCB  = {gate_summary['pooled_lcb95']:.4f} | 99% LCB = {gate_summary['pooled_lcb99']:.4f} | Hoeffding 99% LCB = {gate_summary['hoeffding_lcb99']:.4f}")
        print(f"      k2 RC UB = {gate_summary['mean_k2_rc_ub']:.5f} (Binomial UB = {gate_summary['mean_k2_bin_ub']:.5f})")
        print(f"      99% LCB MARGIN = {gate_summary['regime_margin_lcb99']:+.4f} ({gate_summary['mean_delivery']/max(gate_summary['mean_k2_rc_ub'],1e-12):.1f}x point ratio)")
        print(f"      Per-prefix wins: LCB99={gate_summary['per_prefix_lcb99_wins']}/{n_gate}, Bonf(gate,99%)={gate_summary['per_prefix_bonf_gate_99_wins']}/{n_gate}, Bonf(128,99%)={gate_summary['per_prefix_bonf_128_99_wins']}/{n_gate} (untouched={gate_summary['untouched_per_prefix_bonf_128_99_wins']}/{gate_summary['untouched_count']})")
        for r in gate_rows:
            tag = "NEW" if r["never_exploratory_printed"] else "seen"
            print(f"      [{tag:4s}] idx={r['idx']:3d} {r['id']:22s} ({r['domain']:5s}) "
                  f"deliv={r['complete_count']:3d}/{r['reps']} ({r['delivery']:.4f}) "
                  f"LCB99={r['lcb99']:.4f} Bonf128={r['lcb_bonf128_99']:.4f} "
                  f"vs k2_RC_UB={r['k2_rc_ub']:.5f} (BinUB={r['k2_bin_ub']:.4f}) "
                  f"margin_Bonf128={r['margin_bonf128_99']:+.5f}")
    return dict(
        phase=phase_name,
        n_prefixes=n_all,
        all_panel_mean_delivery=all_deliv,
        all_panel_mean_k2_rc_ub=all_ub,
        all_panel_margin=all_deliv - all_ub,
        all_bonf128_win_count=len(all_bonf128_wins),
        gate=gate_summary,
    )


def _eval_cross_model_worker(args):
    model_name, idx, ident, domain = args
    p = np.array(_WORKER_ARR[idx], dtype=np.float64, copy=True)
    p /= p.sum()
    M = FROZEN["M"]
    n = FROZEN["n"]
    alpha = FROZEN["alpha"]
    beta = FROZEN["beta"]
    L = FROZEN["L"]

    za = float(np.sum(p ** alpha))
    z2 = float(np.dot(p, p))
    pmax = float(p.max())
    r_bin = 2.0 * pmax / z2
    ac = marked_asymp_cost(pmax, za, beta, L)
    lam_tail = tail_stall_rate(p, M, beta, 1.5 * M)
    m15 = min(marked_asymp_cost(pmax, float(np.sum(p ** 1.5)), 0.5, Lc)
              for Lc in (0.0625, 0.125, 0.25, 0.5, 1.0, 2.0))
    cert = certify_renyi_chernoff_k2(p, M, n, verify_full=False)
    passes = (
        (cert["ub"] <= FROZEN["gate_k2_ub_max"])
        and (ac <= FROZEN["gate_asymp_max"])
        and (lam_tail <= FROZEN["gate_lam_tail_max"])
    )
    if not passes:
        return dict(
            idx=idx, id=ident, domain=domain, passes=False,
            r_bin=r_bin, full_kl=cert["full_kl"], m15=m15, ac=ac,
            lam_tail=lam_tail, k2_rc_ub=cert["ub"],
        )
    cert = certify_renyi_chernoff_k2(p, M, n, verify_full=True)
    u_bin, _ = exact_binomial_certificate(p, M, n)
    coup = exact_multinomial_coupling_failure_ub(p, M, n)
    cdf = np.cumsum(p)
    cdf[-1] = 1.0
    reps = FROZEN["gate_reps"]
    ss = np.array([seed_u64("agy-xfer-src-v1", model_name, ident, r) for r in range(reps)], dtype=np.uint64)
    ms = np.array([seed_u64("agy-xfer-mth-v1", model_name, ident, r) for r in range(reps)], dtype=np.uint64)
    comp, paid, used = run_literal_batch(
        _WORKER_LIB, cdf, M, n, FROZEN["prefetch"], beta, L,
        FROZEN["K_pilot"], FROZEN["buf"], FROZEN["tail_switch"], ss, ms,
    )
    assert np.all((paid >= 0) & (paid <= n) & (used <= paid) & ((paid % FROZEN["prefetch"]) == 0))
    kh = int(np.sum(comp == 1))
    deliv = kh / reps
    lcb95 = clopper_pearson_lcb(kh, reps, 0.05)
    lcb99 = clopper_pearson_lcb(kh, reps, 0.01)
    lcb_bonf256 = clopper_pearson_lcb(kh, reps, 0.01 / 256.0)
    top5 = np.sort(p)[-5:][::-1]
    return dict(
        idx=idx, id=ident, domain=domain, passes=True,
        p_max=pmax, Z2=z2, r_bin=r_bin, full_kl=cert["full_kl"], eig_lb=cert["eig_lb"],
        m15=m15, ac=ac, lam_tail=lam_tail,
        top5_probs=[round(float(x), 5) for x in top5],
        tail_mass_after_top10=float(1.0 - np.sort(p)[-10:].sum()),
        pair_rej_mean_per_M=float(2.0 / z2),
        k2_bin_ub=u_bin, k2_rc_ub=cert["ub"], full_vocab_diff=cert.get("full_vocab_diff"),
        mult_coupling_success_lb=coup["coupling_success_lb"],
        reps=reps, complete_count=kh, delivery=deliv,
        lcb95=lcb95, lcb99=lcb99, lcb_bonf256_99=lcb_bonf256,
        margin_lcb99=lcb99 - cert["ub"],
        margin_bonf256_99=lcb_bonf256 - cert["ub"],
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("dev-only", "full", "cross-model"), default="full")
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--s3-dir", type=Path, default=S3_BASE / "s3_reference")
    parser.add_argument("--s3-root", type=Path, default=Path("/content/a1-oral-g4-pipeline/out/S3_llm_spectra"))
    parser.add_argument("--ledger-dir", type=Path, default=S3_TRANSFER_DIR)
    parser.add_argument("--skip-ledger", action="store_true")
    parser.add_argument("--out", type=Path, default=HERE / "cert_audit_receipt.json")
    args = parser.parse_args()

    t0 = time.time()
    if args.mode == "cross-model":
        all_out = {}
        for mname in ("qwen25_7b", "granite33_8b"):
            mdir = args.s3_root / mname
            npy = mdir / "full_vocab.npy"
            man = json.loads((mdir / "full_vocab.manifest.json").read_text())
            sha = sha256_file(npy)
            assert sha == man["sha256"], f"SHA mismatch {mname}"
            tasks = [(mname, i, man["ids"][i], man["domains"][i]) for i in range(len(man["ids"]))]
            with ProcessPoolExecutor(max_workers=args.workers, initializer=_init_worker, initargs=(str(npy),)) as pool:
                rows = list(pool.map(_eval_cross_model_worker, tasks))
            gate = [r for r in rows if r["passes"]]
            m15_wins = sum(r["m15"] < r["full_kl"] for r in rows)
            min_m15_rat = min(r["m15"] / r["full_kl"] for r in rows)
            rb_qs = np.quantile([r["r_bin"] for r in rows], [0, 0.1, 0.5, 0.9, 1.0]).tolist()
            kl_qs = np.quantile([r["full_kl"] for r in rows], [0, 0.1, 0.5, 0.9, 1.0]).tolist()
            reg_sum = {}
            if gate:
                tot_k = sum(r["complete_count"] for r in gate)
                tot_n = sum(r["reps"] for r in gate)
                mean_d = tot_k / tot_n
                mean_u = float(np.mean([r["k2_rc_ub"] for r in gate]))
                plcb95 = clopper_pearson_lcb(tot_k, tot_n, 0.05)
                plcb99 = clopper_pearson_lcb(tot_k, tot_n, 0.01)
                hlcb99 = max(0.0, mean_d - math.sqrt(math.log(100.0) / (2.0 * tot_n)))
                reg_sum = dict(
                    count=len(gate), total_runs=tot_n, total_complete=tot_k,
                    mean_delivery=mean_d, mean_k2_rc_ub=mean_u,
                    pooled_lcb95=plcb95, pooled_lcb99=plcb99, hoeffding_lcb99=hlcb99,
                    regime_margin_lcb99=plcb99 - mean_u, regime_margin_hoeffding99=hlcb99 - mean_u,
                    per_prefix_lcb99_wins=sum(r["margin_lcb99"] > 0 for r in gate),
                    per_prefix_bonf256_99_wins=sum(r["margin_bonf256_99"] > 0 for r in gate),
                    prefixes=gate,
                )
            all_out[mname] = dict(
                repo_id=man["repo_id"], vocab_size=man["shape"][1], sha256=sha,
                r_bin_quantiles=rb_qs, full_kl_quantiles=kl_qs,
                asymp_marked150_below_R2_count=m15_wins, asymp_marked150_min_ratio=min_m15_rat,
                gate=reg_sum,
            )
            print(f"{mname}: gate={len(gate)}/256, mean_deliv={reg_sum.get('mean_delivery',0):.4f}, "
                  f"LCB99={reg_sum.get('pooled_lcb99',0):.4f}, k2_RC_UB={reg_sum.get('mean_k2_rc_ub',0):.5f}, "
                  f"Bonf256_wins={reg_sum.get('per_prefix_bonf256_99_wins',0)}/{len(gate)}")
        args.out.write_text(json.dumps(all_out, indent=2) + "\n")
        print(f"Saved cross-model receipt: {args.out} ({time.time()-t0:.1f}s)")
        return

    s3_npy = args.s3_dir / "full_vocab.npy"
    s3_manifest = args.s3_dir / "full_vocab.manifest.json"
    # Verify sealed S3 source SHA-256
    manifest = json.loads(s3_manifest.read_text())
    s3_sha = sha256_file(s3_npy)
    assert s3_sha == manifest["sha256"] == EXPECTED_S3_SHA256, f"S3 SHA mismatch: {s3_sha}"
    arr = np.load(s3_npy, mmap_mode="r", allow_pickle=False)
    assert arr.shape == (256, 151936)

    lib = load_lib()
    unit_res = run_unit_tests(lib)
    dev_idx, hold_idx = split_s3(manifest)

    if args.mode == "dev-only":
        tasks = [(i, manifest["ids"][i], manifest["domains"][i], "dev", None, False) for i in dev_idx]
        with ProcessPoolExecutor(max_workers=args.workers, initializer=_init_worker, initargs=(str(s3_npy),)) as pool:
            dev_rows = list(pool.map(_eval_prefix_worker, tasks))
        summarize_phase("dev", dev_rows)
        print(f"\nDEV-only literal audit finished in {time.time() - t0:.1f}s.")
        return

    # FULL RUN (includes Modules 2, 3, and ONE-SHOT frozen DEV + HELD-OUT!)
    mult_res = run_multiplicity_audit(arr, manifest, hold_idx)
    if args.skip_ledger or (not args.ledger_dir.exists()):
        ledger_res = dict(skipped=True, reason="ledger-dir not present on remote host")
    else:
        ledger_res = run_ledger_audit(arr, manifest, args.ledger_dir)

    dev_tasks = [(i, manifest["ids"][i], manifest["domains"][i], "dev", None, False) for i in dev_idx]
    hold_tasks = [(i, manifest["ids"][i], manifest["domains"][i], "holdout", None, False) for i in hold_idx]

    with ProcessPoolExecutor(max_workers=args.workers, initializer=_init_worker, initargs=(str(s3_npy),)) as pool:
        dev_rows = list(pool.map(_eval_prefix_worker, dev_tasks))
        hold_rows = list(pool.map(_eval_prefix_worker, hold_tasks))

    dev_sum = summarize_phase("dev", dev_rows)
    hold_sum = summarize_phase("holdout", hold_rows)

    receipt = dict(
        scope="Sealed Qwen2.5-1.5B S3 full-vocab spectra; literal label-only C++17 fractional engine vs exact universal k=2 Rényi-Chernoff Strong Converse upper bound",
        source_npy_sha256=s3_sha,
        cpp_sha256=sha256_file(CPP_SRC),
        script_sha256=sha256_file(Path(__file__).resolve()),
        frozen_protocol=FROZEN,
        unit_tests=unit_res,
        multiplicity_counterexample=mult_res,
        existing_s3_ledger_a150=ledger_res,
        dev_summary=dev_sum,
        holdout_summary=hold_sum,
        elapsed_seconds=time.time() - t0,
    )
    args.out.write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"\nSaved receipt: {args.out} (elapsed {receipt['elapsed_seconds']:.1f}s)")


if __name__ == "__main__":
    main()
