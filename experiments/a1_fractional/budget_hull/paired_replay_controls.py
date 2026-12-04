"""Frozen deadline comparator functions. No sample bank or model text is distributed."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parents[2]/"Claude_worksapce/A_STAR_Long/calm_quality"))
from collision_power import sample_collision
ALPHA_TARGET=2.75
BUDGET=640
CHECKPOINTS=(64,128,256,384,640)

class Cutoff(Exception):
    pass

class Oracle:
    def __init__(self, seq):
        self.seq = seq
        self.used = 0
    def draw_one(self):
        if self.used >= len(self.seq):
            raise Cutoff
        x = int(self.seq[self.used])
        self.used += 1
        return x
    def draw_batch(self, n):
        return [self.draw_one() for _ in range(n)]

def stable(*args):
    raw = "\0".join(map(str, args)).encode()
    return int(sha256(raw).hexdigest()[:16], 16)

def powered_weights(c, alpha):
    out = {}
    for label, n in c.items():
        if n < 2:
            continue
        w = n * (n - 1) * max(n - .5, 0) ** (alpha - 2)
        if w > 0:
            out[label] = w
    return out or dict(c)

def integer_weights(c, k):
    out = {}
    for label, n in c.items():
        w = 1
        for j in range(k):
            w *= max(n - j, 0)
        if w:
            out[label] = w
    return out or dict(c)

def jackknife_weights(c, alpha):
    labels = list(c)
    n = np.asarray([c[x] for x in labels], dtype=float)
    N = float(n.sum())
    def score(a):
        return a * np.maximum(a - 1, 0) * np.maximum(a - .5, 0) ** (alpha - 2)
    w, wm = score(n), score(n - 1)
    W = float(w.sum())
    d = w - wm
    den = W - d
    if W <= 0 or np.any(den <= 0):
        return dict(c)
    drop = w * np.dot(n / N, 1 / den) - (n / N) * d / den
    j = np.maximum(0, N * w / W - (N - 1) * drop)
    if not np.isfinite(j).all() or j.sum() <= 0:
        return dict(c)
    return dict(zip(labels, j))

def choose(rng, weights):
    labels = list(weights)
    values = np.asarray([weights[x] for x in labels], dtype=float)
    total = values.sum()
    if not labels or not np.isfinite(total) or total <= 0:
        raise RuntimeError("empty or invalid sampler weights")
    return int(labels[int(np.searchsorted(np.cumsum(values), rng.random() * total, side="right")) % len(labels)])

def candidate(seq, rng, arm, config=None):
    c_all = Counter(map(int, seq))
    if arm == "wald640_abstain" or arm == "wald35_fallback":
        oracle = Oracle(seq)
        try:
            y = sample_collision(oracle, rng, str(ALPHA_TARGET), r=2)
            return y, oracle.used, False
        except Cutoff:
            if arm == "wald640_abstain":
                return None, len(seq), True
            return choose(rng, powered_weights(c_all, 3.5)), len(seq), True
    if arm == "mix23":
        k = 3 if rng.random() < .75 else 2
        return choose(rng, integer_weights(c_all, k)), len(seq), False
    if arm in ("factorial", "factorial_tuned"):
        budget, alpha = config
        c = Counter(map(int, seq[:budget]))
        return choose(rng, powered_weights(c, alpha)), budget, False
    if arm in ("adaptive_jk", "adaptive_jk_tuned"):
        p6 = float(config)
        threshold = 6 if rng.random() < p6 else 12
        used = BUDGET
        c = None
        for gate in CHECKPOINTS:
            c = Counter(map(int, seq[:gate]))
            used = gate
            if max(c.values(), default=0) >= threshold:
                break
        return choose(rng, jackknife_weights(c, ALPHA_TARGET)), used, False
    raise ValueError(arm)
