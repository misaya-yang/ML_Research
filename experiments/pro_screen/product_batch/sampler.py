"""Sample a label with mass proportional to p[i]*q[i] using only fresh IID draws.

draw_p(n) and draw_q(n) return n independent hashable labels. The rng supplies
independent auxiliary randomness through NumPy Generator's integers/bytes API.
"""

from collections import Counter


_REJECT = object()


def _uniform_below(rng, limit):
    if limit <= (1 << 63) - 1:
        return int(rng.integers(limit))
    bits = (limit - 1).bit_length()
    while True:
        ticket = int.from_bytes(rng.bytes((bits + 7) // 8), "little")
        ticket &= (1 << bits) - 1
        if ticket < limit:
            return ticket


def removed_envelope(left, right, collisions, label):
    """Count the most matches possible after restoring any one common label."""
    rest_collisions = collisions - left[label] - right[label] + 1
    rest_peak = max(
        (left[key] + right[key] - 2 * (key == label) for key in left.keys() | right.keys()),
        default=0,
    )
    return int(rest_collisions + 1 + rest_peak)


def sample_block(draw_p, draw_q, rng, n, m, *, generic_envelope=False):
    """Return a label or the private rejection sentinel; each draw is charged."""
    left = Counter(draw_p(n))
    right = Counter(draw_q(m))
    matches = [(label, count * right[label]) for label, count in left.items() if label in right]
    collisions = sum(weight for _, weight in matches)
    if not collisions:
        return _REJECT

    ticket = _uniform_below(rng, collisions)
    for label, weight in matches:
        if ticket < weight:
            break
        ticket -= weight

    if generic_envelope:
        rest_collisions = collisions - left[label] - right[label] + 1
        bound = rest_collisions + (n - 1) + (m - 1) + 1
    else:
        bound = removed_envelope(left, right, collisions, label)
    if collisions == bound or _uniform_below(rng, bound) < collisions:
        return label
    return _REJECT


def sample_product(draw_p, draw_q, rng):
    """Return (label, p queries, q queries). Rejected batches are discarded."""
    size = 1
    queries_per_source = 0
    while True:
        label = sample_block(draw_p, draw_q, rng, size, size)
        queries_per_source += size
        if label is not _REJECT:
            return label, queries_per_source, queries_per_source
        size *= 2
