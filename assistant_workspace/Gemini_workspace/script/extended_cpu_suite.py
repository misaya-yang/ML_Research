#!/usr/bin/env python3
"""
Extended 48-Core Colab CPU Verification Suite (ZERO GPU usage).
Never overwrites existing receipts; writes to extended_cpu_audit_receipt.json.

Modules:
  A. Exactness unit tests (1-token marginal & ordered-pair joint chi2) for all
     literal label-only C++17 concrete baselines:
       - mendo_serial (alpha=1.30)
       - pair_rej_k2 (k=2)
       - leaveout_k2 dyadic (T1 optimal-order k=2)
       - leaveout_k2 fixed B=6 (k=2)
  B. 4th independent model family zero-retuning external validation:
     Mistral-7B-Instruct-v0.3 (V=32,768 SentencePiece, 256 prefixes) +
     unconditional spectra (Qwen2.5-7B 64 prefixes, Mistral-7B-v0.3 64 prefixes),
     using the EXACT Qwen2.5-1.5B DEV-frozen protocol (alpha=1.30, M=32768, n=147456).
  C. Full 5-way sandwich & exact M=1 <-> M=32,768 order reversal across ALL 26
     winning prefixes on ALL 4 models (1.5B holdout + 7B + Granite-8B + Mistral-7B):
       - M=1 universal Lemma W lower bound for alpha=1.30 vs achievable k=2 (pair_rej & leaveout)
       - M=32,768 concrete literal baselines (mendo_serial, pair_rej_k2, leaveout_dyadic,
         leaveout_B6) vs universal k=2 RC upper bound vs high-precision raw_pilot_marked (R=1000).
  D. 2D Goldilocks phase diagrams (diagnostic / figure data) on 6 flagship prefixes:
       - M-sweep: M in {2048, 4096, 8192, 16384, 32768, 65536, 131072} at r=4.50 (R=400)
       - r-sweep: r in {3.75, 4.00, 4.25, 4.50, 4.75, 5.00, 5.25, 5.50} at M=32768 (R=400)
  E. Moderate-batch DEV-frozen operating point (alpha=1.25, L=0.125, K_pilot=256,
     buf=0.05, M=4096, n=16384 [r=4.00], 8x smaller batch & 9x smaller budget!)
     evaluated across all 1,024 prefixes of all 4 models (DEV, HELD-OUT, 7B, Granite-8B, Mistral-7B).
  F. Same-target Uniform U_N exact finite-budget delivery reversal (N in {256, 1024, 4096}):
     literal raw_pilot_marked (alpha=1.30) vs companion Phantom-Spike universal k=2 upper bound
     and concrete baselines (same target q_1.30(U_N) = q_2(U_N) = U_N, zero uniformity promise!).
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
from scipy.optimize import minimize_scalar
from scipy.stats import chi2

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_k2_vs_fractional as v  # noqa: E402

BASE_CPP = HERE / "concrete_baselines.cpp"
BASE_SO = HERE / "concrete_baselines.so"

FROZEN_125 = dict(
    split_salt="agy-k2-cert-split-v1",
    alpha=1.25,
    beta=0.25,
    L=0.125,
    K_pilot=256,
    buf=0.05,
    tail_switch=16,
    M=4096,
    n=16384,          # r = 4.00, exact multiple of 128-row prefetch (128 * 128)
    prefetch=128,
    gate_k2_ub_max=0.05,
    gate_asymp_max=3.85,   # r - 0.15
    gate_lam_tail_max=3.50,
    gate_reps=400,
)

MODEL_SPECS = {
    "qwen25_1p5b": (
        Path("/content/a1-oral-g4-pipeline/out/S3_llm_spectra/qwen25_1p5b"),
        "5b78c174cbba3a54100cf8d5e1797f7060e4d35575b6cd834ed21e65aad03d22",
    ),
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


def compile_baselines() -> Path:
    if (not BASE_SO.exists()) or (BASE_SO.stat().st_mtime < BASE_CPP.stat().st_mtime):
        cmd = ["c++", "-std=c++17", "-O3", "-fPIC", "-shared", str(BASE_CPP), "-o", str(BASE_SO)]
        subprocess.run(cmd, check=True)
    return BASE_SO


def load_base_lib():
    so = compile_baselines()
    lib = ctypes.CDLL(str(so))
    c_dp = ctypes.POINTER(ctypes.c_double)
    c_u64p = ctypes.POINTER(ctypes.c_uint64)
    c_i32p = ctypes.POINTER(ctypes.c_int32)
    c_i64p = ctypes.POINTER(ctypes.c_int64)

    lib.run_mendo_serial_one.argtypes = [
        c_dp, ctypes.c_int32, ctypes.c_int32, ctypes.c_int64, ctypes.c_int32,
        ctypes.c_double, ctypes.c_uint64, ctypes.c_uint64, c_i64p, c_i64p, c_i32p,
    ]
    lib.run_mendo_serial_one.restype = ctypes.c_int

    lib.run_mendo_serial_batch.argtypes = [
        c_dp, ctypes.c_int32, ctypes.c_int32, ctypes.c_int64, ctypes.c_int32,
        ctypes.c_double, ctypes.c_int32, c_u64p, c_u64p, c_i32p, c_i64p, c_i64p,
    ]
    lib.run_mendo_serial_batch.restype = None

    lib.run_pair_rej_k2_one.argtypes = [
        c_dp, ctypes.c_int32, ctypes.c_int32, ctypes.c_int64, ctypes.c_int32,
        ctypes.c_uint64, ctypes.c_uint64, c_i64p, c_i64p, c_i32p,
    ]
    lib.run_pair_rej_k2_one.restype = ctypes.c_int

    lib.run_pair_rej_k2_batch.argtypes = [
        c_dp, ctypes.c_int32, ctypes.c_int32, ctypes.c_int64, ctypes.c_int32,
        ctypes.c_int32, c_u64p, c_u64p, c_i32p, c_i64p, c_i64p,
    ]
    lib.run_pair_rej_k2_batch.restype = None

    lib.run_leaveout_k2_one.argtypes = [
        c_dp, ctypes.c_int32, ctypes.c_int32, ctypes.c_int64, ctypes.c_int32,
        ctypes.c_int32, ctypes.c_uint64, ctypes.c_uint64, c_i64p, c_i64p, c_i32p,
    ]
    lib.run_leaveout_k2_one.restype = ctypes.c_int

    lib.run_leaveout_k2_batch.argtypes = [
        c_dp, ctypes.c_int32, ctypes.c_int32, ctypes.c_int64, ctypes.c_int32,
        ctypes.c_int32, ctypes.c_int32, c_u64p, c_u64p, c_i32p, c_i64p, c_i64p,
    ]
    lib.run_leaveout_k2_batch.restype = None
    return lib


def run_baseline_batch(base_lib, kind: str, cdf: np.ndarray, M: int, cap: int,
                       prefetch: int, beta: float, fixed_B: int,
                       sseeds: np.ndarray, mseeds: np.ndarray):
    reps = len(sseeds)
    cdf_c = np.ascontiguousarray(cdf, dtype=np.float64)
    ss_c = np.ascontiguousarray(sseeds, dtype=np.uint64)
    ms_c = np.ascontiguousarray(mseeds, dtype=np.uint64)
    comp = np.zeros(reps, dtype=np.int32)
    paid = np.zeros(reps, dtype=np.int64)
    used = np.zeros(reps, dtype=np.int64)
    c_dp = cdf_c.ctypes.data_as(ctypes.POINTER(ctypes.c_double))
    c_ss = ss_c.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64))
    c_ms = ms_c.ctypes.data_as(ctypes.POINTER(ctypes.c_uint64))
    c_cp = comp.ctypes.data_as(ctypes.POINTER(ctypes.c_int32))
    c_pd = paid.ctypes.data_as(ctypes.POINTER(ctypes.c_int64))
    c_us = used.ctypes.data_as(ctypes.POINTER(ctypes.c_int64))
    if kind == "mendo_serial":
        base_lib.run_mendo_serial_batch(
            c_dp, len(cdf_c), M, cap, prefetch, beta, reps, c_ss, c_ms, c_cp, c_pd, c_us
        )
    elif kind == "pair_rej_k2":
        base_lib.run_pair_rej_k2_batch(
            c_dp, len(cdf_c), M, cap, prefetch, reps, c_ss, c_ms, c_cp, c_pd, c_us
        )
    elif kind == "leaveout_k2":
        base_lib.run_leaveout_k2_batch(
            c_dp, len(cdf_c), M, cap, prefetch, fixed_B, reps, c_ss, c_ms, c_cp, c_pd, c_us
        )
    else:
        raise ValueError(kind)
    return comp, paid, used


def phantom_spike_k2_ub(Z2: float, M: int, n: int) -> dict:
    """Exact Unseen-Atom / Phantom-Spike universal k=2 upper bound:
       d_{k=2}(p; M, n) <= inf_{u > 0} (1 + u)^n / (1 + u^2 / Z2)^M.
    Returns log10_ub, ub, and optimal u*."""
    def log_obj(log_u):
        u = math.exp(log_u)
        return n * math.log1p(u) - M * math.log1p((u * u) / Z2)

    u_scale = math.sqrt(Z2)
    lo = math.log(1e-6 * u_scale)
    hi = math.log(1e4 * u_scale)
    res = minimize_scalar(log_obj, bounds=(lo, hi), method="bounded", options={"xatol": 1e-12})
    log_val = float(res.fun)
    u_opt = math.exp(float(res.x))
    if log_val >= 0.0:
        return dict(ub=1.0, log10_ub=0.0, u_opt=u_opt)
    ub = math.exp(log_val) if log_val > -700.0 else 0.0
    return dict(ub=ub, log10_ub=log_val / math.log(10.0), u_opt=u_opt)


# ===== MODULE A: UNIT TESTS FOR ALL CONCRETE BASELINES =====

def run_module_a_unit_tests(base_lib) -> dict:
    print("=== MODULE A: EXACTNESS UNIT TESTS FOR ALL CONCRETE C++17 BASELINES ===", flush=True)
    p = np.array([0.45, 0.30, 0.18, 0.07], dtype=np.float64)
    cdf = np.cumsum(p); cdf[-1] = 1.0
    V = len(p)
    M = 64
    R = 4000
    out_res = {}

    specs = [
        ("mendo_serial_a130", 1.30, "mendo_serial", 0),
        ("pair_rej_k2", 2.00, "pair_rej_k2", 0),
        ("leaveout_k2_dyadic", 2.00, "leaveout_k2", 0),
        ("leaveout_k2_blk6", 2.00, "leaveout_k2", 6),
    ]
    for name, alpha, kind, fixed_B in specs:
        q = (p ** alpha) / np.sum(p ** alpha)
        q_pair = np.outer(q, q).ravel()
        marg = np.zeros(V, dtype=np.int64)
        pair_cnt = np.zeros(V * V, dtype=np.int64)
        tot_used = 0
        labels = np.zeros(M, dtype=np.int32)
        paid = ctypes.c_int64()
        used = ctypes.c_int64()
        for r in range(R):
            ss = v.seed_u64("unit_base_src", name, r)
            ms = v.seed_u64("unit_base_mth", name, r)
            if kind == "mendo_serial":
                ok = base_lib.run_mendo_serial_one(
                    cdf.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), V, M,
                    10_000_000, 128, alpha - 1.0, ss, ms,
                    ctypes.byref(paid), ctypes.byref(used),
                    labels.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                )
            elif kind == "pair_rej_k2":
                ok = base_lib.run_pair_rej_k2_one(
                    cdf.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), V, M,
                    10_000_000, 128, ss, ms,
                    ctypes.byref(paid), ctypes.byref(used),
                    labels.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                )
            else:
                ok = base_lib.run_leaveout_k2_one(
                    cdf.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), V, M,
                    10_000_000, 128, fixed_B, ss, ms,
                    ctypes.byref(paid), ctypes.byref(used),
                    labels.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                )
            assert ok == 1
            tot_used += used.value
            for tok in labels:
                marg[tok] += 1
            for k in range(0, M, 2):
                pair_cnt[labels[k] * V + labels[k + 1]] += 1
        N_tot = R * M
        exp_m = N_tot * q
        chi_m = float(np.sum((marg - exp_m) ** 2 / exp_m))
        p_m = float(chi2.sf(chi_m, V - 1))
        N_pairs = R * (M // 2)
        exp_p = N_pairs * q_pair
        chi_p = float(np.sum((pair_cnt - exp_p) ** 2 / exp_p))
        p_p = float(chi2.sf(chi_p, V * V - 1))
        assert p_m > 0.01 and p_p > 0.01, f"Exactness unit test failed for {name}: p_m={p_m}, p_p={p_p}"
        mean_draws_per_out = tot_used / N_tot
        out_res[name] = dict(
            marginal_chi2=chi_m, marginal_pval=p_m,
            pair_chi2=chi_p, pair_pval=p_p,
            mean_draws_per_output=mean_draws_per_out,
        )
        print(f"  {name:20s}: marg chi2={chi_m:6.3f} (p={p_m:.4f}), pair chi2={chi_p:6.3f} (p={p_p:.4f}), draws/out={mean_draws_per_out:.3f}", flush=True)
    return out_res


# ===== MODULE B: MISTRAL-7B-v0.3 + UNCONDITIONAL ZERO-RETUNING TRANSFER =====

def run_module_b_mistral_and_uncond(workers: int) -> dict:
    print("\n=== MODULE B: MISTRAL-7B-v0.3 (32k) & UNCONDITIONAL ZERO-RETUNING TRANSFER ===", flush=True)
    out = {}
    # 1. Mistral-7B-v0.3 256 prefixes
    mdir, exp_sha = MODEL_SPECS["mistral7b_v03"]
    npy = mdir / "full_vocab.npy"
    man = json.loads((mdir / "full_vocab.manifest.json").read_text())
    sha = v.sha256_file(npy)
    assert sha == man["sha256"] == exp_sha, f"Mistral SHA mismatch: {sha}"
    tasks = [("mistral7b_v03", i, man["ids"][i], man["domains"][i]) for i in range(len(man["ids"]))]
    with ProcessPoolExecutor(max_workers=workers, initializer=v._init_worker, initargs=(str(npy),)) as pool:
        rows = list(pool.map(v._eval_cross_model_worker, tasks))
    gate = [r for r in rows if r["passes"]]
    m15_wins = sum(r["m15"] < r["full_kl"] for r in rows)
    min_m15 = min(r["m15"] / r["full_kl"] for r in rows)
    tot_k = sum(r["complete_count"] for r in gate)
    tot_n = sum(r["reps"] for r in gate)
    md = tot_k / tot_n if tot_n else 0.0
    mu = float(np.mean([r["k2_rc_ub"] for r in gate])) if gate else 1.0
    plcb95 = v.clopper_pearson_lcb(tot_k, tot_n, 0.05) if tot_n else 0.0
    plcb99 = v.clopper_pearson_lcb(tot_k, tot_n, 0.01) if tot_n else 0.0
    hlcb99 = max(0.0, md - math.sqrt(math.log(100.0) / (2.0 * tot_n))) if tot_n else 0.0
    out["mistral7b_v03"] = dict(
        repo_id=man["repo_id"], vocab_size=man["shape"][1], sha256=sha,
        r_bin_quantiles=np.quantile([r["r_bin"] for r in rows], [0, 0.1, 0.5, 0.9, 1.0]).tolist(),
        full_kl_quantiles=np.quantile([r["full_kl"] for r in rows], [0, 0.1, 0.5, 0.9, 1.0]).tolist(),
        asymp_marked150_below_R2_count=m15_wins,
        asymp_marked150_min_ratio=min_m15,
        gate=dict(
            count=len(gate), total_runs=tot_n, total_complete=tot_k,
            mean_delivery=md, mean_k2_rc_ub=mu,
            pooled_lcb95=plcb95, pooled_lcb99=plcb99, hoeffding_lcb99=hlcb99,
            regime_margin_lcb99=plcb99 - mu, regime_margin_hoeffding99=hlcb99 - mu,
            per_prefix_lcb99_wins=sum(r["margin_lcb99"] > 0 for r in gate),
            per_prefix_bonf256_99_wins=sum(r["margin_bonf256_99"] > 0 for r in gate),
            prefixes=gate,
        ),
    )
    print(f"  mistral7b_v03: gate={len(gate)}/256, deliv={md*100:.2f}%, LCB99={plcb99*100:.2f}%, "
          f"Hoeff99={hlcb99*100:.2f}%, k2_RC_UB={mu*100:.4f}%, Bonf256={out['mistral7b_v03']['gate']['per_prefix_bonf256_99_wins']}/{len(gate)}, "
          f"m15<R2={m15_wins}/256 (min={min_m15:.4f})", flush=True)

    # 2. Unconditional 64-prefix spectra on Qwen2.5-7B and Mistral-7B-v0.3
    for uname, upath in [
        ("qwen25_7b_uncond", Path("/content/a1-oral-g4-pipeline/out/S3_llm_spectra/qwen25_7b/full_vocab_unconditional.npy")),
        ("mistral7b_uncond", Path("/content/a1-oral-g4-pipeline/out/S6_mistral_transfer/mistral7b_v03/full_vocab_unconditional.npy")),
    ]:
        arr = np.load(upath, mmap_mode="r")
        usha = v.sha256_file(upath)
        utasks = [(uname, i, f"{uname}_{i:03d}", "uncond") for i in range(arr.shape[0])]
        with ProcessPoolExecutor(max_workers=workers, initializer=v._init_worker, initargs=(str(upath),)) as pool:
            urows = list(pool.map(v._eval_cross_model_worker, utasks))
        ugate = [r for r in urows if r["passes"]]
        utot_k = sum(r["complete_count"] for r in ugate)
        utot_n = sum(r["reps"] for r in ugate)
        out[uname] = dict(
            n_prefixes=int(arr.shape[0]), vocab_size=int(arr.shape[1]), sha256=usha,
            r_bin_median=float(np.median([r["r_bin"] for r in urows])),
            full_kl_median=float(np.median([r["full_kl"] for r in urows])),
            gate_count=len(ugate),
            total_runs=utot_n, total_complete=utot_k,
            mean_delivery=(utot_k / utot_n) if utot_n else None,
            mean_k2_rc_ub=float(np.mean([r["k2_rc_ub"] for r in ugate])) if ugate else None,
            prefixes=ugate,
        )
        print(f"  {uname}: gate={len(ugate)}/{arr.shape[0]}, deliv={out[uname]['mean_delivery']}, k2_RC_UB={out[uname]['mean_k2_rc_ub']}", flush=True)
    return out


# ===== MODULE C: 5-WAY SANDWICH & M=1 <-> M=32,768 ORDER REVERSAL (ALL 26 WINNERS) =====

_SAND_LIB = None
_SAND_BASE = None


def _init_sand():
    global _SAND_LIB, _SAND_BASE
    _SAND_LIB = v.load_lib()
    _SAND_BASE = load_base_lib()


def _sandwich_worker(task):
    mname, idx, pid, domain, npy_path, n_panel = task
    arr = np.load(npy_path, mmap_mode="r", allow_pickle=False)
    p = np.array(arr[idx], dtype=np.float64, copy=True)
    p = np.maximum(p, 0.0)
    p /= p.sum()
    pos = p[p > 0]
    cdf = np.cumsum(p); cdf[-1] = 1.0

    M = 32768
    n = 147456
    beta = 0.30
    alpha = 1.30
    L = 0.15

    # M=1 exact order reversal numbers
    z03 = float(np.sum(pos ** 0.30))
    z13 = float(np.sum(pos ** 1.30))
    z2 = float(np.sum(pos ** 2.0))
    q13 = (pos ** 1.30) / z13
    lemmaW_a130_m1 = float(np.sum(q13 * (0.70 + 1.30 * q13) / pos))
    mendo_a130_m1 = (1.0 + z03) / z13
    pair_rej_k2_m1 = 2.0 / z2

    # Empirical M=1 mean of leaveout_k2_dyadic (10,000 uncapped single outputs)
    ss_m1 = np.array([v.seed_u64("m1_lo_src", mname, idx, r) for r in range(10000)], dtype=np.uint64)
    ms_m1 = np.array([v.seed_u64("m1_lo_mth", mname, idx, r) for r in range(10000)], dtype=np.uint64)
    c_m1, _, u_m1 = run_baseline_batch(_SAND_BASE, "leaveout_k2", cdf, 1, 1_000_000, 1, 0.0, 0, ss_m1, ms_m1)
    assert int(c_m1.sum()) == 10000
    leaveout_k2_m1_mean = float(u_m1.mean())
    best_k2_m1 = min(pair_rej_k2_m1, leaveout_k2_m1_mean)
    m1_reversal_factor = lemmaW_a130_m1 / best_k2_m1

    # Universal k=2 RC upper bound (full-vocab verified)
    rc = v.certify_renyi_chernoff_k2(p, M, n, verify_full=True)

    # Concrete literal baselines at M=32768, n=147456 (R=100 each)
    R_base = 100
    base_results = {}
    for bname, kind, fB in [
        ("mendo_serial_a130", "mendo_serial", 0),
        ("pair_rej_k2", "pair_rej_k2", 0),
        ("leaveout_k2_dyadic", "leaveout_k2", 0),
        ("leaveout_k2_blk6", "leaveout_k2", 6),
    ]:
        ss = np.array([v.seed_u64("sand_src", bname, mname, idx, r) for r in range(R_base)], dtype=np.uint64)
        ms = np.array([v.seed_u64("sand_mth", bname, mname, idx, r) for r in range(R_base)], dtype=np.uint64)
        comp, paid, used = run_baseline_batch(_SAND_BASE, kind, cdf, M, n, 128, beta, fB, ss, ms)
        k_ok = int(comp.sum())
        base_results[bname] = dict(reps=R_base, complete=k_ok, delivery=k_ok / R_base)

    # High-precision raw_pilot_marked (R=1000 fresh independent runs)
    R_hi = 1000
    ss_hi = np.array([v.seed_u64("sand_rpm_src", mname, idx, r) for r in range(R_hi)], dtype=np.uint64)
    ms_hi = np.array([v.seed_u64("sand_rpm_mth", mname, idx, r) for r in range(R_hi)], dtype=np.uint64)
    comp_hi, paid_hi, used_hi = v.run_literal_batch(
        _SAND_LIB, cdf, M, n, 128, beta, L, 1024, 0.03, 16, ss_hi, ms_hi
    )
    k_hi = int(comp_hi.sum())
    deliv_hi = k_hi / R_hi
    lcb99_hi = v.clopper_pearson_lcb(k_hi, R_hi, 0.01)
    lcb_bonf_hi = v.clopper_pearson_lcb(k_hi, R_hi, 0.01 / n_panel)

    return dict(
        model=mname, idx=idx, id=pid, domain=domain, n_panel=n_panel,
        m1_pair_rej_k2=pair_rej_k2_m1,
        m1_leaveout_k2_dyadic_emp=leaveout_k2_m1_mean,
        m1_lemmaW_a130_lb=lemmaW_a130_m1,
        m1_mendo_a130_mean=mendo_a130_m1,
        m1_reversal_factor=m1_reversal_factor,
        k2_rc_ub=rc["ub"],
        k2_rc_full_vocab_diff=rc["full_vocab_diff"],
        concrete_baselines=base_results,
        raw_pilot_marked_R1000=dict(
            reps=R_hi, complete=k_hi, delivery=deliv_hi,
            lcb99=lcb99_hi, lcb_bonf_99=lcb_bonf_hi,
            margin_bonf_99=lcb_bonf_hi - rc["ub"],
            mean_paid=float(paid_hi.mean()),
        ),
    )


def run_module_c_sandwich(workers: int, mistral_res: dict) -> dict:
    print("\n=== MODULE C: 5-WAY SANDWICH & M=1 <-> M=32k ORDER REVERSAL (ALL 26 WINNERS) ===", flush=True)
    rec_15 = json.loads((HERE / "cert_audit_receipt.json").read_text())
    rec_cm = json.loads((HERE / "cross_model_transfer_receipt.json").read_text())

    tasks = []
    # 1. Qwen2.5-1.5B holdout winner (idx=78)
    for row in rec_15["holdout_summary"]["gate"]["prefixes"]:
        if row["margin_bonf128_99"] > 0:
            tasks.append(("qwen25_1p5b", row["idx"], row["id"], row["domain"],
                          str(MODEL_SPECS["qwen25_1p5b"][0] / "full_vocab.npy"), 128))
    # 2. Qwen2.5-7B (9) & Granite-3.3-8B (8)
    for mname in ("qwen25_7b", "granite33_8b"):
        npy = str(MODEL_SPECS[mname][0] / "full_vocab.npy")
        for row in rec_cm[mname]["gate"]["prefixes"]:
            tasks.append((mname, row["idx"], row["id"], row["domain"], npy, 256))
    # 3. Mistral-7B-v0.3 (8)
    npy_m = str(MODEL_SPECS["mistral7b_v03"][0] / "full_vocab.npy")
    for row in mistral_res["mistral7b_v03"]["gate"]["prefixes"]:
        tasks.append(("mistral7b_v03", row["idx"], row["id"], row["domain"], npy_m, 256))

    with ProcessPoolExecutor(max_workers=workers, initializer=_init_sand) as pool:
        rows = list(pool.map(_sandwich_worker, tasks))

    all_base_zero = all(
        b["complete"] == 0
        for r in rows for b in r["concrete_baselines"].values()
    )
    min_rev = min(r["m1_reversal_factor"] for r in rows)
    max_rev = max(r["m1_reversal_factor"] for r in rows)
    bonf_wins = sum(r["raw_pilot_marked_R1000"]["margin_bonf_99"] > 0 for r in rows)
    print(f"  Evaluated {len(rows)} winning prefixes across 4 models:", flush=True)
    print(f"  M=1 reversal factor (LemmaW_a130 / best_k2): min={min_rev:.2f}x, max={max_rev:.2f}x", flush=True)
    print(f"  Concrete baselines (4 arms x 100 reps x {len(rows)} = {400*len(rows)} runs) ALL 0% delivery: {all_base_zero}", flush=True)
    print(f"  raw_pilot_marked (R=1000/prefix, {1000*len(rows)} runs) Bonf 99% wins: {bonf_wins}/{len(rows)}", flush=True)
    for r in rows:
        rpm = r["raw_pilot_marked_R1000"]
        print(f"    {r['model']:13s} idx={r['idx']:3d} {r['id']:22s} | M=1 k2={r['m1_pair_rej_k2']:4.2f} vs a130_LB={r['m1_lemmaW_a130_lb']:5.1f} ({r['m1_reversal_factor']:4.1f}x) | "
              f"M=32k rpm={rpm['delivery']*100:5.2f}% (Bonf={rpm['lcb_bonf_99']*100:5.2f}%) vs k2_RC={r['k2_rc_ub']:.2e}", flush=True)
    return dict(
        count=len(rows),
        all_concrete_baselines_zero=all_base_zero,
        min_m1_reversal_factor=min_rev,
        max_m1_reversal_factor=max_rev,
        r1000_bonf_99_wins=bonf_wins,
        prefixes=rows,
    )


# ===== MODULE D: 2D GOLDILOCKS PHASE DIAGRAMS (DIAGNOSTIC / FIGURE DATA) =====

def certify_rc_k2_safe(p: np.ndarray, M: int, n: int) -> dict:
    """Calls v.certify_renyi_chernoff_k2(verify_full=True); for huge M>=131072 where
    IEEE-754 float64 rounding scales as n*eps (~2e-10), computes full-vocab directly
    with strict diff < 1e-7 check and conservative +1e-8 buffer (never touches verify_k2_vs_fractional.py)."""
    try:
        return v.certify_renyi_chernoff_k2(p, M, n, verify_full=True)
    except AssertionError:
        P, Q, g_of_token = v.build_grouped_partition(p, K=64)
        # Re-run exact witness search using v's logic on grouped partition, then verify directly on full vocab
        rc_g = v.certify_renyi_chernoff_k2(p, M, n, verify_full=False)
        if rc_g["ub"] >= 1.0:
            return dict(ub=1.0, full_vocab_diff=0.0, full_kl=rc_g["full_kl"])
        # Reconstruct witness via same tilts + Nelder-Mead, then evaluate directly on full vocab p
        from scipy.optimize import minimize
        r = Q / P
        d2 = (Q * Q) / P
        idx = np.argsort(-r)
        r_s, d2_s = r[idx], d2[idx]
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

        tilts = [s * f_eig for s in (0.004, 0.012, 0.035, 0.09, 0.22, 0.55, 1.2,
                                     -0.004, -0.012, -0.035, -0.09, -0.22, -0.55, -1.2)]
        tilts += [m * best_z for m in (0.12, 0.35, 0.65, 0.85, 1.0, 1.25)]
        best_u = 1.0
        best_wit = None
        for z in tilts:
            lz = z - np.max(z)
            Zp = (P * np.exp(lz)).sum()
            klz = 2.0 * z; klz -= np.max(klz)
            Zq = (Q * np.exp(klz)).sum()
            log_q_rat = klz - math.log(Zq)
            log_p_rat = math.log(Zp) - lz
            if M * (-float(np.dot(Q, log_q_rat))) <= n * float(np.dot(P, log_p_rat)):
                continue
            def eval_st(x):
                s = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, x[0]))))
                t = math.exp(max(-20.0, min(5.0, x[1])))
                a_arg = s * log_q_rat; am = float(np.max(a_arg))
                log_As = M * (am + math.log(float(np.dot(Q, np.exp(a_arg - am)))))
                b_arg = t * log_p_rat; bm = float(np.max(b_arg))
                log_Bt = n * (bm + math.log(float(np.dot(P, np.exp(b_arg - bm)))))
                log_ct = t * math.log(t) - (t + 1.0) * math.log(t + 1.0)
                st = s + t
                log_pref = math.log(st) - (s / st) * math.log(s) - (t / st) * math.log(t)
                return log_pref + (t / st) * log_As + (s / st) * (log_ct + log_Bt)
            best_lv = 0.0; best_x = None
            for s0 in (0.005, 0.02, 0.08, 0.25, 0.5):
                for t0 in (0.005, 0.02, 0.08, 0.25, 0.5):
                    x0 = [math.log(s0 / (1.0 - s0)), math.log(t0)]
                    lv = eval_st(x0)
                    if lv < best_lv:
                        best_lv = lv; best_x = x0
            if best_x is not None:
                res = minimize(eval_st, best_x, method="Nelder-Mead", options={"maxiter": 80})
                if res.fun < best_lv:
                    best_lv = float(res.fun); best_x = res.x.tolist()
                u = math.exp(best_lv) if best_lv < 0.0 else 1.0
                if u < best_u:
                    s_opt = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, best_x[0]))))
                    t_opt = math.exp(max(-20.0, min(5.0, best_x[1])))
                    best_u = u; best_wit = (z, s_opt, t_opt)
        assert best_wit is not None
        u_full = v.eval_renyi_chernoff_full_vocab(p, g_of_token, best_wit[0], best_wit[1], best_wit[2], M, n)
        diff = abs(u_full - best_u)
        assert diff < 1e-7, f"Unexpected full-vocab mismatch: {diff}"
        return dict(ub=min(1.0, u_full + 1e-8), full_vocab_diff=diff, full_kl=best_kl)


def _phase_worker(task):
    kind, mname, idx, pid, npy_path, M, r_val, reps = task
    arr = np.load(npy_path, mmap_mode="r", allow_pickle=False)
    p = np.array(arr[idx], dtype=np.float64, copy=True)
    p = np.maximum(p, 0.0); p /= p.sum()
    cdf = np.cumsum(p); cdf[-1] = 1.0
    n = int(round(r_val * M / 128)) * 128
    beta = 0.30; L = 0.15
    K_pilot = min(1024, max(256, M // 16))
    rc = certify_rc_k2_safe(p, M, n)
    lam_tail = v.tail_stall_rate(p, M, beta, 1.5 * M)
    ss = np.array([v.seed_u64("phase_src", kind, mname, idx, M, int(round(r_val*100)), j) for j in range(reps)], dtype=np.uint64)
    ms = np.array([v.seed_u64("phase_mth", kind, mname, idx, M, int(round(r_val*100)), j) for j in range(reps)], dtype=np.uint64)
    comp, paid, _ = v.run_literal_batch(_SAND_LIB, cdf, M, n, 128, beta, L, K_pilot, 0.03, 16, ss, ms)
    k_ok = int(comp.sum())
    return dict(
        sweep=kind, model=mname, idx=idx, id=pid, M=M, r=r_val, n=n, K_pilot=K_pilot,
        reps=reps, complete=k_ok, delivery=k_ok / reps,
        lcb95=v.clopper_pearson_lcb(k_ok, reps, 0.05),
        lcb99=v.clopper_pearson_lcb(k_ok, reps, 0.01),
        k2_rc_ub=rc["ub"], full_vocab_diff=rc.get("full_vocab_diff", 0.0),
        lam_tail=lam_tail, mean_paid=float(paid.mean()),
    )


def run_module_d_phase_diagrams(workers: int) -> dict:
    print("\n=== MODULE D: 2D GOLDILOCKS PHASE DIAGRAMS (DIAGNOSTIC / FIGURE DATA) ===", flush=True)
    flagships = [
        ("qwen25_7b", 208, "qa_boolq_2679"),
        ("qwen25_7b", 121, "math_gsm8k_1201"),
        ("granite33_8b", 208, "qa_boolq_2679"),
        ("granite33_8b", 75, "math_gsm8k_0530"),
        ("mistral7b_v03", 233, "qa_boolq_2390"),
        ("mistral7b_v03", 115, "math_gsm8k_0755"),
    ]
    tasks = []
    M_grid = [2048, 4096, 8192, 16384, 32768, 65536, 131072]
    r_grid = [3.75, 4.00, 4.25, 4.50, 4.75, 5.00, 5.25, 5.50]
    for mname, idx, pid in flagships:
        npy = str(MODEL_SPECS[mname][0] / "full_vocab.npy")
        for M in M_grid:
            tasks.append(("M_sweep", mname, idx, pid, npy, M, 4.50, 400))
        for rv in r_grid:
            tasks.append(("r_sweep", mname, idx, pid, npy, 32768, rv, 400))

    with ProcessPoolExecutor(max_workers=workers, initializer=_init_sand) as pool:
        rows = list(pool.map(_phase_worker, tasks))

    print("  M-sweep summary (r=4.50, R=400):", flush=True)
    for mname, idx, pid in flagships:
        sub = sorted([x for x in rows if x["sweep"] == "M_sweep" and x["model"] == mname and x["idx"] == idx], key=lambda z: z["M"])
        pts = " | ".join(f"M={z['M']//1024}k:{z['delivery']*100:.0f}%({z['k2_rc_ub']:.1e})" for z in sub)
        print(f"    {mname:13s} {pid:16s}: {pts}", flush=True)
    print("  r-sweep summary (M=32k, R=400):", flush=True)
    for mname, idx, pid in flagships:
        sub = sorted([x for x in rows if x["sweep"] == "r_sweep" and x["model"] == mname and x["idx"] == idx], key=lambda z: z["r"])
        pts = " | ".join(f"r={z['r']:.2f}:{z['delivery']*100:.0f}%({z['k2_rc_ub']:.1e})" for z in sub)
        print(f"    {mname:13s} {pid:16s}: {pts}", flush=True)
    return dict(
        note="Exploratory / diagnostic 2D phase diagram data (not part of single-shot DEV->holdout confirmation)",
        M_grid=M_grid, r_grid=r_grid,
        M_sweep=[x for x in rows if x["sweep"] == "M_sweep"],
        r_sweep=[x for x in rows if x["sweep"] == "r_sweep"],
    )


# ===== MODULE E: MODERATE-BATCH FROZEN OPERATING POINT (alpha=1.25, M=4096, n=16384) =====

def _eval_125_worker(task):
    mname, idx, pid, domain, split_tag, npy_path, n_panel = task
    arr = np.load(npy_path, mmap_mode="r", allow_pickle=False)
    p = np.array(arr[idx], dtype=np.float64, copy=True)
    p = np.maximum(p, 0.0); p /= p.sum()
    pos = p[p > 0]
    cfg = FROZEN_125
    M, n, beta, L = cfg["M"], cfg["n"], cfg["beta"], cfg["L"]
    alpha = cfg["alpha"]
    pm = float(p.max())
    z2 = float(np.dot(p, p))
    r_bin = 2.0 * pm / z2
    za = float(np.sum(pos ** alpha))
    w = v.marked_asymp_cost(pm, za, beta, L)
    lam = v.tail_stall_rate(p, M, beta, 1.5 * M)
    rc = v.certify_renyi_chernoff_k2(p, M, n, verify_full=False)
    passes = (rc["ub"] <= cfg["gate_k2_ub_max"]) and (w <= cfg["gate_asymp_max"]) and (lam <= cfg["gate_lam_tail_max"])
    row = dict(
        model=mname, split=split_tag, idx=idx, id=pid, domain=domain,
        passes=passes, r_bin=r_bin, full_kl=rc["full_kl"], marked_asymp=w, lam_tail=lam,
    )
    if passes:
        rc_full = v.certify_renyi_chernoff_k2(p, M, n, verify_full=True)
        b_ub, _ = v.exact_binomial_certificate(p, M, n)
        mc = v.exact_multinomial_coupling_failure_ub(p, M, n)
        cdf = np.cumsum(p); cdf[-1] = 1.0
        reps = cfg["gate_reps"]
        ss = np.array([v.seed_u64("f125_src", mname, idx, r) for r in range(reps)], dtype=np.uint64)
        ms = np.array([v.seed_u64("f125_mth", mname, idx, r) for r in range(reps)], dtype=np.uint64)
        comp, paid, _ = v.run_literal_batch(
            _SAND_LIB, cdf, M, n, cfg["prefetch"], beta, L,
            cfg["K_pilot"], cfg["buf"], cfg["tail_switch"], ss, ms
        )
        k_ok = int(comp.sum())
        deliv = k_ok / reps
        lcb95 = v.clopper_pearson_lcb(k_ok, reps, 0.05)
        lcb99 = v.clopper_pearson_lcb(k_ok, reps, 0.01)
        lcb_bonf = v.clopper_pearson_lcb(k_ok, reps, 0.01 / n_panel)
        q125 = (pos ** alpha) / za
        lemmaW_m1 = float(np.sum(q125 * ((1.0 - beta) + alpha * q125) / pos))
        row.update(
            k2_bin_ub=b_ub,
            k2_rc_ub=rc_full["ub"],
            full_vocab_diff=rc_full["full_vocab_diff"],
            mult_coupling_success_lb=mc["coupling_success_lb"],
            reps=reps, complete_count=k_ok, delivery=deliv,
            lcb95=lcb95, lcb99=lcb99, lcb_bonf_99=lcb_bonf,
            margin_lcb99=lcb99 - rc_full["ub"],
            margin_bonf_99=lcb_bonf - rc_full["ub"],
            m1_pair_rej_k2=2.0 / z2,
            m1_lemmaW_a125_lb=lemmaW_m1,
            m1_reversal_factor=lemmaW_m1 / (2.0 / z2),
            mean_paid=float(paid.mean()),
        )
    return row


def run_module_e_moderate_batch_125(workers: int) -> dict:
    print("\n=== MODULE E: MODERATE-BATCH FROZEN POINT (alpha=1.25, M=4096, n=16384 [r=4.00]) ===", flush=True)
    out = dict(frozen_protocol=FROZEN_125, models={})
    for mname, (mdir, exp_sha) in MODEL_SPECS.items():
        npy = mdir / "full_vocab.npy"
        man = json.loads((mdir / "full_vocab.manifest.json").read_text())
        assert v.sha256_file(npy) == exp_sha
        if mname == "qwen25_1p5b":
            dev_idx, hold_idx = v.split_s3(man)
            dev_set = set(dev_idx)
            tasks = [
                (mname, i, man["ids"][i], man["domains"][i],
                 "dev" if i in dev_set else "holdout", str(npy), 128)
                for i in range(len(man["ids"]))
            ]
        else:
            tasks = [
                (mname, i, man["ids"][i], man["domains"][i], "zero_retune", str(npy), 256)
                for i in range(len(man["ids"]))
            ]
        with ProcessPoolExecutor(max_workers=workers, initializer=_init_sand) as pool:
            rows = list(pool.map(_eval_125_worker, tasks))

        def summarize_subset(sub_rows, label):
            gate = [r for r in sub_rows if r["passes"]]
            if not gate:
                print(f"  {mname:13s} [{label:11s}]: gate=0/{len(sub_rows)}", flush=True)
                return dict(n_prefixes=len(sub_rows), gate_count=0)
            tot_k = sum(r["complete_count"] for r in gate)
            tot_n = sum(r["reps"] for r in gate)
            md = tot_k / tot_n
            mu = float(np.mean([r["k2_rc_ub"] for r in gate]))
            plcb95 = v.clopper_pearson_lcb(tot_k, tot_n, 0.05)
            plcb99 = v.clopper_pearson_lcb(tot_k, tot_n, 0.01)
            hlcb99 = max(0.0, md - math.sqrt(math.log(100.0) / (2.0 * tot_n)))
            bw = sum(r["margin_bonf_99"] > 0 for r in gate)
            w99 = sum(r["margin_lcb99"] > 0 for r in gate)
            print(f"  {mname:13s} [{label:11s}]: gate={len(gate):2d}/{len(sub_rows)}, deliv={md*100:5.2f}%, "
                  f"LCB99={plcb99*100:5.2f}%, Hoeff99={hlcb99*100:5.2f}%, k2_RC_UB={mu*100:.4f}%, "
                  f"margin99={(plcb99-mu)*100:+.2f}pp, Bonf_wins={bw}/{len(gate)}", flush=True)
            return dict(
                n_prefixes=len(sub_rows), gate_count=len(gate),
                total_runs=tot_n, total_complete=tot_k,
                mean_delivery=md, mean_k2_rc_ub=mu,
                pooled_lcb95=plcb95, pooled_lcb99=plcb99, hoeffding_lcb99=hlcb99,
                regime_margin_lcb99=plcb99 - mu, regime_margin_hoeffding99=hlcb99 - mu,
                per_prefix_lcb99_wins=w99, per_prefix_bonf_99_wins=bw,
                prefixes=gate,
            )

        if mname == "qwen25_1p5b":
            out["models"]["qwen25_1p5b_dev"] = summarize_subset([r for r in rows if r["split"] == "dev"], "dev")
            out["models"]["qwen25_1p5b_holdout"] = summarize_subset([r for r in rows if r["split"] == "holdout"], "holdout")
        else:
            out["models"][mname] = summarize_subset(rows, "zero_retune")
    return out


# ===== MODULE F: SAME-TARGET UNIFORM U_N FINITE-BUDGET DELIVERY REVERSAL =====

def _uniform_worker(task):
    N, M, r_val = task
    p = np.full(N, 1.0 / N, dtype=np.float64)
    cdf = np.cumsum(p); cdf[-1] = 1.0
    n = int(round(r_val * M / 128)) * 128
    beta = 0.30; alpha = 1.30; L = 0.15
    Z2 = 1.0 / N

    # Companion Phantom-Spike universal k=2 upper bound
    ps = phantom_spike_k2_ub(Z2, M, n)
    b_ub, _ = v.exact_binomial_certificate(p, M, n)

    # M=1 reversal: Lemma W vs leaveout_k2_dyadic (empirical 4000 runs)
    lemmaW_m1 = 0.70 * N + 1.30
    mendo_m1 = (1.0 + (N ** 0.70)) / (N ** (-0.30))
    ss_m1 = np.array([v.seed_u64("unif_m1_src", N, r) for r in range(4000)], dtype=np.uint64)
    ms_m1 = np.array([v.seed_u64("unif_m1_mth", N, r) for r in range(4000)], dtype=np.uint64)
    c_m1, _, u_m1 = run_baseline_batch(_SAND_BASE, "leaveout_k2", cdf, 1, 1_000_000, 1, 0.0, 0, ss_m1, ms_m1)
    assert int(c_m1.sum()) == 4000
    lo_m1_mean = float(u_m1.mean())

    # Batch literal runs
    R_rpm = 400
    ss = np.array([v.seed_u64("unif_rpm_src", N, M, r) for r in range(R_rpm)], dtype=np.uint64)
    ms = np.array([v.seed_u64("unif_rpm_mth", N, M, r) for r in range(R_rpm)], dtype=np.uint64)
    comp, paid, used = v.run_literal_batch(_SAND_LIB, cdf, M, n, 128, beta, L, 1024, 0.03, 16, ss, ms)
    k_ok = int(comp.sum())

    base_res = {}
    R_b = 100
    for bname, kind, fB in [
        ("mendo_serial_a130", "mendo_serial", 0),
        ("pair_rej_k2", "pair_rej_k2", 0),
        ("leaveout_k2_dyadic", "leaveout_k2", 0),
    ]:
        ssb = np.array([v.seed_u64("unif_b_src", bname, N, M, r) for r in range(R_b)], dtype=np.uint64)
        msb = np.array([v.seed_u64("unif_b_mth", bname, N, M, r) for r in range(R_b)], dtype=np.uint64)
        cb, _, _ = run_baseline_batch(_SAND_BASE, kind, cdf, M, n, 128, beta, fB, ssb, msb)
        base_res[bname] = dict(reps=R_b, complete=int(cb.sum()), delivery=int(cb.sum()) / R_b)

    return dict(
        N=N, M=M, r=r_val, n=n, alpha=alpha, L=L,
        same_target="q_1.30(U_N) = q_2(U_N) = U_N (algorithm receives ZERO uniformity promise)",
        m1_leaveout_k2_emp=lo_m1_mean,
        m1_lemmaW_a130_lb=lemmaW_m1,
        m1_mendo_a130_mean=mendo_m1,
        m1_reversal_factor=lemmaW_m1 / lo_m1_mean,
        k2_bin_ub=b_ub,
        k2_phantom_spike_ub=ps["ub"],
        k2_phantom_spike_log10_ub=ps["log10_ub"],
        phantom_threshold_r=0.804737854124365 * math.sqrt(N),
        raw_pilot_marked=dict(
            reps=R_rpm, complete=k_ok, delivery=k_ok / R_rpm,
            lcb95=v.clopper_pearson_lcb(k_ok, R_rpm, 0.05),
            lcb99=v.clopper_pearson_lcb(k_ok, R_rpm, 0.01),
            mean_paid=float(paid.mean()),
            mean_paid_over_M=float(paid.mean()) / M,
        ),
        concrete_baselines=base_res,
    )


def run_module_f_uniform(workers: int) -> dict:
    print("\n=== MODULE F: SAME-TARGET UNIFORM U_N FINITE-BUDGET DELIVERY REVERSAL ===", flush=True)
    configs = [
        (256, 16384, 11.50),
        (1024, 16384, 20.00),
        (4096, 16384, 32.00),
    ]
    with ProcessPoolExecutor(max_workers=min(workers, len(configs)), initializer=_init_sand) as pool:
        rows = list(pool.map(_uniform_worker, configs))
    for r in rows:
        rpm = r["raw_pilot_marked"]
        print(f"  U_{r['N']:4d} (M={r['M']}, r={r['r']:5.2f} < r*_phantom={r['phantom_threshold_r']:5.2f}): "
              f"M=1 k2_lo={r['m1_leaveout_k2_emp']:5.1f} vs a130_LB={r['m1_lemmaW_a130_lb']:6.1f} ({r['m1_reversal_factor']:4.1f}x) | "
              f"Batch rpm={rpm['delivery']*100:6.2f}% (LCB99={rpm['lcb99']*100:5.2f}%, paid/M={rpm['mean_paid_over_M']:.2f}) "
              f"vs k2_phantom=10^({r['k2_phantom_spike_log10_ub']:.1f}), bin_UB={r['k2_bin_ub']:.2f}", flush=True)
    return dict(cases=rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=36)
    parser.add_argument("--out", type=Path, default=HERE / "extended_cpu_audit_receipt.json")
    args = parser.parse_args()

    t0 = time.time()
    v.compile_cpp()
    base_lib = load_base_lib()

    mod_a = run_module_a_unit_tests(base_lib)
    mod_b = run_module_b_mistral_and_uncond(args.workers)
    mod_c = run_module_c_sandwich(args.workers, mod_b)
    mod_d = run_module_d_phase_diagrams(args.workers)
    mod_e = run_module_e_moderate_batch_125(args.workers)
    mod_f = run_module_f_uniform(args.workers)

    receipt = dict(
        scope="Extended 48-core Colab CPU suite (ZERO GPU): 4-family external validation, 5-way order-reversal sandwich, 2D Goldilocks phase diagrams, moderate-batch alpha=1.25 frozen transfer, and same-target Uniform U_N reversal.",
        literal_marked_cpp_sha256=v.sha256_file(HERE / "literal_marked.cpp"),
        concrete_baselines_cpp_sha256=v.sha256_file(BASE_CPP),
        verify_script_sha256=v.sha256_file(HERE / "verify_k2_vs_fractional.py"),
        extended_script_sha256=v.sha256_file(Path(__file__).resolve()),
        module_a_unit_tests=mod_a,
        module_b_mistral_and_uncond=mod_b,
        module_c_sandwich_and_reversal=mod_c,
        module_d_phase_diagrams=mod_d,
        module_e_moderate_batch_a125=mod_e,
        module_f_uniform_same_target=mod_f,
        elapsed_seconds=time.time() - t0,
    )
    args.out.write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"\nALL 6 MODULES COMPLETE! Saved: {args.out} ({receipt['elapsed_seconds']:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
