"""Loader for Qwen2.5-*-Instruct scored jsonl pools (pools15).

Does not modify B0 common.py or old results.

Primary law (PREREG.md): all correct samples are merged into one label
"CORRECT"; incorrect samples are labelled by their extracted_answer string;
each null extracted_answer is a unique singleton label (consumes draws, is
effectively never returned). Empty-string extracted_answer is kept as a
regular label, not treated as null.

Sensitivity: drop null samples and renormalise (same as B0 cost_sens.py).
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np


def load_scored_jsonl(path):
    """Return a list of problem dicts: pid, n, rows (list of sample dicts)."""
    by = defaultdict(list)
    path = Path(path)
    with path.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            by[r["pid"]].append(r)
    probs = []
    for pid, rows in by.items():
        rows = sorted(rows, key=lambda x: x.get("sample_idx", 0))
        probs.append({"pid": pid, "n": len(rows), "rows": rows})
    probs.sort(key=lambda p: str(p["pid"]))
    return probs


def law_array(prob, null_mode="singleton"):
    """Return (labels, p) for one problem.

    null_mode:
      - "singleton": each null is a unique label (PREREG primary)
      - "drop": exclude null samples, renormalise
    """
    counts = {}  # label -> count, insertion order
    n_noans = 0
    n_correct = 0
    n_used = 0
    for r in prob["rows"]:
        ans = r.get("extracted_answer")
        if ans is None:
            n_noans += 1
            if null_mode == "drop":
                continue
            # singleton reserved until the end
            continue
        n_used += 1
        if r.get("correct"):
            lab = "CORRECT"
            n_correct += 1
        else:
            lab = str(ans)
        counts[lab] = counts.get(lab, 0) + 1
    labels = list(counts.keys())
    cnt = [counts[l] for l in labels]
    if null_mode == "singleton":
        for i in range(n_noans):
            labels.append(f"<NOANS_{i}>")
            cnt.append(1)
        n_used = n_used + n_noans
    if not cnt:
        raise ValueError(f"empty law for pid={prob['pid']} mode={null_mode}")
    p = np.array(cnt, dtype=float)
    p /= p.sum()
    meta = dict(n_noans=n_noans, n_correct=n_correct, n_used=n_used, n=prob["n"])
    return labels, p, meta


def cdf_of(p):
    c = np.cumsum(p)
    c[-1] = 1.0
    return c
