#!/usr/bin/env python3
"""Stage-0 target audit for answer-level power distillation (APD). No training.

Question: at a matched per-target sampling budget B, how much more correct-answer
mass does an EXACT answer-level q_alpha target (Wald gate, every discarded draw
counted) carry than cheap empirical-power targets (A3; A3' with alpha tuned on a
dev split)? Decides whether the exact arm stays in the APD training plan.

Subcommands
  generate  vLLM answer pools (sharded, resumable) -> OUT/shards/*.jsonl.gz
  analyze   extract answers, replay A1/A2/A3/A3'/A4 on each pool, print GO/NO-GO
  all       generate then analyze

The pool of each question is used as a known finite "population" p_hat; all
arms draw with replacement from it. This is a pool-replay audit: it measures
target quality under p_hat, not live wall clock, and singleton-heavy pools
understate the true tail of diffuse questions.
"""
import argparse, bisect, gzip, hashlib, json, math, os, random, re, sys, time
from collections import Counter
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "A_STAR_Long" / "calm_quality"))
from collision_power import sample_collision  # repo's Wald gate (r-collision stopped coin + Mendo)

SUBJECTS = ["algebra", "counting_and_probability", "geometry", "intermediate_algebra",
            "number_theory", "prealgebra", "precalculus"]
SYSTEM = "Please reason step by step, and put your final answer within \\boxed{}."
TRUNC, NOANS = "__TRUNCATED__", "__NO_ANSWER__"


# ----------------------------------------------------------------- utilities
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def atomic_write(path, text):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def last_boxed(text):
    """Content of the last \\boxed{...} / \\fbox{...} with brace matching, else None."""
    i = max(text.rfind("\\boxed"), text.rfind("\\fbox"))
    if i < 0:
        return None
    j = text.find("{", i)
    if j < 0:
        return None
    depth = 0
    for k in range(j, len(text)):
        if text[k] == "{":
            depth += 1
        elif text[k] == "}":
            depth -= 1
            if depth == 0:
                return text[j + 1:k]
    return None


def normalize(ans):
    s = ans.strip()
    for a, b in [("\\dfrac", "\\frac"), ("\\tfrac", "\\frac"), ("\\left", ""), ("\\right", ""),
                 ("\\!", ""), ("\\,", ""), ("\\;", ""), ("^\\circ", ""), ("^{\\circ}", ""),
                 ("\\$", ""), ("$", ""), ("\\%", ""), ("%", "")]:
        s = s.replace(a, b)
    s = re.sub(r"\\text\{\s*([^{}]*)\}", r"\1", s)
    s = re.sub(r"\s+", "", s).rstrip(".")
    return s


# ----------------------------------------------------------------- questions
def select_questions(n, seed_tag="apd-audit-20261203"):
    from datasets import load_dataset
    quotas = {"Level 3": round(n * 0.27), "Level 4": round(n * 0.33)}
    quotas["Level 5"] = n - sum(quotas.values())
    rows = []
    try:
        sources = [load_dataset("EleutherAI/hendrycks_math", s, split="train") for s in SUBJECTS]
        src_name = "EleutherAI/hendrycks_math"
    except Exception as e:  # fallback mirror with the same fields (problem, level, type, solution)
        print(f"[select] EleutherAI/hendrycks_math failed ({e!r}); trying DigitalLearningGmbH/MATH-lighteval")
        sources = [load_dataset("DigitalLearningGmbH/MATH-lighteval", "default", split="train")]
        src_name = "DigitalLearningGmbH/MATH-lighteval"
    print(f"[select] source: {src_name}")
    for src in sources:
        for r in src:
            if r["level"] in quotas:
                gold = last_boxed(r["solution"])
                if gold is not None:
                    key = hashlib.sha256((seed_tag + r["problem"]).encode()).hexdigest()
                    rows.append({"key": key, "problem": r["problem"], "level": r["level"],
                                 "type": r["type"], "gold": gold})
    rows.sort(key=lambda r: r["key"])
    out, used = [], Counter()
    seen = set()
    for r in rows:
        if used[r["level"]] < quotas[r["level"]] and r["problem"] not in seen:
            seen.add(r["problem"]); used[r["level"]] += 1
            r["qid"] = "q" + r["key"][:12]
            out.append(r)
    return out


# ----------------------------------------------------------------- generate
def cmd_generate(a):
    out = Path(a.out); (out / "shards").mkdir(parents=True, exist_ok=True)
    qfile = out / "questions.jsonl"
    if qfile.exists():
        qs = [json.loads(l) for l in qfile.read_text().splitlines()]
        print(f"[resume] {len(qs)} questions from {qfile}")
    else:
        qs = select_questions(a.n_questions)
        atomic_write(qfile, "".join(json.dumps(q) + "\n" for q in qs))
        print(f"[select] {len(qs)} questions -> {qfile}")
    import torch
    from vllm import LLM, SamplingParams
    import vllm
    gpu = torch.cuda.get_device_name(0)
    mem_gb = torch.cuda.get_device_properties(0).total_memory / 2**30
    print(f"[gpu] {gpu} {mem_gb:.0f} GB | vllm {vllm.__version__} | torch {torch.__version__}")
    llm = LLM(model=a.model, dtype="bfloat16", seed=a.seed, gpu_memory_utilization=a.gpu_util,
              max_model_len=a.max_model_len, enable_prefix_caching=True)
    tok = llm.get_tokenizer()
    sp = SamplingParams(n=a.pool, temperature=1.0, top_p=1.0, top_k=-1, max_tokens=a.max_tokens)
    shards = [qs[i:i + a.shard_size] for i in range(0, len(qs), a.shard_size)]
    t0, gen_tok, last_dt = time.time(), 0, 0.0
    meta = {"model": a.model, "pool": a.pool, "max_tokens": a.max_tokens, "temperature": 1.0,
            "top_p": 1.0, "seed": a.seed, "gpu": gpu, "gpu_mem_gb": round(mem_gb, 1),
            "vllm": vllm.__version__, "torch": torch.__version__, "shards": {}}
    mfile = out / "generation_receipt.json"
    if mfile.exists():
        meta["shards"] = json.loads(mfile.read_text()).get("shards", {})
    for si, shard in enumerate(shards):
        sf = out / "shards" / f"shard_{si:03d}.jsonl.gz"
        if sf.exists() and sf.name in meta["shards"]:
            continue
        elapsed = time.time() - t0
        if elapsed + 1.2 * last_dt > a.time_budget_h * 3600:
            print(f"[stop] time budget reached before shard {si}; analysis will use finished shards")
            break
        prompts = [tok.apply_chat_template([{"role": "system", "content": SYSTEM},
                                            {"role": "user", "content": q["problem"]}],
                                           tokenize=False, add_generation_prompt=True) for q in shard]
        ts = time.time()
        res = llm.generate(prompts, sp)
        lines, ntok = [], 0
        for q, r in zip(shard, res):
            outs = [{"t": o.text, "f": o.finish_reason, "n": len(o.token_ids)} for o in r.outputs]
            ntok += sum(o["n"] for o in outs)
            lines.append(json.dumps({"qid": q["qid"], "outputs": outs}))
        tmp = sf.with_suffix(".tmp")
        with gzip.open(tmp, "wt") as f:
            f.write("\n".join(lines) + "\n")
        os.replace(tmp, sf)
        last_dt = time.time() - ts
        gen_tok += ntok
        meta["shards"][sf.name] = {"sha256": sha256_file(sf), "questions": len(shard),
                                   "gen_tokens": ntok, "seconds": round(last_dt, 1)}
        atomic_write(mfile, json.dumps(meta, indent=1))
        done = sum(v["questions"] for v in meta["shards"].values())
        rate = ntok / max(last_dt, 1e-9)
        eta = (len(qs) - done) / max(len(shard), 1) * last_dt / 3600
        print(f"[shard {si:03d}] {len(shard)} q, {ntok/1e6:.2f}M tok in {last_dt/60:.1f} min "
              f"({rate:,.0f} tok/s) | done {done}/{len(qs)} | ETA {eta:.1f} h", flush=True)
    print("[generate] finished")


# ----------------------------------------------------------------- extraction
def extract_pools(out):
    from math_verify import parse, verify
    out = Path(out)
    qs = {json.loads(l)["qid"]: json.loads(l) for l in (out / "questions.jsonl").read_text().splitlines()}
    cache_f = out / "pools_extracted.json"
    cache = json.loads(cache_f.read_text()) if cache_f.exists() else {}
    for sf in sorted((out / "shards").glob("shard_*.jsonl.gz")):
        with gzip.open(sf, "rt") as f:
            for line in f:
                rec = json.loads(line)
                qid = rec["qid"]
                if qid in cache:
                    continue
                q = qs[qid]
                gold = parse("$" + q["gold"] + "$")
                keys = []
                for o in rec["outputs"]:
                    b = last_boxed(o["t"])
                    if b is None:
                        keys.append(TRUNC if o["f"] == "length" else NOANS)
                    else:
                        keys.append(normalize(b) or NOANS)
                cnt = Counter(keys)
                # merge math-equivalent strings into the most frequent equivalent cluster (top 30 heads)
                heads, merged = [], {}
                for k, _ in cnt.most_common():
                    if k in (TRUNC, NOANS):
                        merged[k] = k; continue
                    pk = parse("$" + k + "$")
                    tgt = None
                    for h, ph in heads:
                        try:
                            if pk and ph and verify(ph, pk):
                                tgt = h; break
                        except Exception:
                            pass
                    if tgt is None:
                        tgt = k
                        if len(heads) < 30:
                            heads.append((k, pk))
                    merged[k] = tgt
                ccount = Counter()
                for k, c in cnt.items():
                    ccount[merged[k]] += c
                correct = {}
                for c in ccount:
                    ok = False
                    if c not in (TRUNC, NOANS):
                        try:
                            ok = bool(verify(gold, parse("$" + c + "$")))
                        except Exception:
                            ok = False
                    correct[c] = ok
                cache[qid] = {"counts": dict(ccount), "correct": correct, "level": q["level"],
                              "n": len(keys)}
        atomic_write(cache_f, json.dumps(cache))
    return cache


# ----------------------------------------------------------------- arms
class CapExceeded(Exception):
    pass


class PoolOracle:
    def __init__(self, labels, cum, rng, cap=None):
        self.labels, self.cum, self.rng, self.cap = labels, cum, rng, cap
        self.n, self.trace = 0, []

    def draw_one(self):
        if self.cap is not None and self.n >= self.cap:
            raise CapExceeded
        self.n += 1
        i = bisect.bisect_right(self.cum, self.rng.random() * self.cum[-1])
        x = self.labels[min(i, len(self.labels) - 1)]
        self.trace.append(x)
        return x


def q_alpha(probs, alpha):
    w = [p ** alpha for p in probs]
    z = sum(w)
    return [x / z for x in w]


def audit_question(pool, alpha_s, budgets, alpha_grid, reps, wald_reps, seed):
    import numpy as np
    labels = list(pool["counts"])
    cnt = np.array([pool["counts"][l] for l in labels], dtype=float)
    p = cnt / cnt.sum()
    corr = np.array([pool["correct"][l] for l in labels], dtype=float)
    alpha = float(Fraction(alpha_s))
    q = np.array(q_alpha(list(p), alpha))
    rng_np = np.random.default_rng(seed)
    rng = random.Random(seed)
    res = {"raw": float(p @ corr), "exact_target": float(q @ corr), "top_share": float(p.max()),
           "n_labels": len(labels), "correct_is_top": bool(corr[p.argmax()] > 0)}
    cum = list(np.cumsum(p))
    # A4 uncapped: exact Wald draws, cost = all physical draws incl. discarded rounds
    costs, hits = [], 0
    for _ in range(wald_reps):
        o = PoolOracle(labels, cum, rng)
        x = sample_collision(o, rng, Fraction(alpha_s))
        costs.append(o.n); hits += pool["correct"][x]
    res["A4_mean_cost"] = float(np.mean(costs)); res["A4_p90_cost"] = float(np.percentile(costs, 90))
    res["A4_mc_correct"] = hits / wald_reps
    for B in budgets:
        d = {}
        C = rng_np.multinomial(B, p, size=reps).astype(float)  # reps x labels
        top = C.max(1, keepdims=True)
        ties = (C == top)
        d["A2_plurality"] = float(((ties * corr).sum(1) / ties.sum(1)).mean())
        for al in sorted(set([alpha] + list(alpha_grid))):
            W = C ** al
            W = W / W.sum(1, keepdims=True)
            d[f"A3_a{al:g}_correct"] = float((W @ corr).mean())
            d[f"A3_a{al:g}_tv"] = float(0.5 * np.abs(W.mean(0) - q).sum())
        # A4 capped at B with fallback to empirical power (alpha) on the first B draws
        tot = 0.0; delivered = 0
        for _ in range(wald_reps):
            o = PoolOracle(labels, cum, rng, cap=B)
            try:
                x = sample_collision(o, rng, Fraction(alpha_s))
                tot += pool["correct"][x]; delivered += 1
            except CapExceeded:
                cc = Counter(o.trace)
                z = sum(v ** alpha for v in cc.values())
                tot += sum(v ** alpha for k, v in cc.items() if pool["correct"][k]) / z
        d["A4cap_correct"] = tot / wald_reps
        d["A4cap_delivery"] = delivered / wald_reps
        res[f"B{B}"] = d
    return res


def bucket_of(r):
    s = r["top_share"]
    return "hard(<0.3)" if s < 0.3 else ("mid(0.3-0.6)" if s < 0.6 else "easy(>=0.6)")


def bootstrap_ci(xs, n=4000, seed=0):
    import numpy as np
    xs = np.asarray(xs, float)
    if len(xs) == 0:
        return (float("nan"),) * 3
    g = np.random.default_rng(seed)
    m = g.choice(xs, size=(n, len(xs)), replace=True).mean(1)
    return float(xs.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def cmd_analyze(a):
    import numpy as np
    out = Path(a.out)
    pools = a.pools_override if getattr(a, "pools_override", None) else extract_pools(out)
    budgets = [int(b) for b in a.budgets.split(",")]
    grid = [float(x) for x in a.alpha_grid.split(",")]
    t0 = time.time()
    per = {}
    for i, (qid, pool) in enumerate(sorted(pools.items())):
        seed = int(hashlib.sha256((qid + str(a.seed)).encode()).hexdigest()[:8], 16)
        per[qid] = audit_question(pool, a.alpha, budgets, grid, a.reps, a.wald_reps, seed)
        per[qid]["level"] = pool["level"]
        per[qid]["split"] = "dev" if int(hashlib.sha256(("split" + qid).encode()).hexdigest(), 16) % 2 == 0 else "test"
        if (i + 1) % 25 == 0:
            print(f"[analyze] {i+1}/{len(pools)} questions ({time.time()-t0:.0f}s)", flush=True)
    alpha = float(Fraction(a.alpha))
    arms_alpha = sorted(set([alpha] + grid))
    summary = {"alpha": a.alpha, "budgets": budgets, "n_questions": len(per), "per_question": per,
               "tuned_alpha_prime": {}, "tables": {}}
    lines = [f"# APD stage-0 target audit (alpha={a.alpha})", "",
             f"Questions analyzed: {len(per)}. Pool-replay audit: every arm draws with replacement "
             f"from each question's generated pool. Correct mass = probability that one training "
             f"target carries the gold answer.", ""]
    dev = [r for r in per.values() if r["split"] == "dev"]
    test = [r for r in per.values() if r["split"] == "test"]
    verdict_rows = []
    for B in budgets:
        # A3': alpha' minimizing mean TV to q_alpha on dev (fidelity tuning, not accuracy tuning)
        tvs = {al: np.mean([r[f"B{B}"][f"A3_a{al:g}_tv"] for r in dev]) for al in arms_alpha}
        ap = min(tvs, key=tvs.get)
        summary["tuned_alpha_prime"][B] = {"alpha_prime": ap, "dev_mean_tv": {f"{k:g}": float(v) for k, v in tvs.items()}}
        lines += [f"## B = {B} draws per target  (A3' alpha' = {ap:g}, chosen on dev by TV to q_alpha)", "",
                  "| bucket (test split) | n | raw | exact q_a | A2 plurality | A3 | A3' | A4 capped (delivery) | A4 mean cost | A4 - A3' [95% CI] |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
        for bk in ["hard(<0.3)", "mid(0.3-0.6)", "easy(>=0.6)", "ALL"]:
            rs = [r for r in test if bk == "ALL" or bucket_of(r) == bk]
            if not rs:
                lines.append(f"| {bk} | 0 | | | | | | | | |"); continue
            f = lambda key: float(np.mean([r[f"B{B}"][key] for r in rs]))
            diff = [r[f"B{B}"]["A4cap_correct"] - r[f"B{B}"][f"A3_a{ap:g}_correct"] for r in rs]
            m, lo, hi = bootstrap_ci(diff, seed=B)
            cost = float(np.mean([r["A4_mean_cost"] for r in rs]))
            row = {"B": B, "bucket": bk, "n": len(rs), "raw": float(np.mean([r["raw"] for r in rs])),
                   "exact": float(np.mean([r["exact_target"] for r in rs])), "A2": f("A2_plurality"),
                   "A3": f(f"A3_a{alpha:g}_correct"), "A3p": f(f"A3_a{ap:g}_correct"),
                   "A4cap": f("A4cap_correct"), "A4cap_delivery": f("A4cap_delivery"),
                   "A4_mean_cost": cost, "diff": m, "diff_lo": lo, "diff_hi": hi}
            summary["tables"][f"B{B}/{bk}"] = row
            lines.append(f"| {bk} | {len(rs)} | {row['raw']:.3f} | {row['exact']:.3f} | {row['A2']:.3f} | "
                         f"{row['A3']:.3f} | {row['A3p']:.3f} | {row['A4cap']:.3f} ({row['A4cap_delivery']:.0%}) | "
                         f"{cost:.0f} | {m:+.3f} [{lo:+.3f}, {hi:+.3f}] |")
            if bk == "hard(<0.3)":
                verdict_rows.append(row)
        lines.append("")
    # GO / NO-GO (frozen in the plan before any real data)
    go_rows = [r for r in verdict_rows if r["diff"] >= 0.05 and r["diff_lo"] > 0 and r["A4_mean_cost"] <= r["B"]]
    go = bool(go_rows)
    rule = ("GO (keep exact arm) iff on the TEST split's hard bucket (top answer share < 0.3), for some "
            "B in budgets: mean(A4 capped) - mean(A3') >= 0.05, paired bootstrap 95% lower bound > 0, "
            "and mean A4 cost <= B. Otherwise NO-GO: exact arm goes to the appendix; APD main line "
            "compares answer-level vs sequence-level vs plurality filtering.")
    summary["verdict"] = {"go": go, "rule": rule, "passing_rows": go_rows,
                          "n_hard_test": verdict_rows[0]["n"] if verdict_rows else 0}
    lines += ["## Verdict", "", rule, "", f"**{'GO' if go else 'NO-GO'}**" +
              (f" (passing B: {[r['B'] for r in go_rows]})" if go else ""), ""]
    if verdict_rows and verdict_rows[0]["n"] < 30:
        lines.append(f"Caution: only {verdict_rows[0]['n']} hard test questions; the CI is wide.")
    lines += ["", "Caveats: pool replay (finite population); answer clusters merged by math-verify "
              "against the 30 most frequent strings; truncated / unparsed outputs are their own wrong "
              "labels; A4 capped falls back to empirical power on the same first B draws."]
    report = "\n".join(lines) + "\n"
    if not getattr(a, "pools_override", None):
        atomic_write(out / "audit_summary.json", json.dumps(summary, indent=1))
        atomic_write(out / "audit_report.md", report)
        small = {k: v for k, v in summary.items() if k != "per_question"}
        atomic_write(out / "audit_summary_small.json", json.dumps(small, indent=1))
    print(report)
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["generate", "analyze", "all"])
    ap.add_argument("--out", required=True, help="run directory on YOUR Google Drive (fill in yourself)")
    ap.add_argument("--model", default="Qwen/Qwen2.5-Math-7B")
    ap.add_argument("--n-questions", type=int, default=300)
    ap.add_argument("--pool", type=int, default=512, help="generations per question (1024 recommended on G4)")
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--max-model-len", type=int, default=2048)
    ap.add_argument("--gpu-util", type=float, default=0.90)
    ap.add_argument("--shard-size", type=int, default=20)
    ap.add_argument("--time-budget-h", type=float, default=8.0)
    ap.add_argument("--seed", type=int, default=20261203)
    ap.add_argument("--alpha", default="11/4")
    ap.add_argument("--budgets", default="16,64,256")
    ap.add_argument("--alpha-grid", default="2.75,3,3.5,4,5,6,8")
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--wald-reps", type=int, default=200)
    a = ap.parse_args()
    if a.cmd in ("generate", "all"):
        cmd_generate(a)
    if a.cmd in ("analyze", "all"):
        cmd_analyze(a)


if __name__ == "__main__":
    main()
