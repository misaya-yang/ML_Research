"""Exp 5a (GPU) - regenerate ICLR'27's empirical answer pools (App F.1), resumable on Colab.

Their protocol (App F.1, read from the paper text): Qwen2.5-7B-Instruct and Qwen2.5-1.5B-Instruct served with
vLLM; system "You are a helpful assistant."; user "Can you solve the following math problem? [problem] Please
reason step by step, and put your final answer within \\boxed{}."; temperature 1, no top-p/top-k/repetition
changes; max new tokens 2048 (MATH500) / 4096 (AIME); every generation is its own request with its own seed.
Pools: 7B MATH500 86-87 per problem; 7B AIME 2024+2025 64 per problem; 1.5B MATH500 327-328 per problem.

Output: one gzip JSONL per problem under OUT/pools/<model_tag>/<dataset>/, written atomically, so a killed
session loses at most the problems in flight. Rerun the same command to resume. Each line:
  {pid, idx, seed, finish_reason, n_tokens, label, boxed_tail}   (+ text with --keep_text)
Dataset ids below are the usual Hugging Face copies; check them once (--list) before a long run.
"""
import argparse
import gzip
import hashlib
import json
import os
import time
from pathlib import Path

from answer_label import label

SYSTEM = "You are a helpful assistant."
USER = ("Can you solve the following math problem? {problem} "
        "Please reason step by step, and put your final answer within \\boxed{{}}.")

DATASETS = {
    # name: (hf id, config, split, problem field candidates, answer field candidates, id field candidates)
    "math500": ("HuggingFaceH4/MATH-500", None, "test", ["problem"], ["answer"], ["unique_id"]),
    "aime2024": ("Maxwell-Jia/AIME_2024", None, "train", ["Problem", "problem"], ["Answer", "answer"], ["ID", "id"]),
    "aime2025-I": ("opencompass/AIME2025", "AIME2025-I", "test", ["question", "problem"], ["answer"], []),
    "aime2025-II": ("opencompass/AIME2025", "AIME2025-II", "test", ["question", "problem"], ["answer"], []),
}
PRESETS = {  # (model, datasets, pool size, max_tokens)
    "7b_math500": ("Qwen/Qwen2.5-7B-Instruct", ["math500"], 87, 2048),
    "7b_aime": ("Qwen/Qwen2.5-7B-Instruct", ["aime2024", "aime2025-I", "aime2025-II"], 64, 4096),
    "1.5b_math500": ("Qwen/Qwen2.5-1.5B-Instruct", ["math500"], 328, 2048),
}


def load_problems(name):
    from datasets import load_dataset
    hf, cfg, split, pf, af, idf = DATASETS[name]
    ds = load_dataset(hf, cfg, split=split)
    cols = ds.column_names
    pick = lambda cands: next((c for c in cands if c in cols), None)
    p, a, i = pick(pf), pick(af), pick(idf)
    if p is None:
        raise SystemExit(f"{name}: none of {pf} in columns {cols}; edit DATASETS")
    out = []
    for j, row in enumerate(ds):
        pid = f"{name}/{row[i] if i else j}"
        out.append({"pid": pid, "problem": row[p], "gold": str(row[a]) if a else None})
    return out


def seed_for(model, pid, idx):
    return int(hashlib.sha256(f"a1-theory-exps/{model}/{pid}/{idx}".encode()).hexdigest()[:15], 16)


def shard_path(root, pid):
    return root / (hashlib.sha256(pid.encode()).hexdigest()[:20] + ".jsonl.gz")


def write_atomic(path, rows):
    tmp = path.with_suffix(".part")
    with gzip.open(tmp, "wt") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(tmp, "rb") as f:
        os.fsync(f.fileno())
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--preset", choices=list(PRESETS), required=True)
    ap.add_argument("--out", required=True, help="e.g. /content/drive/MyDrive/a1_theory_exps")
    ap.add_argument("--pool", type=int, default=None, help="override pool size per problem")
    ap.add_argument("--limit", type=int, default=None, help="only the first N problems (smoke test)")
    ap.add_argument("--group", type=int, default=16, help="problems per vLLM call (lost on preemption)")
    ap.add_argument("--keep_text", action="store_true")
    ap.add_argument("--list", action="store_true", help="print dataset sizes and one example, then exit")
    ap.add_argument("--gpu_mem", type=float, default=0.90)
    args = ap.parse_args()
    model, dsets, pool, max_tokens = PRESETS[args.preset]
    pool = args.pool or pool
    probs = []
    for d in dsets:
        ps = load_problems(d)
        print(f"{d}: {len(ps)} problems; first pid {ps[0]['pid']}", flush=True)
        probs += ps
    if args.list:
        print(json.dumps(probs[0], ensure_ascii=False)[:600])
        return
    if args.limit:
        probs = probs[:args.limit]
    tag = args.preset
    root = Path(args.out) / "pools" / tag
    root.mkdir(parents=True, exist_ok=True)
    meta = {"model": model, "datasets": dsets, "pool": pool, "max_tokens": max_tokens, "system": SYSTEM,
            "user": USER, "temperature": 1.0, "problems": len(probs)}
    (root / "META.json").write_text(json.dumps(meta, indent=1))
    todo = [p for p in probs if not shard_path(root, p["pid"]).exists()]
    print(f"{len(probs) - len(todo)} problems done, {len(todo)} to go", flush=True)
    if not todo:
        return
    from vllm import LLM, SamplingParams
    llm = LLM(model=model, dtype="bfloat16", max_model_len=max_tokens + 1024,
              gpu_memory_utilization=args.gpu_mem, enable_prefix_caching=True, seed=0)
    tok = llm.get_tokenizer()
    t0 = time.time()
    for g in range(0, len(todo), args.group):
        group = todo[g:g + args.group]
        prompts, params, owners = [], [], []
        for p in group:
            msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": USER.format(problem=p["problem"])}]
            text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            for idx in range(pool):
                s = seed_for(model, p["pid"], idx)
                prompts.append(text)
                params.append(SamplingParams(n=1, temperature=1.0, top_p=1.0, top_k=-1, repetition_penalty=1.0,
                                             max_tokens=max_tokens, seed=s))
                owners.append((p["pid"], idx, s))
        outs = llm.generate(prompts, params, use_tqdm=False)
        rows = {p["pid"]: [] for p in group}
        for (pid, idx, s), o in zip(owners, outs):
            c = o.outputs[0]
            r = {"pid": pid, "idx": idx, "seed": s, "finish_reason": c.finish_reason, "n_tokens": len(c.token_ids),
                 "label": label(c.text, c.finish_reason), "boxed_tail": c.text[-300:]}
            if args.keep_text:
                r["text"] = c.text
            rows[pid].append(r)
        for p in group:
            rr = rows[p["pid"]]
            rr[0]["gold"] = p["gold"]
            write_atomic(shard_path(root, p["pid"]), rr)
        done = g + len(group)
        el = time.time() - t0
        print(f"{done}/{len(todo)} problems, {el / 60:.1f} min, eta {el / done * (len(todo) - done) / 60:.0f} min",
              flush=True)


if __name__ == "__main__":
    main()
