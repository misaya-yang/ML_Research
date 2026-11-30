"""Frozen MLX Qwen3.5 text inference with an optional log-retention intervention."""

from contextlib import contextmanager
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from mlx_lm.models import gated_delta
from mlx_lm.utils import load_model


MODEL_REVISION = "2fc06364715b967f1860aea9cf38778875588b17"
MODEL_PATH = Path(__file__).resolve().parent / ".cache" / "model"


def load_frozen(model_dir=MODEL_PATH):
    model, _ = load_model(Path(model_dir))
    model.eval()
    assert model.args.text_config["tie_word_embeddings"]
    return model


@mx.compile
def _log_alpha(A_log, a, dt_bias):
    # Same promotion and softplus argument as the pinned MLX checkpoint adapter.
    return -mx.exp(A_log.astype(mx.float32)) * nn.softplus(a + dt_bias)


@mx.compile
def _scaled_alpha(A_log, a, dt_bias, scale):
    return mx.exp((-mx.exp(A_log.astype(mx.float32)) * nn.softplus(a + dt_bias)) * scale)


@contextmanager
def _gate_context(scales, match_totals, match_scope, age_mask, capture):
    records = {"totals": [], "scope_totals": [], "age_totals": []}
    stock = gated_delta.compute_g
    layer = 0

    def intervene(A_log, a, dt_bias):
        nonlocal layer
        raw = _log_alpha(A_log, a, dt_bias)
        multiplier = scales
        if match_totals is not None:
            active = raw if match_scope is None else raw * match_scope
            required = match_totals[layer][:, None, :]
            denom = mx.sum(active, axis=1, keepdims=True)
            # Degenerate zero hazard is valid for a fully saturated head.
            ratio = mx.where(denom != 0, required / mx.where(denom != 0, denom, 1), 1)
            multiplier = ratio if match_scope is None else mx.where(match_scope, ratio, 1)
        if capture:
            effective = raw if multiplier is None else raw * multiplier
            records["totals"].append(mx.sum(effective, axis=1))
            if match_scope is not None:
                records["scope_totals"].append(mx.sum(effective * match_scope, axis=1))
            if age_mask is not None:
                records["age_totals"].append(mx.sum(effective * age_mask, axis=1))
        layer += 1
        if multiplier is None:
            return stock(A_log, a, dt_bias)
        return _scaled_alpha(A_log, a, dt_bias, multiplier)

    if scales is None and match_totals is None and not capture:
        yield records
        return
    gated_delta.compute_g = intervene
    try:
        yield records
    finally:
        gated_delta.compute_g = stock


def score(model, token_ids, candidate_ids=None, scales=None, *,
          match_totals=None, match_scope=None, age_mask=None, capture=False,
          readout=False):
    """Return last-position logits and optional layer x batch x head log-retention sums.

    Use batches of equal-length, unpadded sequences. A per-token scale of one
    is identity. A control can match total log retention on its own incoming
    activations, independently for each layer, sample, and head. With
    match_scope the control applies only inside that mask. No cache persists
    between conditions. This context manager is for single-threaded inference.
    """
    ids = mx.array(token_ids)
    if ids.ndim != 2:
        raise ValueError("Expected batch x sequence token IDs")

    def token_array(values, dtype):
        if values is None:
            return None
        arr = mx.array(values, dtype=dtype)
        if arr.shape != ids.shape:
            raise ValueError(f"Mask shape {arr.shape} must equal ids shape {ids.shape}")
        return arr[..., None]

    mult = token_array(scales, mx.float32)
    region = token_array(match_scope, mx.bool_)
    age = token_array(age_mask, mx.bool_)
    ref = None if match_totals is None else mx.array(match_totals, dtype=mx.float32)
    with _gate_context(mult, ref, region, age, capture) as records:
        hidden = model.model(ids)[:, -1:, :]
        # Use the exact original tied vocabulary projection, then select columns.
        logits = model.model.embed_tokens.as_linear(hidden)[:, 0, :]
        out = {k: mx.stack(v) for k, v in records.items() if v}
        if readout:
            out["greedy_ids"] = mx.argmax(logits, axis=-1)
            out["log_partition"] = mx.logsumexp(logits.astype(mx.float32), axis=-1)
        if candidate_ids is not None:
            logits = logits[:, mx.array(candidate_ids)]
        mx.eval(logits, *out.values())
    return np.array(logits.astype(mx.float32)), {k: np.array(v) for k, v in out.items()}
