#!/usr/bin/env python3
"""Real autoregressive Qwen paths with a sample-only capped exact sampler."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import subprocess
import time
import numpy as np

from collision_power import sample_collision

REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
ALPHA = "2.75"
CAP = 640
PREFETCH = 32

class Cutoff(Exception):
    pass

def digest(raw):
    return sha256(raw).hexdigest()

def stable(*args):
    return int(digest("\0".join(map(str, args)).encode())[:16], 16) % (2**63 - 1)

def put(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise RuntimeError("conflicting durable autoregressive receipt: " + path.name)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    with tmp.open("wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)

def weighted(rng, weights):
    items = list(weights.items())
    total = sum(v for _, v in items)
    if not items or total <= 0:
        raise RuntimeError("fallback has no positive weight")
    u = rng.random() * total
    for label, weight in items:
        u -= weight
        if u <= 0:
            return int(label)
    return int(items[-1][0])

def fallback_35(labels, rng):
    c = Counter(map(int, labels))
    z = {i: n * (n - 1) * max(n - .5, 0) ** 1.5 for i, n in c.items() if n >= 2}
    return weighted(rng, z or c)

class GPUFIFOOracle:
    """The candidate sees only draw_one; prefetch is charged as raw draws."""
    def __init__(self, p, generator, torch, cap=CAP, prefetch=PREFETCH, check_batch=None):
        self.__p = p
        self.__generator = generator
        self.__torch = torch
        self.cap = cap
        self.prefetch = prefetch
        self._check_batch = check_batch
        self.committed = 0
        self.used = 0
        self.labels = []
        self._buffer = []
        self._pos = 0
    def draw_one(self):
        if self._pos >= len(self._buffer):
            if self._check_batch is not None:
                self._check_batch()
            left = self.cap - self.committed
            if left <= 0:
                raise Cutoff
            n = min(self.prefetch, left)
            x = self.__torch.multinomial(self.__p, n, replacement=True, generator=self.__generator)
            self._buffer = [int(v) for v in x.cpu().tolist()]
            self._pos = 0
            self.committed += n
            self.labels.extend(self._buffer)
            if self._check_batch is not None:
                self._check_batch()
        y = self._buffer[self._pos]
        self._pos += 1
        self.used += 1
        return y
    def draw_batch(self, n):
        return [self.draw_one() for _ in range(n)]

def batched_inputs(tokenizer, token_lists, device):
    rows = [{"input_ids": x} for x in token_lists]
    enc = tokenizer.pad(rows, padding=True, return_tensors="pt")
    return {k: v.to(device) for k, v in enc.items()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--split", choices=("smoke", "confirm"), required=True)
    ap.add_argument("--horizon", type=int, choices=(8, 32), required=True)
    ap.add_argument("--micro", type=int, default=4)
    ap.add_argument("--stream-tag", default="primary", help="independent reproducible raw-label stream identifier")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false",
                      OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA required; no CPU fallback")
    gpu_name = torch.cuda.get_device_name(0)
    if "A100" not in gpu_name or torch.cuda.mem_get_info()[0] < 6 * 2**30:
        raise RuntimeError("unexpected GPU or insufficient free memory")
    panel_raw = a.panel.read_bytes()
    rows = [json.loads(line) for line in panel_raw.splitlines() if line.strip()]
    seen_ids, seen_hashes = set(), set()
    for row in rows:
        h = digest(row["prompt"].encode("utf-8"))
        if not row["prompt"].strip() or row["id"] in seen_ids or h in seen_hashes:
            raise ValueError("blank or duplicate prompt/source")
        if row["split"] not in ("smoke", "confirm"):
            raise ValueError("invalid split")
        seen_ids.add(row["id"]); seen_hashes.add(h)
    selected = [row for row in rows if row["split"] == a.split]
    if a.limit:
        selected = selected[:a.limit]
    expected = 2 if a.split == "smoke" else 123
    if len(selected) != expected:
        raise ValueError(f"expected {expected} {a.split} contexts, found {len(selected)}")
    a.out.mkdir(parents=True, exist_ok=True)
    manifest = {"protocol": "sample-only-autoregressive-first-fallback-v1",
                "model": MODEL, "revision": REVISION, "alpha": ALPHA,
                "panel_sha256": digest(panel_raw), "split": a.split, "horizon": a.horizon,
                "stream_tag": a.stream_tag,
                "context_count": len(selected), "raw_cap_per_token": CAP,
                "prefetch_chunk": PREFETCH, "microbatch": a.micro,
                "gpu": gpu_name, "torch": torch.__version__,
                "source_draw_stream": "IID Qwen T=1 labels from current generated prefix; token choice appends to prefix; no teacher forcing",
                "tokenizer": "standard tokenizer special tokens, no chat template, no prompt truncation",
                "fallback": "first cutoff uses clipped empirical generalized-factorial alpha=3.5 from committed prefix labels",
                "path_tv_bound": "probability of at least one fallback by horizon; no tokenwise independence assumption",
                "seed": "SHA256(protocol, context_id, token_index)"}
    mp = a.out / "manifest.json"
    mraw = (json.dumps(manifest, indent=2) + "\n").encode()
    put(mp, mraw)
    outputs = a.out / "trajectories.jsonl"
    if outputs.exists():
        completed = {json.loads(line)["context_id"] for line in outputs.read_text().splitlines() if line.strip()}
    else:
        completed = set()
    tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, local_files_only=True, padding_side="left")
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    net = AutoModelForCausalLM.from_pretrained(MODEL, revision=REVISION, local_files_only=True,
                                               torch_dtype=torch.bfloat16).cuda().eval()
    target = [x for x in selected if x["id"] not in completed]
    start_all = time.monotonic()
    all_audit_events = []
    total_completed_tokens = 0
    total_raw_committed = 0
    # Batch independent contexts; each trajectory conditions only on its own chosen outputs.
    with outputs.open("ab", buffering=0) as outlog:
        for b0 in range(0, len(target), a.micro):
            batch = target[b0:b0+a.micro]
            prefixes = [tok(x["prompt"], add_special_tokens=True, truncation=False)["input_ids"] for x in batch]
            ids = [x["id"] for x in batch]
            token_runs = [[] for _ in batch]
            committed = [0 for _ in batch]
            consumed = [0 for _ in batch]
            fallbacks = [[] for _ in batch]
            token_committed = [[] for _ in batch]
            token_consumed = [[] for _ in batch]
            audit_files = [[] for _ in batch]
            model_forward_s = [0.0 for _ in batch]
            sampler_s = [0.0 for _ in batch]
            batch_start = time.monotonic()
            for t in range(a.horizon):
                enc = batched_inputs(tok, prefixes, "cuda")
                f0 = time.monotonic()
                with torch.inference_mode():
                    logits = net(**enc, use_cache=False).logits[:, -1, :].float()
                    probs = torch.softmax(logits, dim=-1)
                torch.cuda.synchronize()
                f_elapsed = time.monotonic() - f0
                for j in range(len(batch)):
                    model_forward_s[j] += f_elapsed / len(batch)
                    p = probs[j]
                    raw_gen = torch.Generator(device="cuda")
                    raw_gen.manual_seed(stable(manifest["protocol"], a.stream_tag, ids[j], t, "raw"))
                    alg_seed = stable(manifest["protocol"], a.stream_tag, ids[j], t, "algorithm")
                    algo_rng = random.Random(alg_seed)
                    oracle = GPUFIFOOracle(p, raw_gen, torch)
                    s0 = time.monotonic()
                    try:
                        token = int(sample_collision(oracle, algo_rng, ALPHA, r=2))
                        failed = False
                    except Cutoff:
                        failed = True
                        token = fallback_35(oracle.labels, algo_rng)
                    sampler_s[j] += time.monotonic() - s0
                    committed[j] += oracle.committed
                    consumed[j] += oracle.used
                    token_committed[j].append(oracle.committed)
                    token_consumed[j].append(oracle.used)
                    if failed:
                        # Evaluation-only continuation data. The online candidate never reads p.
                        p_cpu = p.detach().cpu().numpy().astype(np.float32, copy=True)
                        event_name = f"{sha256(ids[j].encode()).hexdigest()[:20]}-t{t+1:02d}.npz"
                        event_path = a.out / "audit_events" / event_name
                        tmp = event_path.with_suffix(".npz.part")
                        event_path.parent.mkdir(parents=True, exist_ok=True)
                        if not event_path.exists():
                            with tmp.open("wb") as f:
                                np.savez_compressed(f, q1=p_cpu, raw_prefix=np.asarray(oracle.labels, dtype=np.int32),
                                                    context_id=ids[j], token_index=t+1,
                                                    fallback_token=token, algorithm_seed=alg_seed,
                                                    prompt_sha256=digest(batch[j]["prompt"].encode("utf-8")))
                            tmp.replace(event_path)
                        fallbacks[j].append(t+1)
                        audit_files[j].append(event_name)
                    token_runs[j].append(token)
                    prefixes[j] = prefixes[j] + [token]
            batch_elapsed = time.monotonic() - batch_start
            for j, item in enumerate(batch):
                row = {"context_id": ids[j], "split": a.split, "horizon": a.horizon,
                       "prompt_sha256": digest(item["prompt"].encode("utf-8")),
                       "prompt_tokens": len(tok(item["prompt"], add_special_tokens=True, truncation=False)["input_ids"]),
                       "completed_tokens": len(token_runs[j]), "token_ids": token_runs[j],
                       "first_fallback_token": fallbacks[j][0] if fallbacks[j] else None,
                       "fallback_tokens": fallbacks[j], "audit_files": audit_files[j],
                       "token_raw_draws_committed": token_committed[j],
                       "token_raw_draws_consumed": token_consumed[j],
                       "raw_draws_committed_including_prefetch": committed[j],
                       "raw_draws_consumed_by_sampler": consumed[j],
                       "model_forward_wall_s_amortized": model_forward_s[j],
                       "sampler_wall_s": sampler_s[j],
                       "batch_end_to_end_wall_s": batch_elapsed,
                       "batch_size": len(batch)}
                outlog.write((json.dumps(row, separators=(",", ":")) + "\n").encode())
                outlog.flush(); os.fsync(outlog.fileno())
                total_completed_tokens += len(token_runs[j])
                total_raw_committed += committed[j]
                all_audit_events.extend(audit_files[j])
            print(json.dumps({"completed_contexts": min(b0+len(batch), len(target)),
                              "total_contexts": len(target), "batch_elapsed_s": batch_elapsed,
                              "tokens_completed": sum(map(len, token_runs)),
                              "raw_draws_committed": sum(committed),
                              "fallbacks": sum(map(len, fallbacks))}), flush=True)
    elapsed = time.monotonic() - start_all
    done = {"returncode": 0, "contexts": len(selected), "completed_contexts": len(selected),
            "completed_tokens_this_invocation": total_completed_tokens,
            "raw_draws_committed_this_invocation": total_raw_committed,
            "audit_events_this_invocation": all_audit_events,
            "elapsed_s": round(elapsed, 3), "trajectory_sha256": digest(outputs.read_bytes()),
            "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "gpu_pid": os.getpid()}
    put(a.out / "done.json", (json.dumps(done, indent=2) + "\n").encode())
    print(json.dumps(done, indent=2), flush=True)

if __name__ == "__main__":
    main()
