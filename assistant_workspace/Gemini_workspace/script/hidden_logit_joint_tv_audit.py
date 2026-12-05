#!/usr/bin/env python3
"""
48-Core Colab CPU Audit (ZERO GPU):
  Module 1: Exactness unit tests (marginal & pair chi2, 256k outputs) for C++17
            interleaved_image_wald (alpha=2.75, alpha=1.50) and cftp_mendo (ICLR #31517 §8).
  Module 2: Zipf(theta) hard-budget minimax rate verification (Theorem Z):
            truncated Image-Wald exact abstention TV = P(T>n) vs split-sample unbiased
            full-support TV lower bounds of plugin / factorial / jackknife across
            5 (alpha, theta) regimes (covering rho<1, rho=1, rho>1) and n in [64..8192].
  Module 3: Real 3-Family LLM Full-Vocab True TV Frontier (UNFILTERED stratified 64 prefixes
            per model = 192 prefixes across Qwen2.5-7B, Granite-3.3-8B, Mistral-7B-v0.3;
            EXACT SAME TARGET q_2.75, ZERO oracle gating, ZERO split-half reference noise):
      3a. M=1 marginal full-vocab TV (n in {64, 256, 1024, 4096}):
          Image-Wald vs ICLR §8 CFTP+Mendo vs plugin / factorial / jackknife.
      3b. M-output JOINT TV separation (M in {32, 128}, n in {2048, 4096, 8192, 16384}):
          Truncated Image-Wald FULL joint TV UPPER bound P(T_M > n) vs ICLR §8 CFTP+Mendo
          vs exact Rao-Blackwellized de Finetti mixture LOWER bound on FULL joint TV
          of single-fit plugin / factorial / jackknife (top-1 Binomial count overdispersion).
"""
import argparse
import ctypes
import hashlib
import json
import math
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import binom, chi2

HERE = Path(__file__).resolve().parent
CPP_SRC = HERE / "wald_zipf_tv.cpp"
SO_PATH = HERE / "wald_zipf_tv.so"

MODEL_SPECS = {
    "qwen25_7b": (
        Path("/content/a1-oral-g4-pipeline/out/S3_llm_spectra/qwen25_7b"),
        "d5e8cb08fe7ba873e5d11c3b12991e367fe510c44316462af75f835db5b13e2e",
    ),
    "granite33_8b": (
        Path("/content/a1-oral-g4-pipeline/out/S3_llm_spectra/granite33_8b"),
        "cc04ccffa8c59265f18df0c597240ab788637348e301594f1db25c9e992c6fd4",
    ),
    "mistral7b_v03": (
        Path("/content/a1-oral-g4-pipeline/out/S6_mistral_transfer/mistral7b_v03"),
        "808516efd23a0bc211b7815c95b768235ca7b75a15d0af5297298b5225f454c5",
    ),
}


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
        subprocess.run(
            ["c++", "-std=c++17", "-O3", "-fPIC", "-shared", str(CPP_SRC), "-o", str(SO_PATH)],
            check=True,
        )
    return SO_PATH


def load_lib():
    so = compile_cpp()
    lib = ctypes.CDLL(str(so))
    c_dp = ctypes.POINTER(ctypes.c_double)
    c_u64p = ctypes.POINTER(ctypes.c_uint64)
    c_i32p = ctypes.POINTER(ctypes.c_int32)
    c_i64p = ctypes.POINTER(ctypes.c_int64)

    lib.run_image_wald_one.argtypes = [
        c_dp, ctypes.c_int32, ctypes.c_int32, ctypes.c_int64,
        ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32,
        ctypes.c_uint64, ctypes.c_uint64, c_i64p, c_i32p,
    ]
    lib.run_image_wald_one.restype = ctypes.c_int

    lib.run_image_wald_batch.argtypes = [
        c_dp, ctypes.c_int32, ctypes.c_int32, ctypes.c_int64,
        ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32,
        ctypes.c_int32, c_u64p, c_u64p, c_i32p, c_i64p,
    ]
    lib.run_image_wald_batch.restype = None

    lib.run_cftp_mendo_one.argtypes = [
        c_dp, ctypes.c_int32, ctypes.c_int32, ctypes.c_int64,
        ctypes.c_int32, ctypes.c_int32, ctypes.c_int32,
        ctypes.c_uint64, ctypes.c_uint64, c_i64p, c_i32p,
    ]
    lib.run_cftp_mendo_one.restype = ctypes.c_int

    lib.run_cftp_mendo_batch.argtypes = [
        c_dp, ctypes.c_int32, ctypes.c_int32, ctypes.c_int64,
        ctypes.c_int32, ctypes.c_int32, ctypes.c_int32,
        ctypes.c_int32, c_u64p, c_u64p, c_i32p, c_i64p,
    ]
    lib.run_cftp_mendo_batch.restype = None

    lib.sample_approx_qhat_top1_batch.argtypes = [
        c_dp, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32,
        ctypes.c_double, ctypes.c_int32, c_u64p, c_dp, c_dp, c_dp,
    ]
    lib.sample_approx_qhat_top1_batch.restype = None

    lib.eval_m1_approx_tv_split.argtypes = [
        c_dp, c_dp, ctypes.c_int32, ctypes.c_int32,
        ctypes.c_double, ctypes.c_int32, ctypes.c_int32,
        c_u64p, c_u64p, c_dp, c_dp,
    ]
    lib.eval_m1_approx_tv_split.restype = None
    return lib


def kl_ucb_fail(miss: int, n: int, delta: float) -> float:
    """Exact binary-KL Chernoff UPPER bound on failure probability f = E[miss/n]."""
    if miss >= n:
        return 1.0
    if miss == 0:
        return 1.0 - math.exp(-math.log(1.0 / delta) / n)
    ph = miss / n
    lo, hi = ph, 1.0 - 1e-15
    rhs = math.log(1.0 / delta)
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        kl = ph * math.log(ph / mid) + (1.0 - ph) * math.log((1.0 - ph) / (1.0 - mid))
        if n * kl > rhs:
            hi = mid
        else:
            lo = mid
    return hi


# ===== MODULE 1: EXACTNESS UNIT TESTS =====

def run_module_1_unit_tests(lib) -> dict:
    print("=== MODULE 1: C++17 IMAGE-WALD & CFTP+MENDO EXACTNESS UNIT TESTS ===", flush=True)
    p = np.array([0.45, 0.30, 0.18, 0.07], dtype=np.float64)
    cdf = np.cumsum(p); cdf[-1] = 1.0
    V = len(p); M = 64; R = 4000
    specs = [
        ("image_wald_a275_r2", "wald", 2, 3, 4, 2, 2.75),
        ("cftp_mendo_a275",    "cftp", 2, 3, 4, 1, 2.75),
        ("image_wald_a150_r1", "wald", 1, 1, 2, 1, 1.50),
        ("image_wald_a150_r2", "wald", 1, 1, 2, 2, 1.50),
    ]
    res = {}
    for name, kind, k, bn, bd, r_ord, alpha in specs:
        q = (p ** alpha) / np.sum(p ** alpha)
        q_pair = np.outer(q, q).ravel()
        marg = np.zeros(V, dtype=np.int64)
        pcnt = np.zeros(V * V, dtype=np.int64)
        tot_used = 0
        labels = np.zeros(M, dtype=np.int32)
        used = ctypes.c_int64()
        c_dp = cdf.ctypes.data_as(ctypes.POINTER(ctypes.c_double))
        c_lb = labels.ctypes.data_as(ctypes.POINTER(ctypes.c_int32))
        for j in range(R):
            ss = seed_u64("u1_src", name, j)
            ms = seed_u64("u1_mth", name, j)
            if kind == "wald":
                ok = lib.run_image_wald_one(c_dp, V, M, 10_000_000, k, bn, bd, r_ord, ss, ms, ctypes.byref(used), c_lb)
            else:
                ok = lib.run_cftp_mendo_one(c_dp, V, M, 10_000_000, k, bn, bd, ss, ms, ctypes.byref(used), c_lb)
            assert ok == 1
            tot_used += used.value
            for tok in labels:
                marg[tok] += 1
            for t in range(0, M, 2):
                pcnt[labels[t] * V + labels[t + 1]] += 1
        N_tot = R * M
        exp_m = N_tot * q
        chi_m = float(np.sum((marg - exp_m) ** 2 / exp_m))
        p_m = float(chi2.sf(chi_m, V - 1))
        N_p = R * (M // 2)
        exp_p = N_p * q_pair
        chi_p = float(np.sum((pcnt - exp_p) ** 2 / exp_p))
        p_p = float(chi2.sf(chi_p, V * V - 1))
        assert p_m > 0.01 and p_p > 0.01, f"Unit test failed {name}: {p_m}, {p_p}"
        res[name] = dict(
            marginal_chi2=chi_m, marginal_pval=p_m,
            pair_chi2=chi_p, pair_pval=p_p,
            mean_draws_per_output=tot_used / N_tot,
        )
        print(f"  {name:20s}: marg chi2={chi_m:6.3f} (p={p_m:.4f}), pair chi2={chi_p:6.3f} (p={p_p:.4f}), draws/out={tot_used/N_tot:.3f}", flush=True)
    return res


# ===== MODULE 2: ZIPF(THETA) HARD-BUDGET MINIMAX RATE VERIFICATION =====

_LIB = None


def _init_lib():
    global _LIB
    _LIB = load_lib()


def _zipf_worker(task):
    alpha, k, bn, bd, r_ord, theta, n = task
    V = 100_000
    ranks = np.arange(1, V + 1, dtype=np.float64)
    p = ranks ** (-1.0 / theta)
    p /= p.sum()
    q = (p ** alpha)
    q /= q.sum()
    cdf = np.ascontiguousarray(np.cumsum(p), dtype=np.float64); cdf[-1] = 1.0
    q_c = np.ascontiguousarray(q, dtype=np.float64)
    c_dp = cdf.ctypes.data_as(ctypes.POINTER(ctypes.c_double))
    c_qp = q_c.ctypes.data_as(ctypes.POINTER(ctypes.c_double))

    # 1. Truncated Image-Wald: exact abstention TV = P(T > n), R=20000
    R_w = 20000
    ss = np.array([seed_u64("z_w_src", alpha, theta, n, j) for j in range(R_w)], dtype=np.uint64)
    ms = np.array([seed_u64("z_w_mth", alpha, theta, n, j) for j in range(R_w)], dtype=np.uint64)
    comp = np.zeros(R_w, dtype=np.int32)
    used = np.zeros(R_w, dtype=np.int64)
    _LIB.run_image_wald_batch(
        c_dp, V, 1, n, k, bn, bd, r_ord, R_w,
        ss.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        ms.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        comp.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
        used.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
    )
    miss = R_w - int(comp.sum())
    wald_tv = miss / R_w
    wald_tv_se = math.sqrt(max(0.0, wald_tv * (1.0 - wald_tv)) / R_w)

    # 2. Split-sample unbiased full-support TV lower bound for plugin / factorial / jackknife
    R1, R2 = 1500, 6000
    s1 = np.array([seed_u64("z_a1", alpha, theta, n, j) for j in range(R1)], dtype=np.uint64)
    s2 = np.array([seed_u64("z_a2", alpha, theta, n, j) for j in range(R2)], dtype=np.uint64)
    m_lb = np.zeros(3, dtype=np.float64)
    se_lb = np.zeros(3, dtype=np.float64)
    _LIB.eval_m1_approx_tv_split(
        c_dp, c_qp, V, n, alpha, R1, R2,
        s1.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        s2.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
        m_lb.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
        se_lb.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
    )
    return dict(
        alpha=alpha, theta=theta, rho=round(alpha - theta, 4), n=n,
        wald_tv=wald_tv, wald_tv_se=wald_tv_se, wald_mean_used=float(used.mean()),
        plugin_tv_lb=float(m_lb[0]), plugin_se=float(se_lb[0]),
        factor_tv_lb=float(m_lb[1]), factor_se=float(se_lb[1]),
        jk_tv_lb=float(m_lb[2]), jk_se=float(se_lb[2]),
    )


def run_module_2_zipf(workers: int) -> dict:
    print("\n=== MODULE 2: ZIPF(THETA) HARD-BUDGET MINIMAX SLOPE VERIFICATION (V=100k) ===", flush=True)
    regimes = [
        (1.50, 1, 1, 2, 1, 0.80),  # rho = 0.70 < 1 (infinite-mean heavy-tail proxy)
        (1.50, 1, 1, 2, 1, 0.50),  # rho = 1.00 (critical boundary)
        (1.50, 1, 1, 2, 1, 0.30),  # rho = 1.20 > 1 (finite mean, beats plugin n^-1)
        (2.75, 2, 3, 4, 2, 0.80),  # rho = 1.95 > 1 (CALM-like theta at alpha=2.75)
        (2.75, 2, 3, 4, 2, 0.50),  # rho = 2.25 > 1
    ]
    ns = [64, 128, 256, 512, 1024, 2048, 4096, 8192]
    tasks = [(a, k, bn, bd, ro, th, n) for (a, k, bn, bd, ro, th) in regimes for n in ns]
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_lib) as pool:
        rows = list(pool.map(_zipf_worker, tasks))

    summaries = {}
    for a, _, _, _, _, th in regimes:
        sub = sorted([r for r in rows if r["alpha"] == a and r["theta"] == th], key=lambda x: x["n"])
        # Fit log-log slope on positive wald_tv & plugin_tv_lb for n >= 256
        def fit_slope(key):
            pts = [(math.log(r["n"]), math.log(r[key])) for r in sub if r["n"] >= 256 and r[key] > 1e-4]
            if len(pts) < 3:
                return None
            xs, ys = np.array([x for x, _ in pts]), np.array([y for _, y in pts])
            return float(np.polyfit(xs, ys, 1)[0])
        s_wald = fit_slope("wald_tv")
        s_plug = fit_slope("plugin_tv_lb")
        s_jk = fit_slope("jk_tv_lb")
        key = f"a{a:.2f}_th{th:.2f}"
        summaries[key] = dict(
            alpha=a, theta=th, theoretical_slope=-(a - th),
            wald_slope=s_wald, plugin_slope=s_plug, jk_slope=s_jk,
            n4096=[r for r in sub if r["n"] == 4096][0],
            n8192=[r for r in sub if r["n"] == 8192][0],
        )
        r4 = summaries[key]["n4096"]
        r8 = summaries[key]["n8192"]
        print(f"  {key} (theory -{a-th:.2f}): wald_slope={s_wald}, plug_slope={s_plug} | "
              f"n=4096: wald={r4['wald_tv']:.5f}, plug={r4['plugin_tv_lb']:.5f}, fact={r4['factor_tv_lb']:.5f}, jk={r4['jk_tv_lb']:.5f} | "
              f"n=8192: wald={r8['wald_tv']:.5f}, plug={r8['plugin_tv_lb']:.5f}, jk={r8['jk_tv_lb']:.5f}", flush=True)
    return dict(V=100_000, ns=ns, summaries=summaries, rows=rows)


# ===== MODULE 3: REAL 3-FAMILY LLM FULL-VOCAB TRUE TV FRONTIER (M=1 vs JOINT M=32/128) =====

def _stratified_64_indices(manifest: dict) -> list[int]:
    """Deterministic unfiltered 64-prefix panel (16 per domain: prose, math, code, qa)."""
    by_dom = {}
    for i, dom in enumerate(manifest["domains"]):
        by_dom.setdefault(dom, []).append(i)
    picked = []
    for dom in sorted(by_dom):
        # Deterministic hash order, first 16 per domain
        idxs = sorted(by_dom[dom], key=lambda i: hashlib.sha256(f"icml27-tv-panel-v1/{manifest['ids'][i]}".encode()).hexdigest())
        picked.extend(idxs[:16])
    return sorted(picked)


def _eval_joint_binomial_tv_split(qhat_r1: np.ndarray, qhat_r2: np.ndarray, q_true_top1: float, M: int) -> tuple[float, float]:
    """Exact Rao-Blackwellized split-sample unbiased lower bound on TV(E[q_hat^{\otimes M}], q_true^{\otimes M})
    via the 1D top-1 count statistic B = sum_{j=1}^M 1{Y_j = i_1} in {0..M}.
    Phase 1 freezes sign set S = {k in 0..M : E_1[BinPMF(k; M, qhat)] > BinPMF(k; M, q_true)}.
    Phase 2 evaluates strictly unbiased X_r = sum_{k in S} BinPMF(k; M, qhat_r) - P_true(S) on fresh R2."""
    ks = np.arange(M + 1, dtype=np.int32)
    p_true = binom.pmf(ks, M, q_true_top1)  # shape (M+1,)
    # Phase 1 mixture PMF (vectorized: (R1, M+1))
    pmf1 = binom.pmf(ks[None, :], M, np.clip(qhat_r1[:, None], 0.0, 1.0))
    mix1 = pmf1.mean(axis=0)
    S = mix1 > p_true
    q_S = float(p_true[S].sum())
    if not np.any(S):
        return 0.0, 0.0
    # Phase 2 strictly unbiased samples
    pmf2 = binom.pmf(ks[None, S], M, np.clip(qhat_r2[:, None], 0.0, 1.0))
    xs = pmf2.sum(axis=1) - q_S
    mean_lb = float(xs.mean())
    se_lb = float(xs.std(ddof=1) / math.sqrt(len(xs)))
    return mean_lb, se_lb


_MODEL_ARR = None


def _init_model_worker(npy_path: str):
    global _LIB, _MODEL_ARR
    _LIB = load_lib()
    _MODEL_ARR = np.load(npy_path, mmap_mode="r", allow_pickle=False)


def _llm_tv_worker(task):
    mname, idx, pid, domain = task
    p = np.array(_MODEL_ARR[idx], dtype=np.float64, copy=True)
    p = np.maximum(p, 0.0); p /= p.sum()
    V = len(p)
    alpha = 2.75
    q = p ** alpha; q /= q.sum()
    top1_tok = int(np.argmax(p))
    q_top1 = float(q[top1_tok])
    p_top1 = float(p[top1_tok])

    cdf = np.ascontiguousarray(np.cumsum(p), dtype=np.float64); cdf[-1] = 1.0
    q_c = np.ascontiguousarray(q, dtype=np.float64)
    c_dp = cdf.ctypes.data_as(ctypes.POINTER(ctypes.c_double))
    c_qp = q_c.ctypes.data_as(ctypes.POINTER(ctypes.c_double))

    # --- Part 3a: M=1 Marginal Full-Vocab True TV ---
    m1_rows = {}
    for n in (64, 256, 1024, 4096):
        Rw = 4000
        ss = np.array([seed_u64("m1_w_s", mname, idx, n, j) for j in range(Rw)], dtype=np.uint64)
        ms = np.array([seed_u64("m1_w_m", mname, idx, n, j) for j in range(Rw)], dtype=np.uint64)
        comp = np.zeros(Rw, dtype=np.int32); used = np.zeros(Rw, dtype=np.int64)
        _LIB.run_image_wald_batch(
            c_dp, V, 1, n, 2, 3, 4, 2, Rw,
            ss.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            ms.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            comp.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            used.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
        )
        wald_miss = Rw - int(comp.sum())

        comp_c = np.zeros(Rw, dtype=np.int32); used_c = np.zeros(Rw, dtype=np.int64)
        _LIB.run_cftp_mendo_batch(
            c_dp, V, 1, n, 2, 3, 4, Rw,
            ss.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            ms.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            comp_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
            used_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
        )
        cftp_miss = Rw - int(comp_c.sum())

        R1, R2 = 500, 2000
        s1 = np.array([seed_u64("m1_a1", mname, idx, n, j) for j in range(R1)], dtype=np.uint64)
        s2 = np.array([seed_u64("m1_a2", mname, idx, n, j) for j in range(R2)], dtype=np.uint64)
        m_lb = np.zeros(3, dtype=np.float64); se_lb = np.zeros(3, dtype=np.float64)
        _LIB.eval_m1_approx_tv_split(
            c_dp, c_qp, V, n, alpha, R1, R2,
            s1.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            s2.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            m_lb.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            se_lb.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
        )
        m1_rows[str(n)] = dict(
            wald_tv=wald_miss / Rw, wald_miss=wald_miss, wald_reps=Rw, wald_mean_used=float(used.mean()),
            cftp_tv=cftp_miss / Rw, cftp_miss=cftp_miss, cftp_mean_used=float(used_c.mean()),
            plugin_tv_lb=float(m_lb[0]), plugin_se=float(se_lb[0]),
            factor_tv_lb=float(m_lb[1]), factor_se=float(se_lb[1]),
            jk_tv_lb=float(m_lb[2]), jk_se=float(se_lb[2]),
        )

    # --- Part 3b: M=32 & M=128 JOINT TV Separation ---
    joint_rows = {}
    R1_j, R2_j = 500, 2000
    for n in (2048, 4096, 8192, 16384):
        # Sample q_hat(top1) once per n, reuse across M=32 and M=128
        s1 = np.array([seed_u64("j_a1", mname, idx, n, j) for j in range(R1_j)], dtype=np.uint64)
        s2 = np.array([seed_u64("j_a2", mname, idx, n, j) for j in range(R2_j)], dtype=np.uint64)
        qp1 = np.zeros(R1_j); qf1 = np.zeros(R1_j); qj1 = np.zeros(R1_j)
        qp2 = np.zeros(R2_j); qf2 = np.zeros(R2_j); qj2 = np.zeros(R2_j)
        _LIB.sample_approx_qhat_top1_batch(
            c_dp, V, n, top1_tok, alpha, R1_j,
            s1.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            qp1.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            qf1.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            qj1.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
        )
        _LIB.sample_approx_qhat_top1_batch(
            c_dp, V, n, top1_tok, alpha, R2_j,
            s2.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
            qp2.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            qf2.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            qj2.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
        )

        for M in (32, 128):
            Rw = 1000
            ss = np.array([seed_u64("j_w_s", mname, idx, M, n, j) for j in range(Rw)], dtype=np.uint64)
            ms = np.array([seed_u64("j_w_m", mname, idx, M, n, j) for j in range(Rw)], dtype=np.uint64)
            comp = np.zeros(Rw, dtype=np.int32); used = np.zeros(Rw, dtype=np.int64)
            _LIB.run_image_wald_batch(
                c_dp, V, M, n, 2, 3, 4, 2, Rw,
                ss.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                ms.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                comp.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                used.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
            )
            wald_miss = Rw - int(comp.sum())

            comp_c = np.zeros(Rw, dtype=np.int32); used_c = np.zeros(Rw, dtype=np.int64)
            _LIB.run_cftp_mendo_batch(
                c_dp, V, M, n, 2, 3, 4, Rw,
                ss.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                ms.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64)),
                comp_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                used_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int64)),
            )
            cftp_miss = Rw - int(comp_c.sum())

            pl_lb, pl_se = _eval_joint_binomial_tv_split(qp1, qp2, q_top1, M)
            fa_lb, fa_se = _eval_joint_binomial_tv_split(qf1, qf2, q_top1, M)
            jk_lb, jk_se = _eval_joint_binomial_tv_split(qj1, qj2, q_top1, M)
            joint_rows[f"M{M}_n{n}"] = dict(
                M=M, n=n,
                wald_joint_tv_ub=wald_miss / Rw, wald_miss=wald_miss, wald_reps=Rw, wald_mean_used=float(used.mean()),
                cftp_joint_tv_ub=cftp_miss / Rw, cftp_miss=cftp_miss, cftp_mean_used=float(used_c.mean()),
                plugin_joint_tv_lb=pl_lb, plugin_se=pl_se,
                factor_joint_tv_lb=fa_lb, factor_se=fa_se,
                jk_joint_tv_lb=jk_lb, jk_se=jk_se,
            )

    return dict(
        model=mname, idx=idx, id=pid, domain=domain,
        p_top1=p_top1, q_top1=q_top1, m1=m1_rows, joint=joint_rows,
    )


def run_module_3_llm_frontier(workers: int) -> dict:
    print("\n=== MODULE 3: REAL 3-FAMILY LLM FULL-VOCAB TRUE TV FRONTIER (UNFILTERED 64/MODEL = 192 PREFIXES) ===", flush=True)
    out = {}
    for mname, (mdir, exp_sha) in MODEL_SPECS.items():
        npy = mdir / "full_vocab.npy"
        man = json.loads((mdir / "full_vocab.manifest.json").read_text())
        sha = sha256_file(npy)
        assert sha == man["sha256"] == exp_sha, f"SHA mismatch {mname}"
        idxs = _stratified_64_indices(man)
        tasks = [(mname, i, man["ids"][i], man["domains"][i]) for i in idxs]
        with ProcessPoolExecutor(max_workers=workers, initializer=_init_model_worker, initargs=(str(npy),)) as pool:
            rows = list(pool.map(_llm_tv_worker, tasks))

        # Summarize unfiltered 64-prefix panel!
        m1_sum = {}
        print(f"\n  [{mname}] (V={man['shape'][1]}, 64 unfiltered stratified prefixes):", flush=True)
        print("    M=1 Marginal Full-Vocab True TV (mean across all 64 prefixes):", flush=True)
        for n in (64, 256, 1024, 4096):
            k = str(n)
            w_m = float(np.mean([r["m1"][k]["wald_tv"] for r in rows]))
            c_m = float(np.mean([r["m1"][k]["cftp_tv"] for r in rows]))
            p_m = float(np.mean([r["m1"][k]["plugin_tv_lb"] for r in rows]))
            f_m = float(np.mean([r["m1"][k]["factor_tv_lb"] for r in rows]))
            j_m = float(np.mean([r["m1"][k]["jk_tv_lb"] for r in rows]))
            m1_sum[k] = dict(wald_tv=w_m, cftp_tv=c_m, plugin_tv_lb=p_m, factor_tv_lb=f_m, jk_tv_lb=j_m)
            print(f"      n={n:4d}: Image-Wald={w_m*100:5.2f}% | CFTP+Mendo={c_m*100:5.2f}% | plugin_LB={p_m*100:5.2f}% | factor_LB={f_m*100:5.2f}% | jk_LB={j_m*100:5.2f}%", flush=True)

        joint_sum = {}
        print("    M=32 & M=128 JOINT TV Separation (Image-Wald FULL joint TV UB vs approx de Finetti LB, all 64 prefixes):", flush=True)
        for M in (32, 128):
            for n in (2048, 4096, 8192, 16384):
                k = f"M{M}_n{n}"
                tot_miss = sum(r["joint"][k]["wald_miss"] for r in rows)
                tot_reps = sum(r["joint"][k]["wald_reps"] for r in rows)
                w_m = tot_miss / tot_reps
                w_ucb99 = kl_ucb_fail(tot_miss, tot_reps, 0.01 / 24.0)
                c_m = float(np.mean([r["joint"][k]["cftp_joint_tv_ub"] for r in rows]))
                p_m = float(np.mean([r["joint"][k]["plugin_joint_tv_lb"] for r in rows]))
                f_m = float(np.mean([r["joint"][k]["factor_joint_tv_lb"] for r in rows]))
                j_m = float(np.mean([r["joint"][k]["jk_joint_tv_lb"] for r in rows]))
                j_se_panel = math.sqrt(sum(r["joint"][k]["jk_se"] ** 2 for r in rows)) / len(rows)
                w_used = float(np.mean([r["joint"][k]["wald_mean_used"] for r in rows]))
                c_used = float(np.mean([r["joint"][k]["cftp_mean_used"] for r in rows]))
                # Strict per-prefix separation vs jackknife (exact UB < jk LB - 2.58*se)
                wins_vs_jk = sum(
                    kl_ucb_fail(r["joint"][k]["wald_miss"], r["joint"][k]["wald_reps"], 0.005)
                    < (r["joint"][k]["jk_joint_tv_lb"] - 2.58 * r["joint"][k]["jk_se"])
                    for r in rows
                )
                joint_sum[k] = dict(
                    M=M, n=n,
                    wald_joint_tv_ub=w_m, wald_joint_tv_ucb99=w_ucb99, wald_mean_used=w_used,
                    cftp_joint_tv_ub=c_m, cftp_mean_used=c_used,
                    plugin_joint_tv_lb=p_m, factor_joint_tv_lb=f_m,
                    jk_joint_tv_lb=j_m, jk_panel_se=j_se_panel,
                    strict_per_prefix_wins_vs_jk=wins_vs_jk,
                    panel_separation_vs_jk=(w_ucb99 < j_m - 3.0 * j_se_panel),
                )
                print(f"      {k:11s}: Wald_UB={w_m*100:5.2f}% (used={w_used:6.0f}) | CFTP_UB={c_m*100:5.2f}% (used={c_used:6.0f}) | "
                      f"plug_LB={p_m*100:5.2f}% | fact_LB={f_m*100:5.2f}% | jk_LB={j_m*100:5.2f}% | strict_wins_vs_jk={wins_vs_jk:2d}/64", flush=True)

        out[mname] = dict(
            repo_id=man["repo_id"], vocab_size=man["shape"][1], sha256=sha,
            n_prefixes=len(rows), m1_summary=m1_sum, joint_summary=joint_sum,
            # Store compact per-prefix stats
            prefixes=rows,
        )
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=36)
    ap.add_argument("--out", type=Path, default=HERE / "joint_tv_zipf_audit_receipt.json")
    args = ap.parse_args()

    t0 = time.time()
    compile_cpp()
    lib = load_lib()
    m1 = run_module_1_unit_tests(lib)
    m2 = run_module_2_zipf(args.workers)
    m3 = run_module_3_llm_frontier(args.workers)

    receipt = dict(
        scope="48-core Colab CPU audit (ZERO GPU): Zipf(theta) hard-budget minimax slopes + unfiltered 3-family real-LLM full-vocab M=1 & M=32/128 joint TV separation (exact Image-Wald vs ICLR §8 CFTP+Mendo vs plugin/factorial/jackknife).",
        cpp_sha256=sha256_file(CPP_SRC),
        script_sha256=sha256_file(Path(__file__).resolve()),
        module_1_unit_tests=m1,
        module_2_zipf_minimax=m2,
        module_3_llm_true_tv_frontier=m3,
        elapsed_seconds=time.time() - t0,
    )
    args.out.write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"\nALL 3 MODULES COMPLETE in {receipt['elapsed_seconds']:.1f}s -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
