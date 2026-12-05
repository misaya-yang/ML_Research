#!/usr/bin/env python3
"""Stage-0 target audit for answer-level power distillation (APD). No training.

Question: at a matched per-target budget of B draws, does an EXACT answer-level q_alpha target
(Wald gate, every discarded draw counted) give a student better training targets than TUNED cheap
targets built from the same B draws? And if the capped exact arm wins, is the win carried by exact
outputs delivered before the cap, or only by the fallback after it?

Subcommands
  screen    CPU only, runs now on EXISTING answer pools (--pool_jsonl FILE and/or --pools DIR)
  generate  GPU: vLLM answer pools in the exp5 format (one gzip JSONL per problem), resumable
  analyze   the screen's analysis on OUT/pools/<tag> written by `generate` (or by exp5_llm_generate.py)
  all       generate then analyze

Arms (all from the same B draws per target, paired streams):
  A2   plurality vote
  A3   empirical power: weight count^a, a in --alpha-grid; A3' = a tuned on dev by TV to q_alpha,
       A3* = a tuned on dev for correct mass (the "tuned temperature" competitor)
  F    the repo's "factorial" target (NextCard/word_frontier.py): weight v(v-1)(v-0.5)^0.75 for count
       v>=2, raw counts if no label reaches 2. We read it as the alpha=2.75 case of
       (v)_k * (v-(k-1)/2)^beta, alpha=k+beta, and tune it the same way (F', F*).
  A4   exact Wald gate (collision_power.sample_collision), capped at B draws per output; after the cap
       it falls back to empirical power at alpha on the same B draws.
The baseline the gates use is the cheap arm with the best mean correct mass on the dev split.

Kill gate (user, Dec 3): if A4's advantage only appears in the fallback after the cap, it cannot be
credited to exact sampling and LoRA does not start. Implemented in timeout_split.py (importable).

Pool replay: each question's pool is a finite population p_hat; every arm draws from it with
replacement. Small pools (64) hide the tail, which makes exact sampling look cheaper than it is.
"""
import argparse, gzip, hashlib, json, math, os, random, sys, time
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "A_STAR_Long" / "calm_quality"))
from collision_power import sample_collision  # repo's Wald gate (r-collision stopped coin + Mendo)
from timeout_split import StreamOracle, Timeout, run_with_timeout, attribute, pooled_attribution

_EXP5 = HERE.parent / "a1_theory_exps" / "answer_label.py"
if _EXP5.exists():  # the polish branch's own labeler, if this checkout has it
    sys.path.insert(1, str(_EXP5.parent))
    import answer_label as AL
else:
    import exp5_answer_label as AL
LABEL_SRC = Path(AL.__file__).name
NONE = AL.NONE

SUBJECTS = ["algebra", "counting_and_probability", "geometry", "intermediate_algebra",
            "number_theory", "prealgebra", "precalculus"]
PROMPTS = {  # name: (system, user template)
    "qwen-math": ("Please reason step by step, and put your final answer within \\boxed{}.", "{problem}"),
    "exp5": ("You are a helpful assistant.",  # identical to exp5_llm_generate.py
             "Can you solve the following math problem? {problem} "
             "Please reason step by step, and put your final answer within \\boxed{{}}."),
}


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


def seed_for(model, pid, idx):  # identical to exp5_llm_generate.seed_for
    return int(hashlib.sha256(f"a1-theory-exps/{model}/{pid}/{idx}".encode()).hexdigest()[:15], 16)


def shard_path(root, pid):  # identical to exp5_llm_generate.shard_path
    return root / (hashlib.sha256(pid.encode()).hexdigest()[:20] + ".jsonl.gz")


def write_rows_atomic(path, rows):
    tmp = path.with_suffix(".part")
    with gzip.open(tmp, "wt") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


# ----------------------------------------------------------------- questions
def select_questions(n, seed_tag="apd-audit-20261203"):
    """MATH train, Levels 3/4/5 at 27/33/40%, fixed order by hash of the problem text."""
    from datasets import load_dataset
    quotas = {"Level 3": round(n * 0.27), "Level 4": round(n * 0.33)}
    quotas["Level 5"] = n - sum(quotas.values())
    try:
        sources = [load_dataset("EleutherAI/hendrycks_math", s, split="train") for s in SUBJECTS]
        src_name = "EleutherAI/hendrycks_math"
    except Exception as e:  # mirror with the same fields
        print(f"[select] EleutherAI/hendrycks_math failed ({e!r}); trying DigitalLearningGmbH/MATH-lighteval")
        sources = [load_dataset("DigitalLearningGmbH/MATH-lighteval", "default", split="train")]
        src_name = "DigitalLearningGmbH/MATH-lighteval"
    print(f"[select] source: {src_name}")
    rows = []
    for src in sources:
        for r in src:
            if r["level"] in quotas:
                gold = AL.last_boxed(r["solution"])
                if gold is not None:
                    key = hashlib.sha256((seed_tag + r["problem"]).encode()).hexdigest()
                    rows.append({"key": key, "problem": r["problem"], "level": r["level"],
                                 "type": r["type"], "gold": gold})
    rows.sort(key=lambda r: r["key"])
    out, used, seen = [], Counter(), set()
    for r in rows:
        if used[r["level"]] < quotas[r["level"]] and r["problem"] not in seen:
            seen.add(r["problem"]); used[r["level"]] += 1
            r["pid"] = "math_train/" + r["key"][:16]
            out.append(r)
    return out


# ----------------------------------------------------------------- generate (exp5 pool format)
def cmd_generate(a):
    """Writes OUT/pools/<tag>/<sha256(pid)[:20]>.jsonl.gz, one file per problem, rows
    {pid, idx, seed, finish_reason, n_tokens, label, boxed_tail, text} with gold (and level) on row 0:
    the exp5 format, so exp5_llm_replay.py --pools OUT/pools reads it unchanged."""
    root = Path(a.out) / "pools" / a.tag
    root.mkdir(parents=True, exist_ok=True)
    qfile = Path(a.out) / f"questions_{a.tag}.jsonl"
    if qfile.exists():
        qs = [json.loads(l) for l in qfile.read_text().splitlines()]
        print(f"[resume] {len(qs)} questions from {qfile}")
    else:
        qs = select_questions(a.n_questions)
        atomic_write(qfile, "".join(json.dumps(q) + "\n" for q in qs))
        print(f"[select] {len(qs)} questions -> {qfile}")
    system, user = PROMPTS[a.prompt]
    meta_f = root / "META.json"
    meta = json.loads(meta_f.read_text()) if meta_f.exists() else {}
    meta.update({"model": a.model, "datasets": ["MATH train L3-5 (apd_audit.select_questions)"], "pool": a.pool,
                 "max_tokens": a.max_tokens, "system": system, "user": user, "temperature": 1.0, "top_p": 1.0,
                 "problems": len(qs), "label_fn": f"{LABEL_SRC} sha256={sha256_file(AL.__file__)}",
                 "seed_fn": "exp5 seed_for(model,pid,idx)", "writer": "APD_audit/apd_audit.py generate"})
    todo = [q for q in qs if not shard_path(root, q["pid"]).exists()]
    print(f"{len(qs) - len(todo)} problems done, {len(todo)} to go", flush=True)
    if not todo:
        atomic_write(meta_f, json.dumps(meta, indent=1)); return
    import torch, vllm
    from vllm import LLM, SamplingParams
    gpu = torch.cuda.get_device_name(0)
    mem = torch.cuda.get_device_properties(0).total_memory / 2**30
    meta.setdefault("sessions", []).append({"gpu": gpu, "gpu_mem_gb": round(mem, 1), "vllm": vllm.__version__,
                                            "torch": torch.__version__, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    atomic_write(meta_f, json.dumps(meta, indent=1))
    print(f"[gpu] {gpu} {mem:.0f} GB | vllm {vllm.__version__} | torch {torch.__version__}", flush=True)
    llm = LLM(model=a.model, dtype="bfloat16", max_model_len=a.max_model_len, seed=0,
              gpu_memory_utilization=a.gpu_util, enable_prefix_caching=True)
    tok = llm.get_tokenizer()
    t0, done_tok = time.time(), 0
    for g in range(0, len(todo), a.group):
        if time.time() - t0 > a.time_budget_h * 3600:
            print("[stop] time budget reached; finished problems are on disk, rerun to resume"); break
        group = todo[g:g + a.group]
        prompts, params, owners = [], [], []
        for q in group:
            msgs = [{"role": "system", "content": system}, {"role": "user", "content": user.format(problem=q["problem"])}]
            text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            for idx in range(a.pool):
                s = seed_for(a.model, q["pid"], idx)
                prompts.append(text)
                params.append(SamplingParams(n=1, temperature=1.0, top_p=1.0, top_k=-1, repetition_penalty=1.0,
                                             max_tokens=a.max_tokens, seed=s))
                owners.append((q["pid"], idx, s))
        outs = llm.generate(prompts, params, use_tqdm=False)
        rows = {q["pid"]: [] for q in group}
        for (pid, idx, s), o in zip(owners, outs):
            c = o.outputs[0]
            done_tok += len(c.token_ids)
            rows[pid].append({"pid": pid, "idx": idx, "seed": s, "finish_reason": c.finish_reason,
                              "n_tokens": len(c.token_ids), "label": AL.label(c.text, c.finish_reason),
                              "boxed_tail": c.text[-300:], "text": c.text})
        for q in group:
            rr = rows[q["pid"]]
            rr[0]["gold"] = q["gold"]; rr[0]["level"] = q["level"]
            write_rows_atomic(shard_path(root, q["pid"]), rr)
        el = time.time() - t0
        n_done = g + len(group)
        print(f"{n_done}/{len(todo)} problems | {done_tok / el:,.0f} tok/s | {el / 60:.1f} min | "
              f"ETA {el / n_done * (len(todo) - n_done) / 3600:.1f} h", flush=True)
    print("[generate] finished")


# ----------------------------------------------------------------- loading existing pools
def _gold_label(g):
    g = str(g)
    b = AL.last_boxed(g) if "\\boxed" in g or "\\fbox" in g else None
    return AL.normalize(b if b is not None else g)


def _make_equiv():
    try:
        from math_verify import parse, verify
    except Exception:
        return None, "label == normalized gold (math_verify not installed)"

    def eq(gold, lab):
        try:
            return bool(verify(parse("$" + str(gold) + "$"), parse("$" + lab + "$")))
        except Exception:
            return False
    return eq, "label == normalized gold, or math_verify(gold, label)"


def load_raw(pool_dirs=(), pool_files=(), tags=None):
    """-> {tag: {pid: {"labels": [...], "grades": [...] or None, "gold": str or None, "level": ...}}}

    --pools DIR: exp5 per-problem shards (DIR/<tag>/*.jsonl.gz, or DIR itself holding *.jsonl.gz).
    --pool_jsonl FILE (.jsonl or .jsonl.gz): one row per generation with "pid" and one of
      label / answer / extracted_answer (None -> no answer); optional "correct" (0/1) and "gold".
      This covers exp5 rows and the decisions-audit banks (pid, sample_idx, correct, extracted_answer, ...)."""
    raw = defaultdict(dict)

    def add(tag, r):
        if tags and tag not in tags:
            return
        pid = str(r["pid"])
        e = raw[tag].setdefault(pid, {"labels": [], "grades": [], "gold": None, "level": None})
        lab = r.get("label", r.get("answer", r.get("extracted_answer")))
        e["labels"].append(NONE if lab is None else str(lab))
        e["grades"].append(None if r.get("correct") is None else int(r["correct"]))
        if r.get("gold") is not None:
            e["gold"] = str(r["gold"])
        if r.get("level") is not None:
            e["level"] = r["level"]

    for d in pool_dirs or []:
        d = Path(d)
        tagdirs = [d] if list(d.glob("*.jsonl.gz")) else sorted(p for p in d.iterdir() if p.is_dir())
        for td in tagdirs:
            for f in sorted(td.glob("*.jsonl.gz")):
                with gzip.open(f, "rt") as h:
                    for line in h:
                        add(td.name, json.loads(line))
    for f in pool_files or []:
        op = gzip.open if str(f).endswith(".gz") else open
        tag = f"{Path(f).resolve().parent.name}/{Path(f).name.split('.')[0]}"  # e.g. qwen2.5-7b-instruct-4bit/math500
        with op(f, "rt") as h:
            for line in h:
                if line.strip():
                    add(tag, json.loads(line))
    return raw


def build_pools(raw):
    """Counts per label and correctness per label. Correctness comes from per-row grades if every row of
    the problem has one (decisions banks), else from the gold answer (exp5 pools)."""
    eq, rule = _make_equiv()
    pools, skipped, conflicts = {}, Counter(), 0
    for tag, probs in raw.items():
        for pid, e in probs.items():
            cnt = Counter(e["labels"])
            if all(g is not None for g in e["grades"]):
                by = defaultdict(list)
                for lab, g in zip(e["labels"], e["grades"]):
                    by[lab].append(g)
                conflicts += sum(1 for v in by.values() if len(set(v)) > 1)
                correct = {lab: (sum(v) * 2 > len(v)) and lab != NONE for lab, v in by.items()}
                src = "row grades"
            elif e["gold"] is not None:
                g = _gold_label(e["gold"])
                correct = {lab: lab != NONE and (lab == g or (eq is not None and eq(e["gold"], lab))) for lab in cnt}
                src = rule
            else:
                skipped[tag] += 1
                continue
            pools[f"{tag}|{pid}"] = {"counts": dict(cnt), "correct": correct, "level": e["level"],
                                     "n": len(e["labels"]), "tag": tag, "correct_from": src}
    info = {"skipped_no_gold_or_grades": dict(skipped), "label_conflicts": conflicts, "label_fn": LABEL_SRC}
    return pools, info


# ----------------------------------------------------------------- arms
def q_alpha(p, alpha):
    w = p ** alpha
    return w / w.sum()


def power_weights(C, al):
    W = C ** al
    return W / W.sum(1, keepdims=True)


def factorial_weights(C, al):
    """(v)_k (v-(k-1)/2)^beta with alpha=k+beta; rows with no label reaching k fall back to raw counts.
    At alpha=2.75 this is exactly the repo's v(v-1)(v-0.5)^0.75 (NextCard/word_frontier.py)."""
    import numpy as np
    k = int(math.floor(al)); b = al - k
    W = np.ones_like(C)
    for j in range(k):
        W = W * np.clip(C - j, 0, None)
    if b:
        W = W * np.clip(C - (k - 1) / 2, 0, None) ** b
    z = W.sum(1)
    fb = z == 0
    W[fb] = C[fb]
    return W / W.sum(1, keepdims=True)


def audit_question(job):
    """One question: paired streams of B draws; every cheap arm and the capped Wald arm see the same draws."""
    import numpy as np
    qid, pool, alpha_s, budgets, grid, reps, wald_reps, seed = job
    labels = list(pool["counts"])
    cnt = np.array([pool["counts"][l] for l in labels], float)
    p = cnt / cnt.sum()
    corr = np.array([pool["correct"][l] for l in labels], float)
    cmap = pool["correct"]
    alpha = float(Fraction(alpha_s))
    falpha = Fraction(alpha_s)
    q = q_alpha(p, alpha)
    rng_np = np.random.default_rng(seed)
    rng = random.Random(seed)
    res = {"raw": float(p @ corr), "exact_target": float(q @ corr), "top_share": float(p.max()),
           "n_labels": len(labels), "n_pool": int(cnt.sum()), "correct_is_top": bool(corr[p.argmax()] > 0)}
    wald = lambda o, g: sample_collision(o, g, falpha)
    # A4 uncapped: cost = all physical draws incl. discarded rounds (a long stream never times out here)
    costs, hits = [], 0
    for _ in range(wald_reps):
        stream = StreamOracle(_LazyStream(labels, p, rng_np))
        x = wald(stream, rng)
        costs.append(stream.n); hits += cmap[x]
    res["A4_mean_cost"] = float(np.mean(costs)); res["A4_p90_cost"] = float(np.percentile(costs, 90))
    res["A4_mc_correct"] = hits / wald_reps
    alphas = sorted(set([alpha] + list(grid)))
    for B in budgets:
        d = {}
        idx = rng_np.choice(len(labels), size=(reps, B), p=p)
        C = np.zeros((reps, len(labels)))
        np.add.at(C, (np.arange(reps)[:, None], idx), 1)
        top = C.max(1, keepdims=True)
        ties = C == top
        d["A2"] = float(((ties * corr).sum(1) / ties.sum(1)).mean())
        base = {}
        for al in alphas:
            for fam, fn in (("P", power_weights), ("F", factorial_weights)):
                W = fn(C, al)
                v = W @ corr
                base[f"{fam}{al:g}"] = v
                d[f"{fam}{al:g}_correct"] = float(v.mean())
                d[f"{fam}{al:g}_tv"] = float(0.5 * np.abs(W.mean(0) - q).sum())
        m = min(wald_reps, reps)
        delivered, armv = [], []
        for r in range(m):
            ok, x, _ = run_with_timeout(wald, StreamOracle([labels[i] for i in idx[r]]), rng, Timeout)
            delivered.append(ok)
            armv.append(float(cmap[x]) if ok else float(base[f"P{alpha:g}"][r]))  # fallback: power alpha, same draws
        d["A4cap_correct"] = float(np.mean(armv))
        d["A4cap_delivery"] = float(np.mean(delivered))
        d["attr"] = {k: attribute(delivered, armv, list(v[:m])) for k, v in base.items()}
        res[f"B{B}"] = d
    return qid, res


class _LazyStream:
    """Endless i.i.d. draws from p (labels), drawn in blocks; used for the uncapped Wald cost."""

    def __init__(self, labels, p, rng_np, block=256):
        self.labels, self.p, self.rng, self.block, self.buf = labels, p, rng_np, block, []

    def __len__(self):
        return 1 << 62

    def __getitem__(self, i):
        while i >= len(self.buf):
            self.buf += [self.labels[j] for j in self.rng.choice(len(self.labels), size=self.block, p=self.p)]
        return self.buf[i]


# ----------------------------------------------------------------- analysis
def bucket_of(r):
    s = r["top_share"]
    return "hard(<0.3)" if s < 0.3 else ("mid(0.3-0.6)" if s < 0.6 else "easy(>=0.6)")


def bootstrap_ci(xs, n=4000, seed=0):
    import numpy as np
    xs = np.asarray(xs, float)
    if len(xs) == 0:
        return (float("nan"),) * 3
    g = np.random.default_rng(seed)
    mm = g.choice(xs, size=(n, len(xs)), replace=True).mean(1)
    return float(xs.mean()), float(np.percentile(mm, 2.5)), float(np.percentile(mm, 97.5))


def run_analysis(pools, a, out=None, title="APD stage-0 target audit", extra_info=None):
    import numpy as np
    budgets = [int(b) for b in str(a.budgets).split(",")]
    grid = [float(x) for x in str(a.alpha_grid).split(",")]
    alpha = float(Fraction(a.alpha))
    alphas = sorted(set([alpha] + grid))
    jobs = [(qid, pool, a.alpha, budgets, grid, a.reps, a.wald_reps,
             int(hashlib.sha256((qid + str(a.seed)).encode()).hexdigest()[:8], 16))
            for qid, pool in sorted(pools.items())]
    t0, per = time.time(), {}
    workers = max(1, int(getattr(a, "workers", 1) or 1))
    if workers > 1 and len(jobs) > 1:
        from multiprocessing import Pool
        with Pool(workers) as mp:
            it = mp.imap_unordered(audit_question, jobs, chunksize=1)
            for i, (qid, r) in enumerate(it):
                per[qid] = r
                if (i + 1) % 50 == 0:
                    print(f"[audit] {i+1}/{len(jobs)} ({time.time()-t0:.0f}s)", flush=True)
    else:
        for i, j in enumerate(jobs):
            qid, r = audit_question(j)
            per[qid] = r
            if (i + 1) % 50 == 0:
                print(f"[audit] {i+1}/{len(jobs)} ({time.time()-t0:.0f}s)", flush=True)
    for qid, r in per.items():
        r["level"] = pools[qid].get("level"); r["tag"] = pools[qid].get("tag")
        r["split"] = "dev" if int(hashlib.sha256(("split" + qid).encode()).hexdigest(), 16) % 2 == 0 else "test"
    dev = [r for r in per.values() if r["split"] == "dev"]
    test = [r for r in per.values() if r["split"] == "test"]
    pool_sizes = sorted(set(r["n_pool"] for r in per.values()))
    summary = {"alpha": a.alpha, "budgets": budgets, "alpha_grid": grid, "n_questions": len(per),
               "n_dev": len(dev), "n_test": len(test), "pool_sizes": pool_sizes,
               "tags": dict(Counter(r["tag"] for r in per.values())), "info": extra_info or {},
               "baselines": {}, "tables": {}, "gates": {}, "per_question": per}
    lines = [f"# {title} (alpha={a.alpha})", "",
             f"Questions: {len(per)} (dev {len(dev)}, test {len(test)}); pool sizes {pool_sizes}; "
             f"sources {summary['tags']}. Correct mass = probability that one training target carries a "
             f"correct answer. Every arm uses the same B draws per target (paired streams).", ""]
    if pool_sizes and max(budgets) > min(pool_sizes):
        lines += [f"Note: B={max(budgets)} exceeds the smallest pool ({min(pool_sizes)}); at that budget the "
                  f"arms mostly re-read the same pool and the comparison says little.", ""]
    A3P = "A3'"
    gate_rows = []
    for B in budgets:
        if not dev:
            raise SystemExit("no dev questions; need more questions")
        dm = lambda key: float(np.mean([r[f"B{B}"][key] for r in dev]))
        pick = lambda fam, stat, best: (max if best == "max" else min)(alphas, key=lambda al: dm(f"{fam}{al:g}_{stat}"))
        a3p, a3s = pick("P", "tv", "min"), pick("P", "correct", "max")
        fp, fs = pick("F", "tv", "min"), pick("F", "correct", "max")
        cands = {"A3": f"P{alpha:g}", "A3'": f"P{a3p:g}", "A3*": f"P{a3s:g}",
                 "F": f"F{alpha:g}", "F'": f"F{fp:g}", "F*": f"F{fs:g}"}
        best_name = max(cands, key=lambda n: dm(cands[n] + "_correct"))
        best = cands[best_name]
        summary["baselines"][B] = {"arms": cands, "best_on_dev": best_name,
                                   "dev_correct": {n: dm(k + "_correct") for n, k in cands.items()},
                                   "dev_tv": {n: dm(k + "_tv") for n, k in cands.items()}}
        lines += [f"## B = {B} draws per target", "",
                  "Exponents (' = tuned on dev by TV to q_alpha, * = tuned on dev for correct mass): "
                  + ", ".join(f"{n} a={k[1:]}" for n, k in cands.items())
                  + f". Strongest cheap arm on dev: **{best_name}**.", "",
                  "| test bucket | n | raw | exact q_a | A2 | A3 | A3' | A3* | F | F* | A4 capped (delivered) | A4 mean cost | A4 - best [95% CI] | before cap | after cap |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|"]
        for bk in ["hard(<0.3)", "mid(0.3-0.6)", "easy(>=0.6)", "ALL"]:
            rs = [r for r in test if bk == "ALL" or bucket_of(r) == bk]
            if not rs:
                lines.append(f"| {bk} | 0 |" + " |" * 13); continue
            f = lambda key: float(np.mean([r[f"B{B}"][key] for r in rs]))
            diff = [r[f"B{B}"]["attr"][best]["total"] for r in rs]  # paired: same draws for A4 and best
            m, lo, hi = bootstrap_ci(diff, seed=B)
            cost = float(np.mean([r["A4_mean_cost"] for r in rs]))
            att = pooled_attribution([r[f"B{B}"]["attr"][best] for r in rs], seed=B)
            att_pre = pooled_attribution([r[f"B{B}"]["attr"][cands["A3'"]] for r in rs], seed=B)
            row = {"B": B, "bucket": bk, "n": len(rs), "raw": float(np.mean([r["raw"] for r in rs])),
                   "exact": float(np.mean([r["exact_target"] for r in rs])), "A2": f("A2"),
                   **{n: f(k + "_correct") for n, k in cands.items()},
                   "A4cap": f("A4cap_correct"), "A4cap_delivery": f("A4cap_delivery"), "A4_mean_cost": cost,
                   "best": best_name, "diff": m, "diff_lo": lo, "diff_hi": hi,
                   "attribution_vs_best": att, "attribution_vs_A3prime": att_pre}
            summary["tables"][f"B{B}/{bk}"] = row
            lines.append(
                f"| {bk} | {len(rs)} | {row['raw']:.3f} | {row['exact']:.3f} | {row['A2']:.3f} | {row['A3']:.3f} | "
                f"{row[A3P]:.3f} | {row['A3*']:.3f} | {row['F']:.3f} | {row['F*']:.3f} | "
                f"{row['A4cap']:.3f} ({row['A4cap_delivery']:.0%}) | {cost:.0f} | {m:+.3f} [{lo:+.3f}, {hi:+.3f}] | "
                f"{att['delivered_contrib']:+.3f} [{att['delivered_contrib_lo']:+.3f}, {att['delivered_contrib_hi']:+.3f}] | "
                f"{att['fallback_contrib']:+.3f} [{att['fallback_contrib_lo']:+.3f}, {att['fallback_contrib_hi']:+.3f}] |")
            if bk == "hard(<0.3)":
                gate_rows.append(row)
        lines.append("")
    # ---- gates (rule fixed before data; baseline = strongest cheap arm on dev)
    passing, fallback_only = [], []
    for r in gate_rows:
        win = r["diff"] >= a.min_gap and r["diff_lo"] > 0 and r["A4_mean_cost"] <= r["B"]
        credit = r["attribution_vs_best"]["exactness_credit"]
        r["gate_win"], r["gate_exactness_credit"] = bool(win), bool(credit)
        if win and credit:
            passing.append(r["B"])
        elif win:
            fallback_only.append(r["B"])
    n_hard = gate_rows[0]["n"] if gate_rows else 0
    if passing:
        verdict = "GO"
    elif fallback_only:
        verdict = "KILL-fallback-only"
    else:
        verdict = "NO-GO"
    rule = (f"On the TEST split's hard bucket (top answer share < 0.3), for some B: (1) mean(A4 capped) - "
            f"mean(strongest cheap arm on dev) >= {a.min_gap:g}, paired bootstrap over questions 95% lower "
            f"bound > 0, and mean uncapped A4 cost <= B; and (2) the part of that advantage carried by outputs "
            f"delivered before the cap has bootstrap lower bound > 0. (1) without (2) means the advantage lives "
            f"in the fallback after the cap: it cannot be credited to exact sampling, and LoRA does not start.")
    summary["gates"] = {"verdict": verdict, "rule": rule, "passing_B": passing, "fallback_only_B": fallback_only,
                        "n_hard_test": n_hard, "start_lora": verdict == "GO"}
    lines += ["## Verdict", "", rule, "", f"**{verdict}**  (hard test questions: {n_hard}; passing B: {passing}; "
              f"fallback-only B: {fallback_only})", "",
              f"LoRA on the exact arm: **{'allowed' if verdict == 'GO' else 'do not start'}**.", ""]
    if n_hard < 30:
        lines.append(f"Caution: only {n_hard} hard test questions; intervals are wide.")
    lines += ["", "Columns 'before cap' / 'after cap': A4's advantage over the strongest cheap arm split into the "
              "part from outputs the Wald gate delivered within B draws and the part from the fallback "
              "(empirical power at alpha on the same B draws). They add up to A4 - best.",
              "Caveats: pool replay on a finite population; small pools understate tails and Wald cost; labels "
              f"from {LABEL_SRC}; correctness: {sorted(set(p.get('correct_from', '?') for p in pools.values()))}."]
    report = "\n".join(lines) + "\n"
    if out is not None:
        out = Path(out); out.mkdir(parents=True, exist_ok=True)
        atomic_write(out / "audit_summary.json", json.dumps(summary, indent=1))
        atomic_write(out / "audit_report.md", report)
        small = {k: v for k, v in summary.items() if k != "per_question"}
        atomic_write(out / "audit_summary_small.json", json.dumps(small, indent=1))
    print(report)
    return summary


def cmd_screen(a):
    if not (a.pool_jsonl or a.pools):
        raise SystemExit("screen needs --pool_jsonl FILE and/or --pools DIR")
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty; screens write to a new directory")
    raw = load_raw(a.pools, a.pool_jsonl, set(a.tag) if a.tag else None)
    pools, info = build_pools(raw)
    if a.limit:
        pools = dict(sorted(pools.items())[:a.limit])
    if not pools:
        raise SystemExit(f"no usable problems (need gold or per-row correct): {info}")
    ins = [str(Path(x).resolve()) for x in (a.pool_jsonl or [])]
    info["inputs"] = {x: sha256_file(x) for x in ins}
    info["inputs_dirs"] = [str(Path(x).resolve()) for x in (a.pools or [])]
    print(f"[screen] {len(pools)} problems; {info}", flush=True)
    return run_analysis(pools, a, out=out, title="APD CPU screen on existing pools", extra_info=info)


def cmd_analyze(a):
    raw = load_raw([Path(a.out) / "pools"], [], {a.tag})
    pools, info = build_pools(raw)
    return run_analysis(pools, a, out=Path(a.out) / f"audit_{a.tag}", extra_info=info)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["screen", "generate", "analyze", "all"])
    ap.add_argument("--out", required=True, help="screen: a NEW directory; generate/analyze: run root on your Drive")
    ap.add_argument("--pool_jsonl", nargs="*", default=[], help="screen: JSONL(.gz) rows with pid + label/answer/extracted_answer")
    ap.add_argument("--pools", nargs="*", default=[], help="screen: exp5 pools dir (DIR/<tag>/*.jsonl.gz)")
    ap.add_argument("--tag", nargs="*", default=None,
                    help="screen: only these sources (exp5 dir name, or <parent dir>/<file stem> for --pool_jsonl); "
                         "generate/analyze: pool tag (default apd_math7b_mathtrain)")
    ap.add_argument("--limit", type=int, default=None, help="screen: first N problems (smoke test)")
    ap.add_argument("--model", default="Qwen/Qwen2.5-Math-7B")
    ap.add_argument("--prompt", choices=list(PROMPTS), default="qwen-math")
    ap.add_argument("--n-questions", type=int, default=300)
    ap.add_argument("--pool", type=int, default=1024, help="generations per problem")
    ap.add_argument("--max-tokens", type=int, default=2048)
    ap.add_argument("--max-model-len", type=int, default=3072)
    ap.add_argument("--gpu-util", type=float, default=0.90)
    ap.add_argument("--group", type=int, default=8, help="problems per vLLM call")
    ap.add_argument("--time-budget-h", type=float, default=10.0)
    ap.add_argument("--seed", type=int, default=20261203)
    ap.add_argument("--alpha", default="11/4")
    ap.add_argument("--budgets", default=None, help="default 8,16,32,64 (screen) / 16,64,256 (analyze)")
    ap.add_argument("--alpha-grid", default="1.5,2,2.75,3,3.5,4,5,6,8")
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--wald-reps", type=int, default=300)
    ap.add_argument("--min-gap", type=float, default=0.05)
    ap.add_argument("--workers", type=int, default=4, help="CPU processes for the analysis")
    a = ap.parse_args()
    if a.budgets is None:
        a.budgets = "8,16,32,64" if a.cmd == "screen" else "16,64,256"
    if a.cmd != "screen":
        a.tag = (a.tag or ["apd_math7b_mathtrain"])[0]
    if a.cmd == "screen":
        cmd_screen(a)
    if a.cmd in ("generate", "all"):
        cmd_generate(a)
    if a.cmd in ("analyze", "all"):
        cmd_analyze(a)


if __name__ == "__main__":
    main()
