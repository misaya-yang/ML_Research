"""Exp 5a (GPU) - answer pools for replay, from ICLR'27's protocol (App F.1) up to an "extreme" tier.

Protocol (App F.1, read from the paper text): system "You are a helpful assistant."; user "Can you solve the
following math problem? [problem] Please reason step by step, and put your final answer within \\boxed{}.";
temperature 1, no top-p/top-k/repetition changes; max new tokens 2048 (MATH500) / 4096 (AIME); every generation
is its own request with its own seed. Their pools: 7B MATH500 87/problem, 7B AIME 64, 1.5B MATH500 328.
Extensions (ours): more models, AMC23 and GPQA-Diamond (multiple choice, letter label), up to 1024 generations
per problem.

Layout. Generations are made in blocks of 128 indices per problem; the seed of generation idx depends only on
(model, problem, idx), so the first 87 of a 1024-pool are the same requests as an 87-pool (up to vLLM's
batch-dependent float nondeterminism) and replay can subsample (--subsample 87 in exp5_llm_replay.py).
Files: OUT/pools/<model>/<dataset>/<sha(pid)>.b<block>.jsonl.gz, written atomically; rerun = resume.
A job is (model, dataset, block). Several Colab sessions can run disjoint jobs from one manifest:

  python exp5_llm_generate.py --out OUT --plan extreme            # writes OUT/manifest_extreme.json + hours
  python exp5_llm_generate.py --out OUT --manifest OUT/manifest_extreme.json --worker 0 --workers 4
  (session i runs jobs j with j % workers == i, in manifest order; finished files are skipped, so a worker
   that dies can be rerun, and a finished worker can take another worker's index to help)
Simple use: --preset 7b_math500 (paper replication) or --model qwen7b --datasets math500 --n_per_problem 1024.
Rows: {pid, idx, seed, finish_reason, n_tokens, prompt_tokens, label, boxed_tail, gold (first row)}.
GPQA rows keep the label only (its licence asks not to reveal examples; model text can quote them).
"""
import argparse
import gzip
import hashlib
import json
import os
import random
import socket
import subprocess
import sys
import time
from pathlib import Path

from answer_label import label, label_mc

BLOCK = 128
SYSTEM = "You are a helpful assistant."
USER = ("Can you solve the following math problem? {problem} "
        "Please reason step by step, and put your final answer within \\boxed{{}}.")
USER_MC = ("Answer the following multiple choice question. {problem}\n\n{options}\n\n"
           "Please reason step by step, and put the letter of your final answer within \\boxed{{}}.")

# tag: (HF id, context cap or None, assumed output tokens/s on one A100 40GB with vLLM at high concurrency).
# The throughput numbers are ASSUMPTIONS for planning only; THROUGHPUT.jsonl replaces them once measured.
MODELS = {
    "qwen7b": ("Qwen/Qwen2.5-7B-Instruct", None, 3000),
    "qwen1.5b": ("Qwen/Qwen2.5-1.5B-Instruct", None, 9000),
    "qwenmath7b": ("Qwen/Qwen2.5-Math-7B-Instruct", 4096, 3000),  # 4k context: AIME budget is cut to fit
    "granite8b": ("ibm-granite/granite-3.3-8b-instruct", None, 2700),  # Apache-2.0; used before in this repo
}
# name: (HF id, config, split, problem fields, answer fields, id fields, kind, max new tokens,
#        expected problems, assumed mean output tokens).  IDs other than MATH-500 are UNVERIFIED: run --list.
DATASETS = {
    "math500": ("HuggingFaceH4/MATH-500", None, "test", ["problem"], ["answer"], ["unique_id"], "math", 2048, 500, 650),
    "aime2024": ("Maxwell-Jia/AIME_2024", None, "train", ["Problem", "problem"], ["Answer", "answer"], ["ID", "id"],
                 "math", 4096, 30, 1600),
    "aime2025-I": ("opencompass/AIME2025", "AIME2025-I", "test", ["question", "problem"], ["answer"], [], "math",
                   4096, 15, 1600),
    "aime2025-II": ("opencompass/AIME2025", "AIME2025-II", "test", ["question", "problem"], ["answer"], [], "math",
                    4096, 15, 1600),
    "amc23": ("math-ai/amc23", None, "test", ["question", "problem"], ["answer"], ["id"], "math", 4096, 40, 1000),
    # gated on Hugging Face: accept its terms on the website and log in (huggingface-cli login) yourself first
    "gpqa_diamond": ("Idavidrein/gpqa", "gpqa_diamond", "train", ["Question"], ["Correct Answer"], ["Record ID"],
                     "mc", 4096, 198, 900),
}
AIME = ["aime2024", "aime2025-I", "aime2025-II"]
PRESETS = {  # paper replication: (model, datasets, generations per problem)
    "7b_math500": ("qwen7b", ["math500"], 87),
    "7b_aime": ("qwen7b", AIME, 64),
    "1.5b_math500": ("qwen1.5b", ["math500"], 328),
}
PLANS = {
    # replication first (paper pool sizes, rounded up to whole blocks), then everything to 1024 per problem
    "paper": [("qwen7b", ["math500"] + AIME, 128), ("qwen1.5b", ["math500"], 384)],
    "extreme": [("qwen7b", ["math500"] + AIME, 128), ("qwen1.5b", ["math500"], 384),
                ("qwen7b", ["math500"] + AIME + ["amc23", "gpqa_diamond"], 1024),
                ("qwen1.5b", ["math500"] + AIME + ["amc23", "gpqa_diamond"], 1024),
                ("qwenmath7b", ["math500"] + AIME + ["amc23", "gpqa_diamond"], 1024),
                ("granite8b", ["math500"] + AIME + ["amc23", "gpqa_diamond"], 1024)],
}


def load_problems(name):
    from datasets import load_dataset
    hf, cfg, split, pf, af, idf, kind = DATASETS[name][:7]
    ds = load_dataset(hf, cfg, split=split)
    cols = ds.column_names
    pick = lambda cands: next((c for c in cands if c in cols), None)
    p, a, i = pick(pf), pick(af), pick(idf)
    if p is None or a is None:
        raise ValueError(f"{name}: expected problem {pf} and answer {af}, got columns {cols}")
    if len(ds) != DATASETS[name][8]:
        raise ValueError(f"{name}: expected {DATASETS[name][8]} problems, got {len(ds)}")
    seen = set()
    out = []
    for j, row in enumerate(ds):
        pid = f"{name}/{row[i] if i and row[i] is not None else j}"
        if pid in seen:
            raise ValueError(f"{name}: duplicate problem ID {pid}")
        seen.add(pid)
        if kind == "mc":
            opts = [row["Correct Answer"], row["Incorrect Answer 1"], row["Incorrect Answer 2"],
                    row["Incorrect Answer 3"]]
            order = list(range(4))
            random.Random(int(hashlib.sha256(pid.encode()).hexdigest()[:12], 16)).shuffle(order)
            text = "\n".join(f"({'ABCD'[n]}) {str(opts[o]).strip()}" for n, o in enumerate(order))
            out.append({"pid": pid, "problem": str(row[p]).strip(), "options": text,
                        "gold": "ABCD"[order.index(0)], "kind": "mc"})
        else:
            out.append({"pid": pid, "problem": row[p], "gold": str(row[a]) if a else None, "kind": "math"})
    return out


def seed_for(model, pid, idx):
    return int(hashlib.sha256(f"a1-theory-exps/{model}/{pid}/{idx}".encode()).hexdigest()[:15], 16)


def shard_path(root, pid, block):
    return root / f"{hashlib.sha256(pid.encode()).hexdigest()[:20]}.b{block}.jsonl.gz"


def write_atomic(path, rows):
    tmp = path.with_suffix(".part")
    with gzip.open(tmp, "wt") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(tmp, "rb") as f:
        os.fsync(f.fileno())
    os.replace(tmp, path)


def job_id(model, dataset, block):
    return f"{model}:{dataset}:b{block}"


def measured_tps(out, model):
    tok = sec = 0.0
    for line in (l for f in (Path(out) / "pools" / model).glob("THROUGHPUT*.jsonl") for l in open(f)):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        tok += r["tokens"]
        sec += r["seconds"]
    return tok / sec if sec > 60 else None


def mean_tokens(out, model, dataset):
    root = Path(out) / "pools" / model / dataset
    vals = []
    for f in sorted(root.glob("*.jsonl.gz"))[:50]:
        with gzip.open(f, "rt") as h:
            vals += [json.loads(line)["n_tokens"] for line in h]
    return sum(vals) / len(vals) if len(vals) >= 200 else None


def plan(args):
    jobs, seen = [], set()
    for model, dsets, n in PLANS[args.plan]:
        for blk in range((n + BLOCK - 1) // BLOCK):  # block-major: every pool reaches 128, then 256, ...
            for d in dsets:
                if d == "gpqa_diamond" and not args.include_gpqa:
                    continue
                j = job_id(model, d, blk)
                if j not in seen:
                    seen.add(j)
                    jobs.append(j)
    rows, tot = [], 0.0
    for j in jobs:
        model, d, b = j.split(":")
        tps = measured_tps(args.out, model) or MODELS[model][2]
        mt = mean_tokens(args.out, model, d) or DATASETS[d][9]
        h = DATASETS[d][8] * BLOCK * mt / tps / 3600
        tot += h
        rows.append({"job": j, "est_gpu_hours": round(h, 2), "assumed_tok_s": round(tps), "mean_out_tokens": round(mt)})
    path = Path(args.out) / f"manifest_{args.plan}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"plan": args.plan, "block": BLOCK, "gpqa_included": args.include_gpqa, "jobs": rows, "est_gpu_hours_total": tot},
                               indent=1))
    by = {}
    for r in rows:
        m, d, _ = r["job"].split(":")
        by[(m, d)] = by.get((m, d), 0) + r["est_gpu_hours"]
    print(f"{len(rows)} jobs, about {tot:.0f} A100-hours in total (throughput assumed unless measured)")
    for (m, d), h in by.items():
        print(f"  {m:11s} {d:13s} {h:6.1f} h")
    print(f"manifest: {path}")


def run_manifest(args):
    man = json.loads(Path(args.manifest).read_text())
    jobs = [r["job"] for r in man["jobs"]]
    if man.get("block") != BLOCK or len(set(jobs)) != len(jobs):
        raise SystemExit("manifest has incorrect block size or duplicate jobs")
    if any(j.split(":")[1] == "gpqa_diamond" for j in jobs) and not args.include_gpqa:
        raise SystemExit("GPQA manifest requires --include-gpqa; otherwise build the default public-only plan")
    mine = [r["job"] for i, r in enumerate(man["jobs"]) if i % args.workers == args.worker]
    print(f"worker {args.worker}/{args.workers}: {len(mine)} jobs", flush=True)
    i = 0
    while i < len(mine):  # consecutive jobs of one model share a process (one model load)
        model = mine[i].split(":")[0]
        grp = [mine[i]]
        while i + len(grp) < len(mine) and mine[i + len(grp)].split(":")[0] == model:
            grp.append(mine[i + len(grp)])
        i += len(grp)
        cmd = [sys.executable, __file__, "--out", args.out, "--model", model, "--jobs", ",".join(grp),
               "--gpu_mem", str(args.gpu_mem), "--requests_per_call", str(args.requests_per_call)]
        if args.limit is not None:
            cmd += ["--limit", str(args.limit)]
        if args.include_gpqa:
            cmd += ["--include-gpqa"]
        if args.keep_text:
            cmd += ["--keep_text"]
        print("\n=== " + " ".join(cmd), flush=True)
        r = subprocess.run(cmd)
        if r.returncode:
            sys.exit(f"jobs {grp[0]}.. failed with code {r.returncode}; rerun the same command to resume")


def generate(args, model_tag, jobs):
    """jobs: list of (dataset, block). Writes missing (problem, block) files only."""
    if any(d == "gpqa_diamond" for d, _ in jobs) and not args.include_gpqa:
        raise SystemExit("GPQA requires --include-gpqa and approval/access on Hugging Face")
    hf, ctx_cap, _ = MODELS[model_tag]
    probs = {}
    for d in sorted({d for d, _ in jobs}):
        ps = load_problems(d)
        if args.limit:
            ps = ps[:args.limit]
        probs[d] = ps
        print(f"{d}: {len(ps)} problems", flush=True)
    work = []  # (dataset, problem, block)
    for d, b in jobs:
        root = Path(args.out) / "pools" / model_tag / d
        root.mkdir(parents=True, exist_ok=True)
        meta = root / "META.json"
        if not meta.exists():
            meta.write_text(json.dumps({"model": hf, "dataset": d, "hf": DATASETS[d][:3], "system": SYSTEM,
                                        "user": USER_MC if DATASETS[d][6] == "mc" else USER, "temperature": 1.0,
                                        "max_new_tokens": DATASETS[d][7], "block": BLOCK}, indent=1))
        work += [(d, p, b) for p in probs[d] if not shard_path(root, p["pid"], b).exists()]
    print(f"{len(work)} (problem, block) files to write", flush=True)
    if not work:
        return
    claim = Path(args.out) / "pools" / "_claims" / f"{model_tag}.{socket.gethostname()}.{os.getpid()}.json"
    claim.parent.mkdir(parents=True, exist_ok=True)
    claim.write_text(json.dumps({"jobs": [job_id(model_tag, d, b) for d, b in jobs], "start": time.time()}))
    from vllm import LLM, SamplingParams
    max_new = max(DATASETS[d][7] for d, _ in jobs)
    max_len = min(ctx_cap, max_new + 1024) if ctx_cap else max_new + 1024
    llm = LLM(model=hf, dtype="bfloat16", max_model_len=max_len, gpu_memory_utilization=args.gpu_mem,
              enable_prefix_caching=True, seed=0)
    tok = llm.get_tokenizer()
    per_call = max(1, args.requests_per_call // BLOCK)
    t0, done = time.time(), 0
    for g in range(0, len(work), per_call):
        group = work[g:g + per_call]
        prompts, params, owners = [], [], []
        for d, p, b in group:
            u = (USER_MC.format(problem=p["problem"], options=p["options"]) if p["kind"] == "mc"
                 else USER.format(problem=p["problem"]))
            text = tok.apply_chat_template([{"role": "system", "content": SYSTEM}, {"role": "user", "content": u}],
                                           tokenize=False, add_generation_prompt=True)
            plen = len(tok(text)["input_ids"])
            mt = min(DATASETS[d][7], max_len - plen - 8)
            if mt <= 0:
                raise ValueError(f"{p['pid']}: prompt does not fit model context cap")
            for idx in range(b * BLOCK, (b + 1) * BLOCK):
                s = seed_for(hf, p["pid"], idx)
                prompts.append(text)
                params.append(SamplingParams(n=1, temperature=1.0, top_p=1.0, top_k=-1, repetition_penalty=1.0,
                                             max_tokens=mt, seed=s))
                owners.append((d, p, b, idx, s, plen, mt))
        tg = time.time()
        outs = llm.generate(prompts, params, use_tqdm=False)
        sec = time.time() - tg
        if len(outs) != len(owners):
            raise RuntimeError(f"vLLM returned {len(outs)} outputs for {len(owners)} requests")
        rows, ntok = {}, 0
        for (d, p, b, idx, s, plen, mt), o in zip(owners, outs):
            c = o.outputs[0]
            mc = p["kind"] == "mc"
            r = {"pid": p["pid"], "idx": idx, "seed": s, "finish_reason": c.finish_reason,
                 "n_tokens": len(c.token_ids), "prompt_tokens": plen, "max_new_tokens": mt,
                 "label": (label_mc if mc else label)(c.text, c.finish_reason)}
            if not mc:
                r["boxed_tail"] = c.text[-300:]
                if args.keep_text:
                    r["text"] = c.text
            ntok += len(c.token_ids)
            rows.setdefault((d, p["pid"], b), []).append(r)
        for d, p, b in group:
            rr = rows[(d, p["pid"], b)]
            if len(rr) != BLOCK:
                raise RuntimeError(f"{p['pid']}: refusing to checkpoint a partial block")
            rr[0]["gold"] = p["gold"]
            write_atomic(shard_path(Path(args.out) / "pools" / model_tag / d, p["pid"], b), rr)
        with open(Path(args.out) / "pools" / model_tag / f"THROUGHPUT.{socket.gethostname()}.jsonl", "a") as f:
            f.write(json.dumps({"requests": len(prompts), "tokens": ntok, "seconds": sec, "host": socket.gethostname(),
                                "t": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
        done += len(group)
        el = time.time() - t0
        print(f"{done}/{len(work)} files, {ntok / sec:.0f} tok/s, {el / 60:.1f} min, "
              f"eta {el / done * (len(work) - done) / 60:.0f} min", flush=True)
    claim.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="e.g. /content/drive/MyDrive/a1_theory_exps")
    ap.add_argument("--preset", choices=list(PRESETS))
    ap.add_argument("--model", choices=list(MODELS))
    ap.add_argument("--datasets", nargs="*", choices=list(DATASETS))
    ap.add_argument("--n_per_problem", type=int, default=None, help="rounded up to a multiple of 128")
    ap.add_argument("--jobs", default=None, help="comma list of model:dataset:bN (used by --manifest)")
    ap.add_argument("--plan", choices=list(PLANS), help="write OUT/manifest_<plan>.json with GPU-hour estimates")
    ap.add_argument("--manifest", help="run this worker's share of a manifest")
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--limit", type=int, default=None, help="only the first N problems per dataset (smoke test)")
    ap.add_argument("--requests_per_call", type=int, default=4096,
                    help="requests per vLLM call (= work lost on preemption; files are written after each call)")
    ap.add_argument("--keep_text", action="store_true", help="store full generations (not for GPQA)")
    ap.add_argument("--list", action="store_true", help="validate dataset fields and report counts, then exit")
    ap.add_argument("--include-gpqa", action="store_true", help="explicitly opt into licensed GPQA-Diamond")
    ap.add_argument("--gpu_mem", type=float, default=0.90)
    args = ap.parse_args()
    if args.workers < 1 or not 0 <= args.worker < args.workers or (args.limit is not None and args.limit < 1):
        ap.error("require 0 <= worker < workers, and limit >= 1 if specified")
    if args.list:
        dsets = args.datasets or (PRESETS[args.preset][1] if args.preset else list(DATASETS))
        failed = []
        for d in dsets:
            if d == "gpqa_diamond":
                from huggingface_hub import get_token
                if not args.include_gpqa or not get_token():
                    print(f"{d}: SKIP (gated, expected {DATASETS[d][8]}; needs opt-in and authorized HF login)")
                    continue
            try:
                ps = load_problems(d)
                print(f"{d}: {len(ps)} problems (expected {DATASETS[d][8]})")
            except Exception as e:
                failed.append(d)
                print(f"{d}: FAIL {type(e).__name__}: {e}", file=sys.stderr)
        if failed:
            raise SystemExit(2)
        return
    if args.plan:
        return plan(args)
    if args.manifest:
        return run_manifest(args)
    if args.preset:
        model, dsets, n = PRESETS[args.preset]
        n = args.n_per_problem or n
    else:
        if not (args.model and (args.datasets or args.jobs)):
            ap.error("give --preset, or --model with --datasets/--jobs, or --plan, or --manifest")
        model, dsets, n = args.model, args.datasets or [], args.n_per_problem or BLOCK
    if args.jobs:
        jobs = [(j.split(":")[1], int(j.split(":")[2][1:])) for j in args.jobs.split(",")]
    else:
        jobs = [(d, b) for b in range((n + BLOCK - 1) // BLOCK) for d in dsets]
    generate(args, model, jobs)


if __name__ == "__main__":
    main()
