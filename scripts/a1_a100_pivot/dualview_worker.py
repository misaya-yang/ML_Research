"""High-throughput Qwen2.5-7B-Instruct Symbolic-CoT x Python-PoT Dual-View Ceiling Worker.

Runs inside the existing /content/a1-ready-vllm012 venv on A100 with CUDA graphs &
prefix caching enabled. Executes generated Python-PoT code in a strict 2s CPU sandbox,
canonicalizes both views via SymPy/string normalization, and computes Stage B ceiling
metrics (exact product accuracy vs best single-view p^k, length bias, and fixed-pool
plug-in/SIR TV bias).
"""

from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import resource
import statistics
import subprocess
import sys
import tempfile
import time


SYM_SYSTEM = (
    "You are a competition mathematics solver. Solve the problem step by step using "
    "pure algebraic and symbolic reasoning. Put your final simplified answer inside \\boxed{}."
)

POT_SYSTEM = (
    "You are a competition mathematics solver using Python. Write a single self-contained "
    "Python script inside a ```python ... ``` block (you may use math, fractions, itertools, "
    "decimal, sympy) that computes the exact final answer and prints ONLY the final answer "
    "on the last line using print(...)."
)


def extract_last_boxed(text: str):
    idx = text.rfind("\\boxed{")
    if idx < 0:
        return None
    i = idx + len("\\boxed{")
    depth = 1
    out = []
    while i < len(text) and depth > 0:
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                break
        out.append(ch)
        i += 1
    if depth != 0:
        return None
    ans = "".join(out).strip()
    return ans if ans else None


def extract_python_code(text: str):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if blocks:
        return blocks[-1].strip()
    return None


def _sandbox_preexec():
    # Cap address space at 1 GB and CPU time at 2s inside child process
    try:
        resource.setrlimit(resource.RLIMIT_AS, (1024 * 1024 * 1024, 1024 * 1024 * 1024))
    except Exception:
        pass
    try:
        resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    except Exception:
        pass


def run_pot_sandbox(code: str, timeout: float = 2.0):
    if not code or len(code) > 20000:
        return None, "no_code"
    # Block obvious dangerous modules/calls before spawning
    for bad in ("import os", "from os", "subprocess", "socket", "urllib", "requests", "shutil", "open(", "__import__"):
        if bad in code:
            return None, "blocked"
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as tf:
        tf.write(code)
        tpath = tf.name
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-B", tpath],
            capture_output=True,
            text=True,
            timeout=timeout,
            preexec_fn=_sandbox_preexec,
            env={"PATH": "/usr/bin:/bin", "PYTHONNOUSERSITE": "1"},
        )
        if proc.returncode != 0:
            return None, "runtime_err"
        lines = [ln.strip() for ln in proc.stdout.strip().splitlines() if ln.strip()]
        if not lines:
            return None, "empty_stdout"
        return lines[-1], "ok"
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except Exception:
        return None, "exec_err"
    finally:
        try:
            os.unlink(tpath)
        except Exception:
            pass


def _clean_latex(s: str) -> str:
    s = s.strip()
    s = s.replace("$", "").replace("\\left", "").replace("\\right", "")
    s = s.replace("\\,", "").replace("\\!", "").replace("\\;", "").replace("\\ ", "")
    s = s.replace("\\text{", "{").replace("\\mathrm{", "{").replace("\\mathbf{", "{")
    s = re.sub(r"\\dfrac", r"\\frac", s)
    s = re.sub(r"\\tfrac", r"\\frac", s)
    # Remove trailing period
    s = s.rstrip(".")
    # Strip outer braces if balanced
    while s.startswith("{") and s.endswith("}"):
        depth = 0
        ok = True
        for i, ch in enumerate(s):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0 and i < len(s) - 1:
                    ok = False
                    break
        if ok and depth == 0:
            s = s[1:-1].strip()
        else:
            break
    return s


def canonicalize_answer(raw: str) -> str | None:
    """Deterministic SymPy + LaTeX equivalence canonicalizer."""
    if raw is None:
        return None
    s = _clean_latex(str(raw))
    if not s or len(s) > 200:
        return None
    # Strip leading "x = " or "Answer:" style prefixes
    s = re.sub(r"^(?:answer\s*[:=]\s*|[a-zA-Z]\s*=\s*)", "", s, flags=re.IGNORECASE).strip()
    # Convert simple \frac{a}{b} -> (a)/(b), \sqrt{a} -> sqrt(a), \pi -> pi
    expr_s = s
    expr_s = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"((\1)/(\2))", expr_s)
    expr_s = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"((\1)/(\2))", expr_s)
    expr_s = re.sub(r"\\sqrt\{([^{}]+)\}", r"sqrt(\1)", expr_s)
    expr_s = expr_s.replace("\\pi", "pi").replace("\\infty", "oo").replace("^", "**")
    expr_s = expr_s.replace("\\cdot", "*").replace("\\times", "*")
    expr_s = re.sub(r"(\d)\s*([a-zA-Z(])", r"\1*\2", expr_s)
    # Try SymPy exact simplification
    try:
        import sympy as sp
        from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application
        val = parse_expr(expr_s, transformations=standard_transformations + (implicit_multiplication_application,))
        if isinstance(val, (sp.Basic, int, float)):
            # Convert exact floats like 0.5 -> Rational(1,2) when exact
            if isinstance(val, sp.Float):
                r = sp.nsimplify(val, rational=True, tolerance=1e-9)
                val = r
            val = sp.simplify(val)
            return f"sym:{sp.srepr(val)}"
    except Exception:
        pass
    # Fallback normalized compact string
    norm = re.sub(r"\s+", "", s).lower()
    return f"str:{norm}"


def compute_problem_metrics(sym_rows, pot_rows, gold_canon: str):
    """Compute exact marginal accuracy, length bias, and fixed-pool approximation bias."""
    sym_valid = [r for r in sym_rows if r["canon"] is not None]
    pot_valid = [r for r in pot_rows if r["canon"] is not None]
    n_sym = len(sym_valid)
    n_pot = len(pot_valid)

    sym_cnt = Counter(r["canon"] for r in sym_valid)
    pot_cnt = Counter(r["canon"] for r in pot_valid)

    def power_acc(cnt, n, k):
        if n == 0:
            return 0.0
        z = sum((c / n) ** k for c in cnt.values())
        if z <= 0:
            return 0.0
        return ((cnt.get(gold_canon, 0) / n) ** k) / z

    def majority_acc(cnt):
        if not cnt:
            return 0.0
        top_c = max(cnt.values())
        tied = [k for k, v in cnt.items() if v == top_c]
        return (1.0 / len(tied)) if gold_canon in tied else 0.0

    # Exact dual-view product p_sym^{a1} * p_pot^{a2}
    def prod_acc(a1, a2):
        if n_sym == 0 or n_pot == 0:
            return None, 0.0
        shared = set(sym_cnt.keys()) & set(pot_cnt.keys())
        if not shared:
            return None, 0.0
        z = sum(((sym_cnt[x] / n_sym) ** a1) * ((pot_cnt[x] / n_pot) ** a2) for x in shared)
        if z <= 0:
            return None, 0.0
        g_mass = (((sym_cnt.get(gold_canon, 0) / n_sym) ** a1) * ((pot_cnt.get(gold_canon, 0) / n_pot) ** a2)) / z
        return g_mass, z

    p11_acc, z11 = prod_acc(1, 1)
    p21_acc, z21 = prod_acc(2, 1)
    p22_acc, z22 = prod_acc(2, 2)

    # Length bias diagnostic on Symbolic-CoT:
    # Compare marginal-lifted expected token length E_{Pi_marg}[len(tau)] vs
    # sequence-level power sampling E_{p(tau)^k}[len(tau)] using cumulative logprob!
    len_stats = {}
    if sym_valid:
        base_len = statistics.mean(r["n_tokens"] for r in sym_valid)
        # Marginal p^4 expected length (zero conditional distortion!)
        w_marg = [(sym_cnt[r["canon"]] / n_sym) ** 3 for r in sym_valid]
        sm_m = sum(w_marg)
        marg_p4_len = sum(w * r["n_tokens"] for w, r in zip(w_marg, sym_valid)) / sm_m if sm_m > 0 else base_len

        # Sequence-level p(tau)^4 reweighting using exact trajectory cumulative logprob
        lps = [r["cum_logprob"] for r in sym_valid if r.get("cum_logprob") is not None]
        if len(lps) == len(sym_valid):
            # Weight proportional to exp(3 * cum_logprob) relative to base draw p(tau)
            scaled = [3.0 * lp for lp in lps]
            mx = max(scaled)
            w_seq = [math.exp(max(-700.0, s - mx)) for s in scaled]
            sm_s = sum(w_seq)
            seq_p4_len = sum(w * r["n_tokens"] for w, r in zip(w_seq, sym_valid)) / sm_s
            seq_p4_acc = sum(w * (1.0 if r["canon"] == gold_canon else 0.0) for w, r in zip(w_seq, sym_valid)) / sm_s
        else:
            seq_p4_len = None
            seq_p4_acc = None
        len_stats = {
            "base_len": round(base_len, 1),
            "marg_p4_len": round(marg_p4_len, 1),
            "seq_p4_len": round(seq_p4_len, 1) if seq_p4_len is not None else None,
            "seq_p4_acc": round(seq_p4_acc, 4) if seq_p4_acc is not None else None,
        }

    # Fixed-pool plug-in bias diagnostic for p^4 (Monte Carlo over empirical p_sym)
    plugin_tv = {}
    if n_sym >= 8 and len(sym_cnt) >= 2:
        labels = list(sym_cnt.keys())
        probs = [sym_cnt[x] / n_sym for x in labels]
        z4 = sum(p ** 4 for p in probs)
        true_p4 = {x: (sym_cnt[x] / n_sym) ** 4 / z4 for x in labels}
        rng = random.Random(20261202)
        for M in (4, 8, 16):
            est_avg = Counter()
            trials = 400
            for _ in range(trials):
                pool = rng.choices(labels, weights=probs, k=M)
                pc = Counter(pool)
                zm = sum(c ** 4 for c in pc.values())
                for x, c in pc.items():
                    est_avg[x] += (c ** 4 / zm) / trials
            tv = 0.5 * sum(abs(est_avg.get(x, 0.0) - true_p4[x]) for x in labels)
            plugin_tv[str(M)] = round(tv, 4)

    return {
        "n_sym_valid": n_sym,
        "n_pot_valid": n_pot,
        "sym_distinct": len(sym_cnt),
        "pot_distinct": len(pot_cnt),
        "sym_top": round(max(sym_cnt.values()) / n_sym, 4) if n_sym else 0.0,
        "pot_top": round(max(pot_cnt.values()) / n_pot, 4) if n_pot else 0.0,
        "sym_p1": round(power_acc(sym_cnt, n_sym, 1), 4),
        "sym_p4": round(power_acc(sym_cnt, n_sym, 4), 4),
        "sym_p8": round(power_acc(sym_cnt, n_sym, 8), 4),
        "sym_maj": round(majority_acc(sym_cnt), 4),
        "pot_p1": round(power_acc(pot_cnt, n_pot, 1), 4),
        "pot_p4": round(power_acc(pot_cnt, n_pot, 4), 4),
        "pot_p8": round(power_acc(pot_cnt, n_pot, 8), 4),
        "pot_maj": round(majority_acc(pot_cnt), 4),
        "prod_1x1_acc": round(p11_acc, 4) if p11_acc is not None else None,
        "prod_2x1_acc": round(p21_acc, 4) if p21_acc is not None else None,
        "prod_2x2_acc": round(p22_acc, 4) if p22_acc is not None else None,
        "z11": round(z11, 6),
        "empty_intersection": p11_acc is None,
        "len_stats": len_stats,
        "plugin_p4_tv": plugin_tv,
    }


def emit_slice(nonce: str, key: str, payload: dict, remote_dir: Path):
    remote_dir.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()
    (remote_dir / f"{key}.json").write_bytes(raw)
    print(f"PIVOT_SLICE {nonce} {key} {sha} {raw.decode('utf-8')}", flush=True)


def run_job(job: dict):
    from vllm import LLM, SamplingParams
    nonce = job["nonce"]
    model_id = job["model"]
    revision = job["model_revision"]
    problems = job["problems"]
    n_samples = job.get("n_samples", 32)
    max_tokens = job.get("max_tokens", 2048)
    remote_dir = Path("/content/a1-pivot-receipts") / job["job_name"] / nonce
    raw_dir = Path("/content/a1-pivot-pools") / job["job_name"]
    raw_dir.mkdir(parents=True, exist_ok=True)

    print(f"DUALVIEW_START model={model_id} n_problems={len(problems)} n_samples={n_samples}", flush=True)
    t0 = time.monotonic()
    llm = LLM(
        model=model_id,
        revision=revision,
        tokenizer_revision=revision,
        dtype="bfloat16",
        max_model_len=4096,
        max_num_seqs=32,
        enable_prefix_caching=True,
        disable_log_stats=True,
    )
    tok = llm.get_tokenizer()
    print(f"DUALVIEW_LOADED load_sec={time.monotonic() - t0:.2f}", flush=True)

    # Process in micro-shards of 5 problems (5 * 32 = 160 sequences per view) for fast streaming & checkpointing
    shard_size = job.get("shard_size", 5)
    for start in range(0, len(problems), shard_size):
        chunk = problems[start:start + shard_size]
        sym_prompts = []
        pot_prompts = []
        for prob in chunk:
            sym_prompts.append(
                tok.apply_chat_template(
                    [{"role": "system", "content": SYM_SYSTEM}, {"role": "user", "content": prob["problem"]}],
                    tokenize=False,
                    add_generation_prompt=True,
                )
            )
            pot_prompts.append(
                tok.apply_chat_template(
                    [{"role": "system", "content": POT_SYSTEM}, {"role": "user", "content": prob["problem"]}],
                    tokenize=False,
                    add_generation_prompt=True,
                )
            )

        t_gen = time.monotonic()
        sp_sym = SamplingParams(
            n=n_samples,
            temperature=0.7,
            top_p=0.95,
            max_tokens=max_tokens,
            logprobs=1,
            seed=20261202 + start,
        )
        sp_pot = SamplingParams(
            n=n_samples,
            temperature=0.7,
            top_p=0.95,
            max_tokens=max_tokens,
            seed=20269999 + start,
        )
        sym_outs = llm.generate(sym_prompts, sp_sym, use_tqdm=False)
        pot_outs = llm.generate(pot_prompts, sp_pot, use_tqdm=False)
        gen_sec = time.monotonic() - t_gen

        shard_summaries = []
        for i, prob in enumerate(chunk):
            gold_canon = canonicalize_answer(prob["answer"])
            sym_rows = []
            for o in sym_outs[i].outputs:
                raw_ans = extract_last_boxed(o.text)
                sym_rows.append({
                    "raw_ans": raw_ans,
                    "canon": canonicalize_answer(raw_ans),
                    "n_tokens": len(o.token_ids),
                    "finish": o.finish_reason,
                    "cum_logprob": float(o.cumulative_logprob) if o.cumulative_logprob is not None else None,
                    "text": o.text,
                })
            pot_rows = []
            for o in pot_outs[i].outputs:
                code = extract_python_code(o.text)
                stdout_ans, status = run_pot_sandbox(code, timeout=2.0)
                pot_rows.append({
                    "status": status,
                    "raw_ans": stdout_ans,
                    "canon": canonicalize_answer(stdout_ans),
                    "n_tokens": len(o.token_ids),
                    "finish": o.finish_reason,
                    "text": o.text,
                })
            # Save full trajectories on Colab VM (for Stage 3 LoRA distillation if gate passes!)
            pid_hash = hashlib.sha256(prob["unique_id"].encode()).hexdigest()[:16]
            (raw_dir / f"{pid_hash}.json").write_text(
                json.dumps({
                    "unique_id": prob["unique_id"],
                    "level": prob["level"],
                    "subject": prob["subject"],
                    "answer": prob["answer"],
                    "gold_canon": gold_canon,
                    "sym": sym_rows,
                    "pot": pot_rows,
                }, ensure_ascii=False)
            )
            # Strip full text before metrics & streaming summary
            sym_slim = [{k: v for k, v in r.items() if k != "text"} for r in sym_rows]
            pot_slim = [{k: v for k, v in r.items() if k != "text"} for r in pot_rows]
            metrics = compute_problem_metrics(sym_slim, pot_slim, gold_canon)
            metrics["unique_id"] = prob["unique_id"]
            metrics["level"] = prob["level"]
            metrics["subject"] = prob["subject"]
            metrics["gold_canon"] = gold_canon
            shard_summaries.append(metrics)

        emit_slice(
            nonce,
            f"shard_{start:03d}",
            {
                "job_name": job["job_name"],
                "start": start,
                "count": len(chunk),
                "gen_sec": round(gen_sec, 2),
                "problems": shard_summaries,
            },
            remote_dir,
        )

    print(f"PIVOT_DONE {nonce}", flush=True)


if __name__ == "__main__":
    run_job(json.loads(Path(sys.argv[1]).read_text()))
