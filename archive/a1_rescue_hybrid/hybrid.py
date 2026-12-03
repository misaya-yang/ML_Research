"""Exact product sampler on a named anchor and hidden, flat background supports.

The caller supplies raw independent sample oracles and a local unnormalized
q-score. Neither background support, its overlap size, nor q's scale is used.
"""

from fractions import Fraction
from math import ceil


def coin(probability, rng):
    """Exactly implement a rational Bernoulli probability using random bits."""
    p = Fraction(probability)
    if not 0 <= p <= 1:
        raise ValueError("Bernoulli probability outside [0,1]")
    return rng.randrange(p.denominator) < p.numerator


def background(draw, anchor):
    while True:
        x = draw()
        if x != anchor:
            return x


def augmented(draw, anchor, n, copies, rng):
    index = rng.randrange(n + copies)
    if index < copies:
        return ("virtual", index)
    return ("background", background(draw, anchor))


def calibrate(n, anchor, draw_q, score_q):
    """Return the anchor's product weight relative to one common background."""
    anchor_score = Fraction(score_q(anchor))
    if anchor_score < 0:
        raise ValueError("Negative score")
    if not anchor_score:
        return Fraction(0), None
    reference = background(draw_q, anchor)
    reference_score = Fraction(score_q(reference))
    if reference_score <= 0:
        raise ValueError("A sampled background state must have positive score")
    return n * anchor_score / reference_score, reference_score


def virtual_collision(n, anchor, theta, draw_p, draw_q, rng):
    copies = ceil(theta)
    while True:
        seen_p, seen_q = set(), set()
        while True:
            x = augmented(draw_p, anchor, n, copies, rng)
            y = augmented(draw_q, anchor, n, copies, rng)
            seen_p.add(x)
            seen_q.add(y)
            # Before this round the intersection was empty. Only x and y can
            # have become common. Choose uniformly even if both became eligible.
            candidates = []
            if x in seen_q:
                candidates.append(x)
            if y != x and y in seen_p:
                candidates.append(y)
            if candidates:
                winner = candidates[rng.randrange(len(candidates))]
                break
        kind, label = winner
        if kind == "background":
            return label
        if coin(theta / copies, rng):
            return anchor


def sample(n, anchor, draw_p, draw_q, score_q, rng):
    """Sample the exact product with at most two named, unnormalized q-scores.

    The certified p anchor/background score ratio is n. Each round pays for
    both augmented draws. The caller supplies distinct sample and decision
    streams. Labels must support equality and hashing.
    """
    if not isinstance(n, int) or n < 1:
        raise ValueError("Positive public background size required")
    theta, _ = calibrate(n, anchor, draw_q, score_q)
    return virtual_collision(n, anchor, theta, draw_p, draw_q, rng)


def sample_streamed(n, anchor, draw_p, draw_q, score_q, rng, *, poisson_marks=False):
    """Use a p,q,q schedule, or independent p:q=1:2 Poisson process marks.

    For integer theta the latter implements the priority race without clock
    arithmetic. For fractional theta, rational thinning preserves the law.
    """
    if not isinstance(n, int) or n < 1:
        raise ValueError("Positive public background size required")
    theta, _ = calibrate(n, anchor, draw_q, score_q)
    copies = ceil(theta)
    while True:
        seen = (set(), set())
        position = 0
        while True:
            mark = rng.randrange(3) if poisson_marks else position
            side = 0 if mark == 0 else 1
            position = (position + 1) % 3
            draw = draw_p if side == 0 else draw_q
            candidate = augmented(draw, anchor, n, copies, rng)
            if candidate in seen[1 - side]:
                break
            seen[side].add(candidate)
        kind, label = candidate
        if kind == "background":
            return label
        if coin(theta / copies, rng):
            return anchor


def sample_priced(n, anchor, price, draw_p, draw_q, score_q, rng):
    """Cold-start sampler, optimal up to constants on the frozen price regime.

    The score oracle charges each source-label key on first read, including
    calibration. h is private. price >= 1, 1 <= h <= n/4 and h <= theta <= 2h
    are needed for the cost guarantee. Every selected branch is exact.
    """
    price = Fraction(price)
    if price < 1 or not isinstance(n, int) or n < 1:
        raise ValueError("Need positive public background size and price >= 1")
    for _ in range(int(price // 2)):
        x, y = draw_p(), draw_q()
        if x == y:
            return x
    theta, reference_score = calibrate(n, anchor, draw_q, score_q)
    if price * price >= theta or not reference_score:
        return virtual_collision(n, anchor, theta, draw_p, draw_q, rng)
    # The proposed anchor is accepted outright. Each real label has the same
    # per-attempt proposal mass 1/(n+theta), then needs one membership check.
    while True:
        if coin(theta / (n + theta), rng):
            return anchor
        x = background(draw_p, anchor)
        if score_q(x) > 0:
            return x
