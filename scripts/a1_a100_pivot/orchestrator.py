"""Continuous, zero-idle A100 experiment orchestrator for CALM + Dual-View Marginal-OPPD.

Streams compact SHA-256 verified scalar receipts to results/local_runs/a1-pivot-20261202/
while keeping full trajectories on the Colab VM. Auto-reconnects on transient Colab
socket drops and automatically rolls through all stages so A100 never idles >15 min.
"""

import argparse
import fcntl
import hashlib
import io
import json
from pathlib import Path
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT_DIR = ROOT / "results/local_runs/a1-pivot-20261202"
FRAC_SRC = Path("/Users/misaya.yanghejazfs.com.au/paper_project/archive/worktrees/a1-fractional-20261203/experiments/a1_fractional")
FRAC_OUT_DIR = ROOT / "results/local_runs/a1-fractional-confirm-20261203"
MATH500_PATH = ROOT / "results/local_runs/a1-colab-prep-20261202/math500.public.jsonl"
OLD_PANEL_PATH = ROOT / "experiments/a1_colab/panel.json"

QWEN_MODEL = "Qwen/Qwen2.5-7B-Instruct"
QWEN_REV = "a09a35458c702b33eeacc393d103063234e8bc28"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_unseen_level45_problems():
    """Deterministically split unseen MATH500 Level 4-5 problems into dev100 + heldout."""
    old_panel = json.loads(OLD_PANEL_PATH.read_text())
    excluded = set(old_panel.get("development", [])) | set(old_panel.get("pilot", []))
    rows = [json.loads(line) for line in MATH500_PATH.read_text().splitlines() if line.strip()]
    hard = [r for r in rows if r.get("level") in (4, 5) and r["unique_id"] not in excluded]
    hard.sort(key=lambda r: (-(r["level"]), r["unique_id"]))
    rng = random.Random(20261202)
    rng.shuffle(hard)
    dev100 = hard[:100]
    heldout = hard[100:]
    return dev100, heldout


def build_bundle(out_dir: Path):
    """Pack samplers.py, calm_worker.py, dualview_worker.py into a deterministic zip."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for fname in ("samplers.py", "calm_worker.py", "dualview_worker.py"):
            info = zipfile.ZipInfo(fname, date_time=(2026, 12, 2, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, (HERE / fname).read_bytes())
    payload = buf.getvalue()
    sha = sha256_bytes(payload)
    zip_path = out_dir / f"pivot-{sha[:16]}.zip"
    if not zip_path.exists():
        out_dir.mkdir(parents=True, exist_ok=True)
        zip_path.write_bytes(payload)
    return zip_path, sha


def build_fractional_bundle(out_dir: Path):
    """Pack untouched frozen a1_fractional files + our M4-mirrored worker."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        files = [
            (FRAC_SRC / "fractional_power.py", "fractional_power.py"),
            (FRAC_SRC / "calibrated_power.py", "calibrated_power.py"),
            (FRAC_SRC / "gpu/protocol.py", "gpu/protocol.py"),
            (FRAC_SRC / "gpu/contexts.json", "gpu/contexts.json"),
            (FRAC_SRC / "gpu/runner.py", "gpu/runner.py"),
            (FRAC_SRC / "gpu/analysis.py", "gpu/analysis.py"),
            (HERE / "fractional_confirm_worker.py", "fractional_confirm_worker.py"),
        ]
        for src_path, arc_name in files:
            info = zipfile.ZipInfo(arc_name, date_time=(2026, 12, 3, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, src_path.read_bytes())
    payload = buf.getvalue()
    sha = sha256_bytes(payload)
    zip_path = out_dir / f"frac-confirm-{sha[:16]}.zip"
    if not zip_path.exists():
        out_dir.mkdir(parents=True, exist_ok=True)
        zip_path.write_bytes(payload)
    return zip_path, sha


REMOTE_FRAC_BOOTSTRAP = r"""
import hashlib, json, os, subprocess, sys, zipfile
from pathlib import Path

nonce = job['nonce']
name = 'frac-confirm-' + sha[:16] + '.zip'
archive = next((p for p in (Path('/content') / name, Path('/') / name, Path.cwd() / name) if p.is_file()), None)
if archive is None or hashlib.sha256(archive.read_bytes()).hexdigest() != sha:
    raise RuntimeError('Fractional bundle missing or SHA mismatch')

work = Path('/content') / ('a1-frac-work-' + sha[:16])
work.mkdir(exist_ok=True)
with zipfile.ZipFile(archive) as z:
    z.extractall(work)

py = Path('/content/a1-calm-env-py312/bin/python')
if not py.exists():
    raise RuntimeError('Expected /content/a1-calm-env-py312 to exist from CALM stages')

jobfile = work / ('job-' + nonce + '.json')
jobfile.write_text(json.dumps(job))
with subprocess.Popen(
    [str(py), '-u', str(work / 'fractional_confirm_worker.py'), str(jobfile)],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace',
    env=dict(os.environ, HF_HUB_DISABLE_IMPLICIT_TOKEN='1'),
) as child:
    for line in child.stdout:
        print(line, end='', flush=True)
    code = child.wait()
if code:
    raise RuntimeError(f'fractional_confirm_worker exited {code}')
"""


REMOTE_CALM_BOOTSTRAP = r"""
import hashlib, io, json, os, shutil, subprocess, sys, urllib.request, zipfile
from pathlib import Path

nonce = job['nonce']
name = 'pivot-' + sha[:16] + '.zip'
archive = next((p for p in (Path('/content') / name, Path('/') / name, Path.cwd() / name) if p.is_file()), None)
if archive is None or hashlib.sha256(archive.read_bytes()).hexdigest() != sha:
    raise RuntimeError('Pivot bundle missing or SHA mismatch')

work = Path('/content') / ('a1-pivot-work-' + sha[:16])
work.mkdir(exist_ok=True)
with zipfile.ZipFile(archive) as z:
    z.extractall(work)

def logged(cmd, **kwargs):
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', **kwargs) as child:
        for line in child.stdout:
            print(line, end='', flush=True)
        code = child.wait()
    if code:
        raise RuntimeError(f'{Path(cmd[0]).name} exited {code}')

tools = Path('/content/a1-ready-tools')
tools.mkdir(exist_ok=True)
uv = shutil.which('uv') or str(tools / 'uv-0.9.27')
if not Path(uv).is_file() and shutil.which('uv') is None:
    url = 'https://files.pythonhosted.org/packages/15/19/b35928e55307beb69b60b88446df3cb8d7ff3ba0993fc2214a43266c17d1/uv-0.9.27-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl'
    wheel = urllib.request.urlopen(url, timeout=90).read()
    with zipfile.ZipFile(io.BytesIO(wheel)) as z:
        entry = next(n for n in z.namelist() if n.endswith('.data/scripts/uv'))
        tmp = tools / ('uv-' + nonce + '.part')
        tmp.write_bytes(z.read(entry))
        tmp.chmod(0o755)
        tmp.replace(Path(uv))

envdir = Path('/content/a1-calm-env-py312')
py = envdir / 'bin/python'
check = "import torch, transformers; assert torch.cuda.is_available(); assert transformers.__version__ == '4.43.0'"
ok = py.exists() and subprocess.run([str(py), '-c', check], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
if not ok:
    if not py.exists():
        logged([str(uv), 'venv', '--python', '3.12', '--allow-existing', str(envdir)])
    logged([str(uv), 'pip', 'install', '--python', str(py),
            'torch', 'transformers==4.43.0', 'tokenizers==0.19.1', 'huggingface-hub==0.35.3',
            'safetensors>=0.4.3', 'accelerate>=0.30.1', 'sentencepiece', 'protobuf'])
    if subprocess.run([str(py), '-c', check]).returncode != 0:
        raise RuntimeError('CALM env verification failed')

jobfile = work / ('job-' + nonce + '.json')
jobfile.write_text(json.dumps(job))
logged([str(py), '-u', str(work / 'calm_worker.py'), str(jobfile)],
       env=dict(os.environ, HF_HUB_DISABLE_IMPLICIT_TOKEN='1'))
"""

REMOTE_DUALVIEW_BOOTSTRAP = r"""
import hashlib, json, os, subprocess, sys, zipfile
from pathlib import Path

nonce = job['nonce']
name = 'pivot-' + sha[:16] + '.zip'
archive = next((p for p in (Path('/content') / name, Path('/') / name, Path.cwd() / name) if p.is_file()), None)
if archive is None or hashlib.sha256(archive.read_bytes()).hexdigest() != sha:
    raise RuntimeError('Pivot bundle missing or SHA mismatch')

work = Path('/content') / ('a1-pivot-work-' + sha[:16])
work.mkdir(exist_ok=True)
with zipfile.ZipFile(archive) as z:
    z.extractall(work)

def logged(cmd, **kwargs):
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', **kwargs) as child:
        for line in child.stdout:
            print(line, end='', flush=True)
        code = child.wait()
    if code:
        raise RuntimeError(f'{Path(cmd[0]).name} exited {code}')

py = next((p for p in (
    Path('/content/a1-ready-vllm012/bin/python'),
    Path('/content/a1-vllm-012-local/bin/python'),
    Path('/content/a1-vllm-012/bin/python'),
) if p.exists()), None)
if py is None:
    raise RuntimeError('vLLM venv not found on VM')

# Ensure sympy is present (usually installed via torch)
if subprocess.run([str(py), '-c', 'import sympy'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
    uv = '/content/a1-ready-tools/uv-0.9.27'
    logged([uv, 'pip', 'install', '--python', str(py), 'sympy'])

jobfile = work / ('job-' + nonce + '.json')
jobfile.write_text(json.dumps(job))
logged([str(py), '-u', str(work / 'dualview_worker.py'), str(jobfile)],
       env=dict(os.environ, HF_HUB_DISABLE_IMPLICIT_TOKEN='1'))
"""


def build_jobs():
    dev100, heldout = load_unseen_level45_problems()
    jobs = [
        # Stage 1A: 5-min CALM-L probe (immediate proof of life + first real speedup & TV bias numbers)
        {
            "job_name": "01_calm_l_probe",
            "runner": "calm",
            "model_id": "cccczshao/CALM-L",
            "mode": "probe",
            "prompt_indices": [0, 5, 12, 20],
            "ks": [2, 4, 6, 8],
            "repeats": 2,
            "max_calls": 8192,
            "prefetch": 32,
            "bias_indices": [0, 5, 12, 20],
            "bias_ks": [3, 4, 6],
            "n_ref": 16384,
            "n_eval": 1000,
            "pair_indices": [0, 1, 2, 3],
            "powers": [[1, 1], [2, 1]],
            "poe_repeats": 2,
            "poe_max_calls": 16384,
            "expected_slices": 12,
        },
        # Stage 1B: CALM-L full 48-context single-source wall-clock benchmark (k=2,3,4,6,8)
        {
            "job_name": "02_calm_l_single48",
            "runner": "calm",
            "model_id": "cccczshao/CALM-L",
            "mode": "single_bench",
            "prompt_indices": list(range(48)),
            "ks": [2, 3, 4, 6, 8],
            "repeats": 3,
            "max_calls": 8192,
            "prefetch": 32,
            "expected_slices": 48,
        },
        # Stage 1C: CALM-L full 16-context TV bias audit
        {
            "job_name": "03_calm_l_bias16",
            "runner": "calm",
            "model_id": "cccczshao/CALM-L",
            "mode": "bias_audit",
            "bias_indices": list(range(0, 48, 3)),
            "bias_ks": [2, 3, 4, 6, 8],
            "n_ref": 16384,
            "n_eval": 2000,
            "expected_slices": 16,
        },
        # Stage 1D: CALM-L full 36-pair multi-context PoE benchmark
        {
            "job_name": "04_calm_l_poe36",
            "runner": "calm",
            "model_id": "cccczshao/CALM-L",
            "mode": "poe_bench",
            "pair_indices": list(range(36)),
            "powers": [[1, 1], [2, 1], [2, 2]],
            "poe_repeats": 3,
            "poe_max_calls": 16384,
            "prefetch": 32,
            "expected_slices": 36,
        },
        # Stage 1E: CALM-L end-to-end 16-chunk autoregressive generation timing
        {
            "job_name": "05_calm_l_ar12",
            "runner": "calm",
            "model_id": "cccczshao/CALM-L",
            "mode": "autoregressive_bench",
            "ar_indices": list(range(12)),
            "ar_ks": [2, 3, 4],
            "n_chunks": 16,
            "expected_slices": 12,
        },
    ]

    # Stage 2: Qwen2.5-7B-Instruct Level 4-5 dual-view first 50 problems (dev_00 & dev_01)
    for ci in range(2):
        sub = dev100[ci * 25:(ci + 1) * 25]
        jobs.append({
            "job_name": f"06_qwen_dualview_dev_{ci:02d}",
            "runner": "dualview",
            "model": QWEN_MODEL,
            "model_revision": QWEN_REV,
            "problems": sub,
            "n_samples": 32,
            "max_tokens": 2048,
            "shard_size": 5,
            "expected_slices": 5,
        })

    # PRIORITY INSERTION: Frozen CALM-L Fractional Powering (alpha=2.75) A100 Confirmation (904 cells, ~20 min)
    jobs.append({
        "job_name": "06b_calm_l_fractional_confirm",
        "runner": "fractional_confirm",
        "through": "holdout",
        "expected_slices": 904,
    })

    # Stage 3: Scale CALM up to 1.82B CALM-XL (single + bias + PoE)
    jobs.extend([
        {
            "job_name": "07_calm_xl_single48",
            "runner": "calm",
            "model_id": "cccczshao/CALM-XL",
            "mode": "single_bench",
            "prompt_indices": list(range(48)),
            "ks": [2, 3, 4, 6, 8],
            "repeats": 3,
            "max_calls": 8192,
            "prefetch": 32,
            "expected_slices": 48,
        },
        {
            "job_name": "08_calm_xl_poe36",
            "runner": "calm",
            "model_id": "cccczshao/CALM-XL",
            "mode": "poe_bench",
            "pair_indices": list(range(36)),
            "powers": [[1, 1], [2, 1], [2, 2]],
            "poe_repeats": 3,
            "poe_max_calls": 16384,
            "prefetch": 32,
            "expected_slices": 36,
        },
        {
            "job_name": "09_calm_xl_bias16",
            "runner": "calm",
            "model_id": "cccczshao/CALM-XL",
            "mode": "bias_audit",
            "bias_indices": list(range(0, 48, 3)),
            "bias_ks": [2, 3, 4, 6, 8],
            "n_ref": 16384,
            "n_eval": 2000,
            "expected_slices": 16,
        },
    ])

    # Remaining Qwen dev51-100 problems after CALM-XL
    for ci in range(2, 4):
        sub = dev100[ci * 25:(ci + 1) * 25]
        jobs.append({
            "job_name": f"06_qwen_dualview_dev_{ci:02d}",
            "runner": "dualview",
            "model": QWEN_MODEL,
            "model_revision": QWEN_REV,
            "problems": sub,
            "n_samples": 32,
            "max_tokens": 2048,
            "shard_size": 5,
            "expected_slices": 5,
        })

    # Stage 4: Remaining unseen MATH500 Level 4-5 problems (held-out / LoRA pool)
    chunk_sz = 25
    for ci, st in enumerate(range(0, len(heldout), chunk_sz)):
        sub = heldout[st:st + chunk_sz]
        if not sub:
            continue
        jobs.append({
            "job_name": f"10_qwen_dualview_heldout_{ci:02d}",
            "runner": "dualview",
            "model": QWEN_MODEL,
            "model_revision": QWEN_REV,
            "problems": sub,
            "n_samples": 32,
            "max_tokens": 2048,
            "shard_size": 5,
            "expected_slices": (len(sub) + 4) // 5,
        })

    # Stage 5: High-repeat CALM-L / CALM-XL tightening (keeps A100 productively busy)
    jobs.append({
        "job_name": "11_calm_l_tight10",
        "runner": "calm",
        "model_id": "cccczshao/CALM-L",
        "mode": "single_bench",
        "prompt_indices": list(range(48)),
        "ks": [2, 3, 4, 6, 8],
        "repeats": 10,
        "max_calls": 8192,
        "prefetch": 32,
        "expected_slices": 48,
    })

    return jobs


def write_live_summary(out_dir: Path):
    """Regenerate a compact markdown live summary from verified local slices."""
    lines = ["# A100 Pivot 实时结果汇总", ""]
    # Summarize CALM single-source jobs
    for jdir in sorted(out_dir.iterdir()):
        if not jdir.is_dir():
            continue
        slices = sorted(jdir.glob("*.json"))
        if not slices:
            continue
        items = [json.loads(p.read_text()) for p in slices]
        jname = jdir.name
        if "single" in jname or "probe" in jname:
            singles = [x for x in items if x.get("mode") in ("probe", "single_bench") and "summary" in x]
            if singles:
                lines.append(f"## {jname} · 单源 $T=1/k$（已完成 {len(singles)} 语境）")
                ks = sorted(singles[0]["summary"].keys(), key=int)
                methods = list(singles[0]["summary"][ks[0]].keys())
                lines.append("| k | " + " | ".join(methods) + " |")
                lines.append("|---:|" + "|".join(["---:"] * len(methods)) + "|")
                for k in ks:
                    row_cells = []
                    for m in methods:
                        ms_vals = [x["summary"][k][m]["mean_ms"] for x in singles if k in x["summary"]]
                        c_vals = [x["summary"][k][m]["mean_calls"] for x in singles if k in x["summary"]]
                        cens = sum(x["summary"][k][m]["censored"] for x in singles if k in x["summary"])
                        ntot = sum(x["summary"][k][m]["n"] for x in singles if k in x["summary"])
                        row_cells.append(f"{statistics.median(ms_vals):.1f}ms / {statistics.median(c_vals):.0f}c ({cens}/{ntot}截)")
                    lines.append(f"| {k} | " + " | ".join(row_cells) + " |")
                lines.append("")
        if "bias" in jname or "probe" in jname:
            biases = [x for x in items if x.get("mode") == "bias_audit"]
            if biases:
                lines.append(f"## {jname} · CALM 官方批近似 TV 偏差审计（{len(biases)} 语境）")
                ks = sorted(biases[0]["bias_by_k"].keys(), key=int)
                lines.append("| k | CALM-N200 中位 TV | Leave-Out 精确中位 TV | CALM 降级率 | 精确中位调用 |")
                lines.append("|---:|---:|---:|---:|---:|")
                for k in ks:
                    tva = statistics.median(x["bias_by_k"][k]["tv_calm_official_N200"] for x in biases)
                    tve_list = [x["bias_by_k"][k]["tv_leaveout_exact"] for x in biases if x["bias_by_k"][k]["tv_leaveout_exact"] is not None]
                    tve = statistics.median(tve_list) if tve_list else float("nan")
                    fb = statistics.mean(x["bias_by_k"][k]["calm_fallback_rate"] for x in biases)
                    mc_list = [x["bias_by_k"][k]["exact_mean_calls"] for x in biases if x["bias_by_k"][k]["exact_mean_calls"] is not None]
                    mc = statistics.median(mc_list) if mc_list else float("nan")
                    lines.append(f"| {k} | {tva:.4f} | {tve:.4f} | {fb:.1%} | {mc:.1f} |")
                lines.append("")
        if "poe" in jname or "probe" in jname:
            poes = [x for x in items if x.get("mode") == "poe_bench"]
            if poes:
                lines.append(f"## {jname} · 双条件 PoE 真机墙钟（{len(poes)} 对语境）")
                pkeys = list(poes[0]["summary"].keys())
                methods = list(poes[0]["summary"][pkeys[0]].keys())
                lines.append("| 指数 | " + " | ".join(methods) + " |")
                lines.append("|---|" + "|".join(["---:"] * len(methods)) + "|")
                for pk in pkeys:
                    cells = []
                    for m in methods:
                        ms_v = [x["summary"][pk][m]["mean_ms"] for x in poes]
                        c_v = [x["summary"][pk][m]["mean_calls"] for x in poes]
                        cens = sum(x["summary"][pk][m]["censored"] for x in poes)
                        ntot = sum(x["summary"][pk][m]["n"] for x in poes)
                        cells.append(f"{statistics.median(ms_v):.1f}ms / {statistics.median(c_v):.0f}c ({cens}/{ntot}截)")
                    lines.append(f"| {pk} | " + " | ".join(cells) + " |")
                lines.append("")

    # Aggregate all Qwen dual-view dev problems
    dev_probs = []
    for jdir in sorted(out_dir.glob("06_qwen_dualview_dev_*")):
        for p in sorted(jdir.glob("*.json")):
            dev_probs.extend(json.loads(p.read_text()).get("problems", []))
    if dev_probs:
        n = len(dev_probs)
        sym_p1 = statistics.mean(x["sym_p1"] for x in dev_probs)
        sym_p4 = statistics.mean(x["sym_p4"] for x in dev_probs)
        pot_p1 = statistics.mean(x["pot_p1"] for x in dev_probs)
        pot_p4 = statistics.mean(x["pot_p4"] for x in dev_probs)
        non_empty = [x for x in dev_probs if not x["empty_intersection"]]
        # When empty intersection, fallback to best single view (sym_p4) for overall product score
        p11_raw = statistics.mean(x["prod_1x1_acc"] for x in non_empty) if non_empty else 0.0
        p11_fb = statistics.mean((x["prod_1x1_acc"] if x["prod_1x1_acc"] is not None else x["sym_p4"]) for x in dev_probs)
        p21_fb = statistics.mean((x["prod_2x1_acc"] if x["prod_2x1_acc"] is not None else x["sym_p4"]) for x in dev_probs)
        p22_fb = statistics.mean((x["prod_2x2_acc"] if x["prod_2x2_acc"] is not None else x["sym_p4"]) for x in dev_probs)
        empty_rate = 1.0 - len(non_empty) / n
        lens = [x["len_stats"] for x in dev_probs if x.get("len_stats") and x["len_stats"].get("seq_p4_len") is not None]
        lines.append(f"## Stage 2 · Qwen2.5-7B Level 4–5 双视角天花板（已完成 {n}/100 题）")
        lines.append(f"- Symbolic: p1={sym_p1:.4f}, p4={sym_p4:.4f} | PoT: p1={pot_p1:.4f}, p4={pot_p4:.4f}")
        lines.append(f"- 双视角精确乘积 (含空交集回退): 1×1={p11_fb:.4f}, 2×1={p21_fb:.4f}, 2×2={p22_fb:.4f} | 非空子集 1×1={p11_raw:.4f} | 空交集率={empty_rate:.1%}")
        if lens:
            bl = statistics.mean(x["base_len"] for x in lens)
            ml = statistics.mean(x["marg_p4_len"] for x in lens)
            sl = statistics.mean(x["seq_p4_len"] for x in lens)
            sa = statistics.mean(x["seq_p4_acc"] for x in lens)
            lines.append(f"- 长度偏置诊断: base={bl:.1f} tok, 边缘 p^4={ml:.1f} tok, 序列级 p^4={sl:.1f} tok (序列 p^4 准确率={sa:.4f})")
        lines.append("")

    # Summarize frozen CALM-L fractional confirmation if present
    frac_cells_dir = FRAC_OUT_DIR / "cells"
    if frac_cells_dir.is_dir():
        frows = [json.loads(p.read_text()) for p in sorted(frac_cells_dir.glob("*.json"))]
        if frows:
            lines.append(f"## 06b_calm_l_fractional_confirm · CALM-L 分数幂 (α=2.75, 2s RMST, 已落盘 {len(frows)}/904 cells)")
            for st in ("canary", "dev", "holdout"):
                sub = [r for r in frows if r.get("stage") == st]
                if not sub:
                    continue
                arms = ("cftp_mendo", "direct", "joint", "calibrated")
                lines.append(f"### Stage `{st}` ({len(sub)} cells)")
                lines.append("| arm | n | delivered | RMST (s) | mean logical | mean physical |")
                lines.append("|---|---:|---:|---:|---:|---:|")
                for arm in arms:
                    ar = [r for r in sub if r.get("arm") == arm]
                    if not ar:
                        continue
                    deliv = sum(1 for r in ar if r["done"])
                    rmst = statistics.mean(r["rmst_observation_s"] for r in ar)
                    mlog = statistics.mean(r["logical"] for r in ar)
                    mphy = statistics.mean(r["physical"] for r in ar)
                    lines.append(f"| {arm} | {len(ar)} | {deliv}/{len(ar)} | {rmst:.4f} | {mlog:.1f} | {mphy:.1f} |")
                lines.append("")

    (out_dir / "LIVE_SUMMARY.md").write_text("\n".join(lines) + "\n")


def run_remote_job(session: str, job: dict, bundle_path: Path, bundle_sha: str, out_dir: Path):
    jname = job["job_name"]
    jdir = out_dir / jname
    jdir.mkdir(parents=True, exist_ok=True)
    done_marker = jdir / "_DONE.json"
    if done_marker.exists():
        print(f"[SKIP] {jname} already complete.", flush=True)
        return

    is_frac = job["runner"] == "fractional_confirm"
    if is_frac:
        use_bundle, use_sha = build_fractional_bundle(FRAC_OUT_DIR)
        bootstrap = REMOTE_FRAC_BOOTSTRAP
        FRAC_OUT_DIR.mkdir(parents=True, exist_ok=True)
    else:
        use_bundle, use_sha = bundle_path, bundle_sha
        bootstrap = REMOTE_CALM_BOOTSTRAP if job["runner"] == "calm" else REMOTE_DUALVIEW_BOOTSTRAP

    # Upload bundle (idempotent fast overwrite)
    subprocess.run(["colab", "upload", "-s", session, str(use_bundle), use_bundle.name], check=True)

    for attempt in range(5):
        nonce = uuid.uuid4().hex
        run_job = dict(job, nonce=nonce)
        if is_frac:
            # Restore already-mirrored manifest/tuning/cells/populations on retry
            restore = {}
            for p in FRAC_OUT_DIR.rglob("*.json"):
                rel = str(p.relative_to(FRAC_OUT_DIR))
                if rel.startswith(("manifest.json", "tuning.json", "cells/", "populations/")):
                    restore[rel] = p.read_text()
            if restore:
                run_job["restore_files"] = restore
        code = f"job={run_job!r}\nsha={use_sha!r}\n" + bootstrap
        compile(code, "<pivot-remote>", "exec")
        print(f"\n=== [{time.strftime('%H:%M:%S')}] START {jname} (attempt {attempt+1}/5) ===", flush=True)

        slice_re = re.compile(rf"PIVOT_SLICE {nonce} (\S+) ([0-9a-f]{{64}}) (\{{.*\}})")
        frac_re = re.compile(rf"FRAC_FILE {nonce} (\S+) ([0-9a-f]{{64}}) (\{{.*\}})")
        done = False
        conn_lost = False
        frac_count = 0
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "remote.py"
            script.write_text(code)
            cmd = ["colab", "exec", "-s", session, "--timeout", "0", "-f", str(script)]
            with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace") as proc:
                for line in proc.stdout:
                    fm = frac_re.search(line)
                    if fm:
                        relpath, expected_sha, raw_json = fm.groups()
                        raw_b = raw_json.encode("utf-8")
                        if sha256_bytes(raw_b) != expected_sha:
                            raise ValueError(f"SHA mismatch on fractional file {relpath}")
                        dst = FRAC_OUT_DIR / relpath
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        tmp_dst = dst.with_suffix(".tmp")
                        tmp_dst.write_bytes(raw_b)
                        tmp_dst.replace(dst)
                        frac_count += 1
                        if not relpath.startswith("cells/") or frac_count % 16 == 0:
                            print(f"[FRAC] mirrored {relpath} (total={frac_count})", flush=True)
                            write_live_summary(out_dir)
                        continue
                    m = slice_re.search(line)
                    if m:
                        key, expected_sha, raw_json = m.groups()
                        raw_b = raw_json.encode("utf-8")
                        if sha256_bytes(raw_b) != expected_sha:
                            raise ValueError(f"SHA mismatch on slice {jname}/{key}")
                        (jdir / f"{key}.json").write_bytes(raw_b)
                        print(f"[SLICE] {jname}/{key} verified ({len(raw_b)} B)", flush=True)
                        write_live_summary(out_dir)
                        continue
                    if f"PIVOT_DONE {nonce}" in line or f"FRAC_DONE {nonce}" in line:
                        done = True
                    if "RuntimeError: Connection was lost." in line:
                        conn_lost = True
                        print(line, end="", flush=True)
                        proc.terminate()
                        break
                    print(line, end="", flush=True)
                rc = proc.wait()

        if done and rc == 0:
            done_marker.write_text(json.dumps({"job_name": jname, "completed_at": time.time()}))
            write_live_summary(out_dir)
            print(f"=== [{time.strftime('%H:%M:%S')}] DONE {jname} ===", flush=True)
            return
        if conn_lost:
            print(f"[WARN] Connection lost on {jname}, reconnecting in 5s...", flush=True)
            time.sleep(5)
            continue
        print(f"[ERROR] {jname} exited rc={rc} done={done}, retrying in 10s...", flush=True)
        time.sleep(10)

    print(f"[SKIP-FAILED] {jname} failed after 5 attempts; moving to next job to keep A100 busy!", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", default="a1-math")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    jobs = build_jobs()
    bundle_path, bundle_sha = build_bundle(OUT_DIR)
    print(f"Prepared {len(jobs)} jobs | bundle={bundle_path.name} sha={bundle_sha[:12]}", flush=True)
    for j in jobs:
        print(f"  - {j['job_name']:28s} runner={j['runner']:8s} slices={j['expected_slices']}", flush=True)
    if args.dry_run:
        return

    with (OUT_DIR / "orchestrator.lock").open("a") as lk:
        try:
            fcntl.flock(lk.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Pivot orchestrator is already running.")
        # Save manifest
        (OUT_DIR / "MANIFEST.json").write_text(
            json.dumps([{"job_name": j["job_name"], "runner": j["runner"], "expected_slices": j["expected_slices"]} for j in jobs], indent=2)
        )
        for job in jobs:
            run_remote_job(args.session, job, bundle_path, bundle_sha, OUT_DIR)
        print("All planned stages completed. Starting keepalive tightening loop...", flush=True)
        # Keepalive fallback: run extra CALM-L seed repeats if A100 is still alive
        extra = 0
        while True:
            extra += 1
            kjob = {
                "job_name": f"99_keepalive_calm_l_{extra:02d}",
                "runner": "calm",
                "model_id": "cccczshao/CALM-L",
                "mode": "single_bench",
                "prompt_indices": list(range(48)),
                "ks": [3, 4, 6, 8],
                "repeats": 5,
                "max_calls": 8192,
                "prefetch": 32,
                "expected_slices": 48,
            }
            run_remote_job(args.session, kjob, bundle_path, bundle_sha, OUT_DIR)


if __name__ == "__main__":
    main()
