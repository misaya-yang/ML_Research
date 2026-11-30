"""Execute frozen, gold-free JSONL requests with actual MLX token accounting.

Each request gets a fresh KV cache and independently seeded sampling. The
generation budget counts every emitted token, including EOS. Input token counts,
model load time and per-request wall time are recorded separately.
"""
from __future__ import annotations

import argparse
import fcntl
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import time


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--requests", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--new-token-budget", type=int, required=True)
    args = ap.parse_args()
    # Downloads may run in parallel; one local model job owns the accelerator.
    # This lock is held until this process exits, including on an exception.
    lock_path = args.model.resolve().parent / ".research_generation.lock"
    generation_lock = lock_path.open("a+")
    lock_started = time.perf_counter()
    fcntl.flock(generation_lock.fileno(), fcntl.LOCK_EX)
    lock_wait_seconds = time.perf_counter() - lock_started
    requests = [json.loads(s) for s in args.requests.read_text().splitlines() if s.strip()]
    assert len({r["id"] for r in requests}) == len(requests)
    for row in requests:
        assert not {"gold", "solution_code", "reference_solution", "hidden_tests"} & row.keys()
        assert row["messages"] and all(m["role"] in {"system", "user", "assistant"} for m in row["messages"])
        assert int(row["max_new_tokens"]) > 0
    completed = {}
    if args.output.exists():
        for line in args.output.read_text().splitlines():
            row = json.loads(line)
            assert row["id"] not in completed
            completed[row["id"]] = row
    charged = sum(r["generated_tokens"] for r in completed.values())
    request_sha = digest(args.requests)
    for prior in completed.values():
        assert prior["request_file_sha256"] == request_sha
        assert prior["model_path"] == str(args.model.resolve())
    assert 0 <= charged <= args.new_token_budget

    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import generate_step
    from mlx_lm.sample_utils import make_sampler

    started = time.perf_counter()
    model, tokenizer = load(str(args.model))
    load_seconds = time.perf_counter() - started
    eos = getattr(tokenizer, "eos_token_ids", None)
    if eos is None:
        eos = [tokenizer.eos_token_id]
    elif isinstance(eos, int):
        eos = [eos]
    eos = {int(x) for x in eos if x is not None}
    metadata = {
        "machine": platform.platform(),
        "python": platform.python_version(),
        "mlx": importlib.metadata.version("mlx"),
        "mlx_lm": importlib.metadata.version("mlx-lm"),
        "model_path": str(args.model.resolve()),
        "request_file_sha256": request_sha,
        "model_metadata_sha256": {
            name: digest(args.model / name)
            for name in ("config.json", "tokenizer.json", "tokenizer_config.json")
            if (args.model / name).exists()
        },
        "model_load_wall_seconds": load_seconds,
        "accelerator_lock_wait_seconds": lock_wait_seconds,
        "runner_sha256": digest(Path(__file__)),
        "new_token_budget": args.new_token_budget,
        "existing_charged_generated_tokens": charged,
        "execution": "serial fresh cache per request; no prompt or prefix reuse",
        "environment_threads": {
            k: os.environ.get(k) for k in
            ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    meta_path = args.output.with_suffix(args.output.suffix + ".runtime.json")
    # Retain the first launch's receipt when resuming.
    if not meta_path.exists():
        meta_path.write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps({"event": "loaded", **metadata}), flush=True)
    with args.output.open("a") as out:
        for row in requests:
            if row["id"] in completed:
                continue
            remaining = args.new_token_budget - charged
            if remaining <= 0:
                break
            cap = min(int(row["max_new_tokens"]), remaining)
            begin = time.perf_counter()
            prompt = tokenizer.apply_chat_template(
                row["messages"], tokenize=True, add_generation_prompt=True,
                enable_thinking=bool(row.get("enable_thinking", False)),
            )
            if not isinstance(prompt, list):
                prompt = list(prompt)
            prompt = [int(t) for t in prompt]
            mx.random.seed(int(row["seed"]))
            sampler = make_sampler(
                temp=float(row.get("temperature", 0.6)),
                top_p=float(row.get("top_p", 0.95)),
            )
            tokens = []
            first_token_wall = None
            finish = "length"
            iterator = generate_step(mx.array(prompt), model, max_tokens=cap, sampler=sampler)
            for token, _ in iterator:
                value = int(token)
                tokens.append(value)
                if first_token_wall is None:
                    first_token_wall = time.perf_counter() - begin
                if value in eos:
                    finish = "eos"
                    break
                if len(tokens) == cap:
                    break
            if not tokens:
                raise RuntimeError(f"No generated token for {row['id']}")
            elapsed = time.perf_counter() - begin
            assert len(tokens) <= cap
            charged += len(tokens)
            record = {
                "id": row["id"], "task_id": row["task_id"],
                "arm": row.get("arm"), "parent_id": row.get("parent_id"),
                "seed": int(row["seed"]), "temperature": row.get("temperature", 0.6),
                "top_p": row.get("top_p", 0.95),
                "enable_thinking": bool(row.get("enable_thinking", False)),
                "request_file_sha256": request_sha,
                "model_path": str(args.model.resolve()),
                "prompt_token_ids": prompt,
                "prompt_tokens": len(prompt),
                "generated_token_ids": tokens,
                "generated_tokens": len(tokens),
                "generation_cap_this_call": cap,
                "requested_generation_cap": int(row["max_new_tokens"]),
                "cumulative_generated_tokens": charged,
                "finish_reason": finish,
                "first_token_wall_seconds": first_token_wall,
                "request_wall_seconds": elapsed,
                "text": tokenizer.decode(tokens),
                "completed_utc": datetime.now(timezone.utc).isoformat(),
            }
            assert charged <= args.new_token_budget
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            out.flush()
            os.fsync(out.fileno())
            print(json.dumps({
                "event": "completed", "id": row["id"],
                "prompt_tokens": len(prompt), "generated_tokens": len(tokens),
                "cumulative_generated_tokens": charged, "finish_reason": finish,
                "wall_seconds": elapsed,
            }), flush=True)
            del iterator
    print(json.dumps({"event": "finished", "generated_tokens": charged,
                      "requested_records": len(requests)}), flush=True)


if __name__ == "__main__":
    main()
