"""Run the two original checkpoints on Metal, one decoder layer and one context at a time."""

import argparse
import gc
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import struct
import sys
import time
from types import SimpleNamespace

for env in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[env] = "1"
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.pro_screen.a1_answers.drafts.low_load_q import (
    ALLOCATOR_LIMIT, DUTY, PROCESS_LIMIT, RESERVE, DutyCycle, Guard, digest, write_json,
)

OUT = ROOT / "results/pro_screen/a1_gpu_confirmation"
CACHE = ROOT / "results/local_runs/pro-a1-gpu-confirmation"
CONFIG = Path(__file__).with_name("protocol.json")
HEAD_CHUNK = 16384


class TensorFile:
    """Read original safetensors rows without materializing the whole checkpoint."""

    def __init__(self, path, np, mx):
        self.path, self.np, self.mx = path, np, mx
        self.stream = path.open("rb")
        size, = struct.unpack("<Q", self.stream.read(8))
        self.data_offset = 8 + size
        self.meta = json.loads(self.stream.read(size))

    def matrix(self, key):
        info = self.meta[key]
        dtype = {"F32": "<f4", "BF16": "<u2"}[info["dtype"]]
        return self.np.memmap(self.path, mode="r", dtype=dtype, shape=tuple(info["shape"]),
                              offset=self.data_offset + info["data_offsets"][0])

    def convert(self, data, key):
        value = self.mx.array(self.np.asarray(data))
        return value.view(self.mx.bfloat16) if self.meta[key]["dtype"] == "BF16" else value

    def tensor(self, key, rows=None):
        # Copy just this tensor/slice so old memory mappings do not accumulate on the GPU.
        mapped = self.matrix(key)
        source = mapped if rows is None else mapped[rows]
        return self.convert(self.np.array(source, copy=True), key)


def main(source):
    guard = Guard()
    initial = guard.check(start=True)
    started = time.monotonic()
    import numpy as np
    import mlx.core as mx
    import mlx.nn as nn
    from mlx_lm.models import gpt2, qwen2
    from mlx_lm.models.base import create_attention_mask

    mx.set_default_device(mx.gpu)
    mx.set_cache_limit(0)
    mx.set_memory_limit(ALLOCATOR_LIMIT)
    mx.reset_peak_memory()
    clock = DutyCycle(mx, guard)
    checked = 0.0

    def evaluate(fn):
        nonlocal checked
        if time.monotonic() - checked > 1:
            guard.check()
            checked = time.monotonic()

        def kernel():
            value = fn()
            mx.eval(value)
            return value

        return clock.run(kernel)

    lock = json.loads((OUT / "panel_lock.json").read_text())
    assert digest(CONFIG) == lock["protocol_sha256"]
    assert digest(OUT / "documents.jsonl") == lock["documents_sha256"]
    docs = [json.loads(line) for line in (OUT / "documents.jsonl").read_text().splitlines()]
    reference = json.loads((OUT.parent / "a1_cross/frozen_inputs.json").read_text())["per_source"][source]
    repo, revision = reference["source"].split("@")
    cache_name = "models--gpt2" if source == "p" else "models--" + repo.replace("/", "--")
    hub = Path(os.environ.get("HF_HUB_CACHE", Path.home() / ".cache/huggingface/hub"))
    directory = hub / cache_name / "snapshots" / revision
    weights = directory / "model.safetensors"
    assert digest(weights) == reference["file_sha256"]["model.safetensors"]
    assert digest(directory / "config.json") == reference["file_sha256"]["config.json"]
    model_config = json.loads((directory / "config.json").read_text())
    model_module = gpt2 if source == "p" else qwen2
    args = model_module.ModelArgs.from_dict(model_config)
    embedding = "wte.weight" if source == "p" else "model.embed_tokens.weight"
    depth = args.n_layer if source == "p" else args.num_hidden_layers
    width = args.n_embd if source == "p" else args.hidden_size
    ids = [doc[source + "_ids"] for doc in docs]
    dest = CACHE / source
    dest.mkdir(parents=True, exist_ok=True)
    marker = dest / "run_signature.json"
    signature = {"source": reference["source"], "weight_sha256": reference["file_sha256"]["model.safetensors"],
                 "inputs_sha256": lock["documents_sha256"], "code_sha256": digest(Path(__file__)),
                 "mlx": importlib.metadata.version("mlx"), "mlx_lm": importlib.metadata.version("mlx-lm"),
                 "device": "gpu", "batch": 1, "output_chunk": HEAD_CHUNK}
    if marker.exists() and json.loads(marker.read_text()) != signature:
        raise ValueError("Incompatible existing source checkpoint")
    write_json(marker, signature)
    tensors = TensorFile(weights, np, mx)
    checkpoint = dest / "hidden.npz"
    temporary = dest / "hidden.tmp.npz"
    guard.check()
    if checkpoint.is_file():
        with np.load(checkpoint) as previous:
            start_layer = int(previous["next_layer"])
            states = []
            for i, seq in enumerate(ids):
                stored = previous[str(i)]
                assert stored.shape == (1, len(seq), width)
                states.append(tensors.convert(stored, embedding))
    else:
        start_layer = 0
        states = []
        lookup = tensors.matrix(embedding)
        positions = tensors.tensor("wpe.weight") if source == "p" else None
        for seq in ids:
            vec = tensors.convert(lookup[seq], embedding)[None, :, :]
            states.append(evaluate(lambda: vec + positions[None, :len(seq), :] if source == "p" else vec))
        del lookup, vec, positions
    print(f"{source} Metal batch=1, {len(docs)} documents, decoder layers {start_layer}..{depth}", flush=True)

    for layer in range(start_layer, depth):
        old_prefix = f"h.{layer}." if source == "p" else f"model.layers.{layer}."
        module_prefix = f"model.{old_prefix}" if source == "p" else old_prefix
        subset = {k: tensors.tensor(k) for k in tensors.meta
                  if k.startswith(old_prefix) and k != old_prefix + "attn.bias"}
        sanitized = model_module.Model.sanitize(SimpleNamespace(args=args), subset)
        block = model_module.TransformerBlock(args)
        block.load_weights([(k.removeprefix(module_prefix), data) for k, data in sanitized.items()], strict=True)
        block.eval()
        del subset, sanitized
        for i in range(len(states)):
            state = states[i]
            states[i] = evaluate(lambda: block(state, create_attention_mask(state), cache=None))
        del block, state
        mx.clear_cache()
        if (layer + 1) % 8 == 0 or layer + 1 == depth:
            guard.check()
            with temporary.open("wb") as target:
                cpu_arrays = {str(i): np.array(h.view(mx.uint16) if source == "q" else h)
                              for i, h in enumerate(states)}
                np.savez(target, next_layer=layer + 1, **cpu_arrays)
                del cpu_arrays
            temporary.replace(checkpoint)
            print(f"{source} {layer+1}/{depth} layers, MLX peak {mx.get_peak_memory()/2**20:.0f} MiB", flush=True)

    if source == "p":
        norm = nn.LayerNorm(width, eps=args.layer_norm_epsilon)
        norm.load_weights([(s, tensors.tensor("ln_f." + s)) for s in ("weight", "bias")], strict=True)
    else:
        norm = nn.RMSNorm(width, eps=args.rms_norm_eps)
        norm.load_weights([("weight", tensors.tensor("model.norm.weight"))], strict=True)
    ends = [evaluate(lambda: norm(h[:, -1:, :])) for h in states]
    del states, norm
    gc.collect()
    vocab = int(args.vocab_size)
    scores = np.empty((len(docs), vocab), dtype=np.float32)
    for lo in range(0, vocab, HEAD_CHUNK):
        hi = min(lo + HEAD_CHUNK, vocab)
        matrix = tensors.tensor(embedding, slice(lo, hi))
        for i, h in enumerate(ends):
            score = evaluate(lambda: (h @ matrix.T).astype(mx.float32))
            scores[i, lo:hi] = np.asarray(score).reshape(-1)
        del matrix, score
        mx.clear_cache()
    tensors.stream.close()
    del ends
    native_digest = hashlib.sha256()
    worst_error = 0.0
    for i, row in enumerate(scores):
        if i % 16 == 0:
            guard.check()
        logits = row.astype("float64")
        weights = np.exp(logits - logits.max())
        probs = weights / math.fsum(weights)
        err = abs(math.fsum(probs) - 1.0)
        if not np.all(np.isfinite(probs) & (probs > 0)) or err > 2e-14:
            raise ValueError(f"Invalid model mass for document {i}")
        worst_error = max(worst_error, err)
        native_digest.update(probs.tobytes())
        name = dest / f"{i:04d}.npy"
        tmp = name.with_suffix(".tmp.npy")
        np.save(tmp, probs)
        tmp.replace(name)
    del scores
    final = guard.check()
    receipt = {"signature": signature, "documents": len(docs), "source_dtype": tensors.meta[embedding]["dtype"],
               "output_head_rows": vocab, "full_softmax": True,
               "native_weights_sha256": native_digest.hexdigest(), "max_normalization_error": worst_error,
               "resumed_after_decoder_layers": start_layer, "synchronized_gpu_work_window_seconds": clock.active,
               "requested_rest_seconds": clock.rest, "maximum_synchronized_burst_seconds": clock.max_burst,
               "target_gpu_duty": DUTY, "wall_seconds": time.monotonic() - started,
               "mlx_peak_bytes": mx.get_peak_memory(), "preflight": initial, "final": final,
               "minimum_free_plus_inactive_bytes_observed": guard.lowest, "process_limit_bytes": PROCESS_LIMIT,
               "reserve_bytes": RESERVE, "metal_allocation_limit": ALLOCATOR_LIMIT,
               "hardware": mx.device_info()}
    write_json(OUT / f"gpu_{source}.json", receipt)
    print(json.dumps({"source": source, "completed": len(docs), "wall_s": round(receipt["wall_seconds"], 2),
                      "mlx_peak_MiB": round(receipt["mlx_peak_bytes"]/2**20, 1),
                      "physical_peak_MiB": round(final["lifetime_peak_physical_bytes"]/2**20, 1)}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", choices=("p", "q"))
    main(parser.parse_args().source)
