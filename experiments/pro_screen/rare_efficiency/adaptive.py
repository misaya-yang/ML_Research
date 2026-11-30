"""Sample a normalized product by adaptive integer-width batches using only IID labels."""

from collections import Counter
from math import isqrt
from pathlib import Path
import sys
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "product_batch"))
from sampler import removed_envelope


class Trace(NamedTuple):
    label: object
    p_pilot: int
    q_pilot: int
    p_batch: int
    q_batch: int
    rounds: int


_REJECT = object()


def left_width(width, peak_p, peak_q):
    # Half-integers round up towards one more p draw, exactly in integers.
    denom = peak_p + peak_q
    rounded = (2 * width * peak_q + denom) // (2 * denom)
    return min(width - 1, max(1, rounded))


def _draw_label(left, right, rng):
    matches = [(label, a * right[label]) for label, a in left.items() if label in right]
    collisions = sum(w for _, w in matches)
    if not collisions:
        return _REJECT
    ticket = rng.randrange(collisions)
    for label, weight in matches:
        if ticket < weight:
            break
        ticket -= weight
    bound = removed_envelope(left, right, collisions, label)
    if bound == collisions or rng.randrange(bound) < collisions:
        return label
    return _REJECT


def sample_from_counts(count_p, count_q, rng, *, resource_tick=None):
    """Equivalent sufficient-statistic interface for independently generated IID batches.

    Each count function takes the requested number of draws and returns a Counter.
    resource_tick, if supplied, only throttles CPU and inspects process memory.
    """
    k = 0
    pilot = p_batch = q_batch = 0
    while True:
        k += 1
        l = 1 + isqrt(k - 1)
        peak_p = max(count_p(l).values())
        peak_q = max(count_q(l).values())
        pilot += l
        width = k + 2
        n = left_width(width, peak_p, peak_q)
        m = width - n
        label = _draw_label(count_p(n), count_q(m), rng)
        p_batch += n
        q_batch += m
        if resource_tick is not None:
            resource_tick()
        if label is not _REJECT:
            return Trace(label, pilot, pilot, p_batch, q_batch, k)


def sample_rare_product(draw_p, draw_q, rng, *, resource_tick=None):
    """User-facing scalar sample-only sampler. Each callable returns one IID label."""
    def count_p(n):
        return Counter(draw_p() for _ in range(n))

    def count_q(n):
        return Counter(draw_q() for _ in range(n))

    return sample_from_counts(count_p, count_q, rng, resource_tick=resource_tick)
