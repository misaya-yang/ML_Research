#!/usr/bin/env python3
"""Exact underflow-free log-space Neyman-Pearson ROC and zero-MC whole-batch TV
for the Local-Fisher vs Global-KL finite-budget bridge (binary and ternary).

Reproduces: script/receipts/local_global_bridge_receipt.json
Dependencies: numpy, scipy (runs on CPU in ~8s with ProcessPoolExecutor).
"""
import hashlib
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.stats import binom, norm


def escort(p: float, alpha: float) -> float:
    pa = p ** alpha
    pb = (1.0 - p) ** alpha
    return pa / (pa + pb)


def fisher_ratio_bin(p: float, alpha: float) -> float:
    q = escort(p, alpha)
    return (alpha ** 2) * q * (1.0 - q) / (p * (1.0 - p))


def kl_ratio_bin(p: float, alpha: float) -> float:
    if abs(p - 0.5) < 1e-12:
        return alpha ** 2
    q = escort(p, alpha)
    return alpha * (2.0 * q - 1.0) / (2.0 * p - 1.0)


def log_cumadd(log_x: np.ndarray) -> np.ndarray:
    """Exact log cumulative sum without float64 underflow."""
    out = np.empty_like(log_x)
    cur = -np.inf
    for i in range(len(log_x)):
        v = log_x[i]
        if cur == -np.inf:
            cur = v
        elif v == -np.inf:
            pass
        elif cur >= v:
            cur = cur + math.log1p(math.exp(v - cur))
        else:
            cur = v + math.log1p(math.exp(cur - v))
        out[i] = cur
    return out


def log_roc_bound_from_logpmfs(log_Pp, log_Pr, log_Qp, log_Qr, increasing_lr=True):
    """Exact underflow-free NP ROC delivery upper bound:
    min_k [ 1 - Qp(A_k) + ROC(Pp, Pr; Qr(A_k)) ].
    """
    if increasing_lr:
        lP, lR = log_Pp[::-1], log_Pr[::-1]
        lQp_ord, lQr_ord = log_Qp[::-1], log_Qr[::-1]
    else:
        lP, lR = log_Pp, log_Pr
        lQp_ord, lQr_ord = log_Qp, log_Qr

    log_cdf_R = log_cumadd(lR)
    log_cdf_P = log_cumadd(lP)
    log_u = log_cumadd(lQp_ord)
    log_v = log_cumadd(lQr_ord)
    log_1mu = np.empty_like(log_u)
    rev_other = log_cumadd(lQp_ord[::-1])[::-1]
    log_1mu[:-1] = rev_other[1:]
    log_1mu[-1] = -np.inf

    best_ub = 1.0
    best_k = -1
    best_log_1mu = 0.0
    best_log_v = 0.0
    best_log_w = 0.0
    Lraw = len(lP)

    for k in range(len(log_u)):
        lv = log_v[k]
        idx = int(np.searchsorted(log_cdf_R, lv, side="left"))
        if idx >= Lraw:
            lw = 0.0
        elif idx == 0:
            lw = min(0.0, lv - lR[0] + lP[0])
        else:
            prev_R = log_cdf_R[idx - 1]
            prev_P = log_cdf_P[idx - 1]
            if lv <= prev_R:
                lw = prev_P
            else:
                log_rem = lv + math.log(-math.expm1(prev_R - lv))
                log_frac = min(0.0, log_rem - lR[idx])
                log_add = log_frac + lP[idx]
                if prev_P >= log_add:
                    lw = prev_P + math.log1p(math.exp(log_add - prev_P))
                else:
                    lw = log_add + math.log1p(math.exp(prev_P - log_add))
                lw = min(0.0, lw)

        c1 = math.exp(log_1mu[k]) if log_1mu[k] > -740 else 0.0
        c2 = math.exp(lw) if lw > -740 else 0.0
        cap = min(1.0, c1 + c2)
        if cap < best_ub:
            best_ub = cap
            best_k = k
            best_log_1mu = float(log_1mu[k])
            best_log_v = float(lv)
            best_log_w = float(lw)

    ln10 = math.log(10.0)
    return best_ub, {
        "idx_top": best_k,
        "log10_1mu": round(best_log_1mu / ln10, 3) if best_log_1mu > -1e9 else -999.0,
        "log10_Qr_A": round(best_log_v / ln10, 3),
        "log10_roc": round(best_log_w / ln10, 3),
    }


def exact_bin_roc_delivery_ub_logspace(n: int, M: int, p: float, alpha: float, r_grid=None):
    q_p = escort(p, alpha)
    log_Qp = binom.logpmf(np.arange(M + 1), M, q_p)
    log_Pp = binom.logpmf(np.arange(n + 1), n, p)
    if r_grid is None:
        r_set = sorted(
            set(
                [
                    1.0 - p, 0.5,
                    max(0.01, p - 0.35), max(0.01, p - 0.25), max(0.01, p - 0.15),
                    max(0.01, p - 0.08), max(0.01, p - 0.04), max(0.01, p - 0.02),
                    min(0.99, p + 0.02), min(0.99, p + 0.04), min(0.99, p + 0.08), min(0.99, p + 0.15),
                    0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.75, 0.85, 0.9,
                ]
            )
        )
        r_grid = [r for r in r_set if abs(r - p) > 1e-6 and 0.005 < r < 0.995]

    best_ub = 1.0
    best_info = None
    for r in r_grid:
        q_r = escort(r, alpha)
        log_Qr = binom.logpmf(np.arange(M + 1), M, q_r)
        log_Pr = binom.logpmf(np.arange(n + 1), n, r)
        ub, info = log_roc_bound_from_logpmfs(log_Pp, log_Pr, log_Qp, log_Qr, increasing_lr=(p > r))
        if ub < best_ub:
            best_ub = ub
            best_info = {"r": round(r, 4), **info}
    return best_ub, best_info


def exact_bin_whole_batch_tv(n: int, M: int, p: float, alpha: float) -> dict:
    """Zero-MC exact whole-batch joint TV(Law(Y_{1:M}), Ber(q)^M) for permutation-symmetric
    binary approximate samplers (i.i.d.-given-c family and non-i.i.d. local variance-matched transport).
    """
    q_true = escort(p, alpha)
    c = np.arange(n + 1, dtype=np.float64)
    pmf_c = binom.pmf(c, n, p)
    mask = pmf_c > 1e-16
    c_act = c[mask]
    w_act = pmf_c[mask]
    w_act /= w_act.sum()

    phat = c_act / n
    q_plug = np.where(phat <= 0.0, 0.0, np.where(phat >= 1.0, 1.0, escort(phat, alpha)))

    p_jef = (c_act + 0.5) / (n + 1.0)
    q_jef = escort(p_jef, alpha)

    p_s = np.clip(p_jef, 1e-6, 1.0 - 1e-6)
    q_s = escort(p_s, alpha)
    fp = alpha * q_s * (1.0 - q_s) / (p_s * (1.0 - p_s))
    fpp = fp * (alpha * (1.0 - 2.0 * q_s) - (1.0 - 2.0 * p_s)) / (p_s * (1.0 - p_s))
    q_debias = np.clip(q_s - 0.5 * fpp * p_s * (1.0 - p_s) / n, 0.0, 1.0)

    p_m1 = np.clip((c_act - 1.0) / (n - 1.0), 0.0, 1.0)
    p_p0 = np.clip(c_act / (n - 1.0), 0.0, 1.0)
    q_m1 = np.where(p_m1 <= 0.0, 0.0, np.where(p_m1 >= 1.0, 1.0, escort(p_m1, alpha)))
    q_p0 = np.where(p_p0 <= 0.0, 0.0, np.where(p_p0 >= 1.0, 1.0, escort(p_p0, alpha)))
    q_jk = np.clip(n * q_plug - (n - 1.0) * ((c_act * q_m1 + (n - c_act) * q_p0) / n), 0.0, 1.0)

    k = np.arange(M + 1)
    true_pmf = binom.pmf(k, M, q_true)

    def tv_iid_given_c(q_vec):
        Pmat = binom.pmf(k[None, :], M, q_vec[:, None])
        return float(0.5 * np.sum(np.abs(w_act @ Pmat - true_pmf)))

    F_hat = (alpha ** 2) * q_s * (1.0 - q_s) / (p_s * (1.0 - p_s))
    rho_hat = np.minimum(1.0, M * F_hat / n)

    edges = np.arange(M + 2, dtype=np.float64) - 0.5
    edges[0] = -1e18
    edges[-1] = 1e18
    mix_gauss = np.zeros(M + 1)
    mix_binom_tr = np.zeros(M + 1)

    for idx_c in range(len(c_act)):
        wc = w_act[idx_c]
        mu = M * q_debias[idx_c]
        sd = math.sqrt(max(1e-9, M * q_s[idx_c] * (1.0 - q_s[idx_c]) * (1.0 - rho_hat[idx_c])))
        mix_gauss += wc * np.diff(norm.cdf((edges - mu) / sd))

        m1 = max(0, min(M, int(round(M * (1.0 - rho_hat[idx_c])))))
        shift_f = (M - m1) * q_debias[idx_c]
        s_lo = int(math.floor(shift_f))
        frac = shift_f - s_lo
        if m1 == 0:
            mix_binom_tr[min(M, max(0, s_lo))] += wc * (1.0 - frac)
            mix_binom_tr[min(M, max(0, s_lo + 1))] += wc * frac
        else:
            bp = binom.pmf(np.arange(m1 + 1), m1, q_debias[idx_c])
            np.add.at(mix_binom_tr, np.clip(np.arange(m1 + 1) + s_lo, 0, M), wc * (1.0 - frac) * bp)
            np.add.at(mix_binom_tr, np.clip(np.arange(m1 + 1) + s_lo + 1, 0, M), wc * frac * bp)

    return {
        "tv_plugin": round(tv_iid_given_c(q_plug), 6),
        "tv_jeffreys": round(tv_iid_given_c(q_jef), 6),
        "tv_debiased_iid": round(tv_iid_given_c(q_debias), 6),
        "tv_jackknife_iid": round(tv_iid_given_c(q_jk), 6),
        "tv_local_gauss_transport": round(float(0.5 * np.sum(np.abs(mix_gauss - true_pmf))), 6),
        "tv_local_binom_transport": round(float(0.5 * np.sum(np.abs(mix_binom_tr - true_pmf))), 6),
    }


def eval_one_point(args):
    p, alpha, n, ratio = args
    M = max(4, int(round(n / ratio)))
    ub, info = exact_bin_roc_delivery_ub_logspace(n, M, p, alpha)
    tvs = exact_bin_whole_batch_tv(n, M, p, alpha)
    return {
        "p": p,
        "alpha": alpha,
        "q": round(escort(p, alpha), 6),
        "fisher_ratio": round(fisher_ratio_bin(p, alpha), 4),
        "kl_ratio": round(kl_ratio_bin(p, alpha), 4),
        "n": n,
        "M": M,
        "n_over_M": round(n / M, 4),
        "exact_delivery_UB": round(ub, 8),
        "exact_best_rival": info,
        **tvs,
    }


def eval_ternary_logspace():
    p = np.array([0.75, 0.15, 0.10])
    r = np.array([0.15, 0.75, 0.10])
    alpha = 2.75
    qp = p ** alpha
    qp /= qp.sum()
    qr = r ** alpha
    qr /= qr.sum()
    kl_ratio = float(np.sum(qp * np.log(qp / qr)) / np.sum(p * np.log(p / r)))
    s_p = qp[0] / (qp[0] + qp[1])
    s_r = qr[0] / (qr[0] + qr[1])

    def log_pmf_L(N_tot, p2, s_cond):
        l_n2 = binom.logpmf(np.arange(N_tot + 1), N_tot, p2)
        res = np.full(2 * N_tot + 1, -np.inf)
        for n2 in range(N_tot + 1):
            m = N_tot - n2
            j = np.arange(m + 1)
            idx = 2 * j - m + N_tot
            res[idx] = np.logaddexp(res[idx], l_n2[n2] + binom.logpmf(j, m, s_cond))
        return res

    out = []
    for n, M in [(256, 64), (512, 128), (1024, 256), (2048, 512), (4096, 1024)]:
        lPp = log_pmf_L(n, 0.10, 5.0 / 6.0)
        lPr = log_pmf_L(n, 0.10, 1.0 / 6.0)
        lQp = log_pmf_L(M, qp[2], s_p)
        lQr = log_pmf_L(M, qr[2], s_r)
        ub3, info3 = log_roc_bound_from_logpmfs(lPp, lPr, lQp, lQr, increasing_lr=True)
        out.append(
            {
                "n": n,
                "M": M,
                "n_over_M": round(n / M, 2),
                "kl_ratio_swapped": round(kl_ratio, 4),
                "exact_delivery_UB": round(ub3, 8),
                "roc_info": info3,
            }
        )
    return out


def main():
    t0 = time.time()
    ub_chk, _ = exact_bin_roc_delivery_ub_logspace(64, 32, 0.5, 2.75, r_grid=[0.75])
    assert 0.14750 < ub_chk < 0.14751, f"Sanity 1 failed: {ub_chk}"
    ub_fair_ok, _ = exact_bin_roc_delivery_ub_logspace(4096, 410, 0.5, 2.75)
    assert ub_fair_ok > 0.95, f"Sanity 2 failed: {ub_fair_ok}"

    tasks = []
    for n in (128, 256, 512, 1024, 2048, 4096, 8192):
        for ratio in (1.5, 2.0, 2.5, 3.0, 3.5, 4.0):
            tasks.append((0.8, 2.75, n, ratio))
    for n in (256, 1024, 4096, 8192):
        for ratio in (3.0, 3.5, 4.0, 4.5):
            tasks.append((0.7, 2.75, n, ratio))
    for n in (256, 1024, 4096):
        for ratio in (4.0, 6.0, 8.0, 10.0):
            tasks.append((0.5, 2.75, n, ratio))
    for n in (256, 1024, 4096, 8192):
        for ratio in (1.25, 1.45, 1.60, 2.0):
            tasks.append((0.85, 1.5, n, ratio))

    workers = min(os.cpu_count() or 4, len(tasks))
    with ProcessPoolExecutor(max_workers=workers) as ex:
        bin_rows = list(ex.map(eval_one_point, tasks))
    tern_rows = eval_ternary_logspace()

    receipt = {
        "meta": {
            "roc_sanity_p05_r075_n64_M32": round(ub_chk, 10),
            "fair_control_n4096_M410": round(ub_fair_ok, 6),
            "elapsed_s": round(time.time() - t0, 2),
        },
        "binary_grid": bin_rows,
        "ternary_check": tern_rows,
    }
    out_path = sys.argv[1] if len(sys.argv) > 1 else "local_global_bridge_repro.json"
    with open(out_path, "w") as f:
        json.dump(receipt, f, indent=2)
    print(f"Wrote {out_path} in {time.time() - t0:.2f}s, sha256={hashlib.sha256(open(out_path, 'rb').read()).hexdigest()}")


if __name__ == "__main__":
    main()
