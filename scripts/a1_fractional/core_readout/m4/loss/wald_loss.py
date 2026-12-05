#!/usr/bin/env python3
"""Focused CPU-only calibration of Wald's loss regimes; no answer pools or GPU."""
import argparse
import hashlib
import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path

import numpy as np

P = argparse.ArgumentParser(description=__doc__)
P.add_argument("--repo", type=Path, required=True)
P.add_argument("--out", type=Path, required=True)
P.add_argument("--seed", type=int, default=20261203)
P.add_argument("--tune", type=int, default=768)
P.add_argument("--test", type=int, default=3072)
P.add_argument("--boot", type=int, default=2500)
ARGS = P.parse_args()
CODE = ARGS.repo.resolve() / "Claude_worksapce/a1_theory_exps"
sys.path.insert(0, str(CODE))
from common import BudgetExceeded, Categorical, run_method

CAP = 2048
TAUS = (16, 64, 256, 1024, CAP)
EX = ("two_stage", "rejection")
METHODS = ("wald", *EX)
ALPHAS = ("9/4", "5/2", "11/4")
LAWS = {
    "binary_p90": (0.9, 0.1),
    "head_p55_64": [0.55] + [0.45 / 63] * 63,
    "zipf_n256_s1": 1 / np.arange(1, 257, dtype=float),
    "zipf_n256_s1p5": np.arange(1, 257, dtype=float) ** -1.5,
    "zipf_n256_s2p5": np.arange(1, 257, dtype=float) ** -2.5,
    "zipf_n256_s4": np.arange(1, 257, dtype=float) ** -4.,
}

class Source(Categorical):
    BLOCK = 64  # FIFO iid oracle, count only released labels; cheap for concentrated cases.

def s(*parts):
    b = "/".join(map(str, (ARGS.seed, *parts))).encode()
    return int.from_bytes(hashlib.sha256(b).digest()[:8], "little")

def gen(law, alpha, phase, n):
    costs = np.empty((n, len(METHODS)), dtype=np.int32)
    event = np.zeros_like(costs, dtype=bool)
    for i in range(n):
        stream_seed = s(law, alpha, phase, i, "iid")
        for j, method in enumerate(METHODS):
            o = Source(LAWS[law], stream_seed)
            o.start_output(CAP)
            rng = random.Random(s(law, alpha, phase, i, method, "internal-coins"))
            try:
                run_method(method, o, rng, alpha)
                event[i, j] = True
                costs[i, j] = o.n
            except BudgetExceeded:
                # BudgetExceeded counts a denied (cap+1)th request internally; not a physical draw.
                costs[i, j] = CAP
    return costs, event

def wilson(x):
    x = np.asarray(x)
    n = x.size
    h, z = x.mean(), 1.959963984540054
    d = 1 + z*z/n
    radius = z*math.sqrt(h*(1-h)/n + z*z/(4*n*n))
    return [max(0., (h + z*z/(2*n) - radius)/d), min(1., (h + z*z/(2*n) + radius)/d)]

def interval(z):
    return [float(x) for x in np.quantile(z, [.025, .975])]

def summarize(law, alpha, dev, held):
    tc, te = dev
    hc, he = held
    rr = []
    for tau in TAUS:
        train = np.minimum(tc, tau)
        # Select the lower RMST baseline on separate data. The comparison and its CI then use only held-out seeds.
        j = min(range(1, len(METHODS)), key=lambda k: (train[:, k].mean(), k))
        rm = np.minimum(hc, tau)
        ev = he & (hc <= tau)
        rng = np.random.default_rng(s(law, alpha, tau, "bootstrap"))
        brm, bev = [], []
        for start in range(0, ARGS.boot, 100):
            u = rng.integers(len(rm), size=(min(100, ARGS.boot-start), len(rm)))
            brm.append(rm[u].mean(axis=1))
            bev.append(ev[u].mean(axis=1))
        b = np.vstack(brm)
        be = np.vstack(bev)
        rot = b[:, 0] / b[:, j]
        row = {
            "family": law, "alpha": alpha, "cap": tau, "baseline": METHODS[j],
            "selected_by_tune_RMST": dict(zip(METHODS, train.mean(axis=0).tolist())),
            "wald_over_baseline_RMST": float(rm[:,0].mean()/rm[:,j].mean()),
            "ratio_ci95": interval(rot),
            "wald_minus_baseline_RMST": float((rm[:,0]-rm[:,j]).mean()),
            "rmst_diff_ci95": interval(b[:,0]-b[:,j]),
            "wald_minus_baseline_delivery": float(ev[:,0].mean()-ev[:,j].mean()),
            "delivery_diff_ci95": interval(be[:,0]-be[:,j]),
            "delivery_discordant": int((ev[:,0] != ev[:,j]).sum()),
            "metric": {},
        }
        for k, name in enumerate(METHODS):
            row["metric"][name] = {
                "rmst": float(rm[:,k].mean()), "rmst_ci95": interval(b[:,k]),
                "completion": float(ev[:,k].mean()), "completion_ci95": wilson(ev[:,k]),
                "not_delivered": int((~ev[:,k]).sum()),
                # All censoring administrative, beyond the restricted horizon. KM via empirical event frequency.
                "survival_at_cap": float(1-ev[:,k].mean()),
            }
        rr.append(row)
    return rr

def fmt(x):
    a,b=x["metric"]["wald"],x["metric"][x["baseline"]]
    lo,hi=x["ratio_ci95"]
    u,v=x["delivery_diff_ci95"]
    return (f"| {x['family']} | {x['alpha']} | {x['cap']} | {x['baseline']} | "
            f"{a['rmst']:.2f} / {b['rmst']:.2f} | {x['wald_over_baseline_RMST']:.3f} [{lo:.3f}, {hi:.3f}] | "
            f"{100*a['completion']:.1f}% / {100*b['completion']:.1f}% | "
            f"{100*x['wald_minus_baseline_delivery']:+.1f} [{100*u:+.1f}, {100*v:+.1f}] pp |")

def main():
    ARGS.out.mkdir(exist_ok=True, parents=True)
    source_paths=(CODE/"common.py",CODE.parent/"A_STAR_Long/calm_quality/fractional_power.py",CODE.parent/"A_STAR_Long/calm_quality/collision_power.py")
    manifest = {
        "git":subprocess.check_output(["git","-C",str(ARGS.repo),"rev-parse","HEAD"],text=True).strip(),
        "runner_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "sources":{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in source_paths},
        "numpy":np.__version__, "seed":ARGS.seed, "tune":ARGS.tune, "test":ARGS.test,"boot":ARGS.boot,
        "taus":list(TAUS), "alphas":list(ALPHAS),"methods":list(METHODS),
        "pmf":{k:(np.asarray(v)/sum(v)).tolist() for k,v in LAWS.items()},
    }
    m = ARGS.out/"manifest.json"
    if m.exists() and json.loads(m.read_text()) != manifest:
        raise RuntimeError("output manifest mismatch; select a new --out directory")
    m.write_text(json.dumps(manifest, indent=2) + "\n")
    rows = []
    for law in LAWS:
        for alpha in ALPHAS:
            raw = ARGS.out / f"{law}_{alpha.replace('/','-')}.npz"
            if not raw.exists():
                a,b = gen(law, alpha, "tune", ARGS.tune)
                x,y = gen(law, alpha, "test", ARGS.test)
                tmp = raw.with_suffix(".tmp.npz")
                np.savez_compressed(tmp, tune_t=a,tune_d=b,test_t=x,test_d=y)
                os.replace(tmp, raw)
            with np.load(raw) as d:
                rows.extend(summarize(law, alpha, (d["tune_t"],d["tune_d"]), (d["test_t"],d["test_d"])))
            print(law,alpha,"done",flush=True)
    (ARGS.out/"summary.json").write_text(json.dumps(rows,indent=2)+"\n")
    table=["| 分布 | α | 抽数上限 | 比较基线 | RMST Wald / 基线 | 比值 (95% CI) | 交付 Wald / 基线 | Wald 交付差 (95% CI) |",
           "|---|---|---:|---|---:|---:|---:|---:|"]
    script=Path(__file__).resolve()
    report=["# Wald 在集中分布 / Zipf 的有限预算代价","",
            f"已跑完 {len(LAWS)} 种有限分布 × {len(ALPHAS)} 个指数。每个单元 {ARGS.tune} 个调参种子、{ARGS.test} 个独立评估种子；同一试次共享原始 IID 随机流，各算法独立内部随机。seed={ARGS.seed}。",
            "RMST(τ)=E[min(T,τ)]，只计原始抽数，不等于墙钟；未交付保留在分母。每个 τ 在开发集独立选 CFTP+Mendo 和早停拒绝中 RMST 最低者，测试集不重新选。",
            "超时均为行政截尾；在 τ 内 KM 的 S(t) 就等于样本中未交付比例，事件恰在 τ 时计交付。交付率边际 Wilson，配对 RMST、比值及交付差为 percentile bootstrap 95%（逐格，非同时区间）。交付差零且没有不一致试次时区间退化；不能宣称总体差为零。",
            "这里不把截尾后按时输出的条件分布称为严格精确，只比较无限期时精确的算法。","",
            "## 主结果 α=2.75",*table,*[fmt(x) for x in rows if x['alpha']=="11/4" and x['cap'] in (16,64,256,CAP)],"",
            "## 复跑","", "```sh",
            f"P=\"$HOME/miniconda3/bin/python\"; D=\"$HOME/a1_runs/dots-m4-night/loss\"",
            f"OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \"$P\" -B \"$D/{script.name}\" --repo \"$HOME/paper_project/ICML_2027\" --out \"$D/replay\" --seed {ARGS.seed} --tune {ARGS.tune} --test {ARGS.test} --boot {ARGS.boot}",
            "```","","单元级原始数组和完整 {len(rows)} 个 α×分布×上限比较在 output 内，可按同一命令断点续跑。"]
    (ARGS.out/"REPORT.md").write_text("\n".join(report)+"\n")

if __name__=="__main__":
    main()
