"""Sample-only asymmetric product samplers and analytical costs for the 3-by-2 rule."""

import math

from sampler import _REJECT, sample_block


def one(draw):
    return next(iter(draw(1)))


def sample_three_by_two(draw_p, draw_q, rng):
    """Return (label, left calls, right calls), charging both pilot attempts."""
    first = one(draw_p), one(draw_q)
    if first[0] == first[1]:
        return first[0], 1, 1
    second = one(draw_p), one(draw_q)
    if second[0] == second[1]:
        return second[0], 2, 2

    left_repeats = first[0] == second[0]
    right_repeats = first[1] == second[1]
    np_calls = nq_calls = 2
    if left_repeats == right_repeats:
        while True:
            x, y = one(draw_p), one(draw_q)
            np_calls += 1
            nq_calls += 1
            if x == y:
                return x, np_calls, nq_calls

    n, m = (3, 2) if right_repeats else (2, 3)
    while True:
        label = sample_block(draw_p, draw_q, rng, n, m)
        np_calls += n
        nq_calls += m
        if label is not _REJECT:
            return label, np_calls, nq_calls


def sample_point_family(draw_p, draw_q, rng, right_budget=None):
    """Universally exact. Optimized for a uniform left law and point-mass right law.

    An integer right_budget trades left calls for right calls. None chooses
    the linear-left-cost endpoint without knowing either support.
    """
    if right_budget is not None and (not isinstance(right_budget, int) or right_budget < 1):
        raise ValueError("right_budget must be a positive integer or None")
    left_calls = right_calls = 0
    while True:
        seen = set()
        label = one(draw_p)
        while label not in seen:
            seen.add(label)
            label = one(draw_p)
        pilot_calls = len(seen) + 1
        size = pilot_calls ** 2
        if right_budget is None:
            n = size
            m = math.ceil(math.log(math.e + size) / math.log(math.log(math.exp(math.e) + size)))
        else:
            m = right_budget
            n = size * max(1, math.ceil(math.log(math.e + size) / (m * math.log(math.e * m))))
        label = sample_block(draw_p, draw_q, rng, n, m)
        left_calls += pilot_calls + n
        right_calls += m
        if label is not _REJECT:
            return label, left_calls, right_calls


def three_by_two_costs(z, p2, q2, p2q, pq2, p2q2):
    """Expected costs from normalized moments; also works with exact Fractions."""
    success_p = z * (3 - p2 - 3*z + 2*p2q)
    success_q = z * (3 - q2 - 3*z + 2*pq2)
    left_repeat_both_failed = p2 - 2*p2q + p2q2
    right_repeat_both_failed = q2 - 2*pq2 + p2q2
    both_repeat_both_failed = p2*q2 - p2q2
    use_p = right_repeat_both_failed - both_repeat_both_failed
    use_q = left_repeat_both_failed - both_repeat_both_failed
    tied = (1 - z)**2 - use_p - use_q
    if min(use_p, use_q, tied) < -1e-12 or not (success_p > 0 and success_q > 0):
        raise ArithmeticError("Invalid block or routing probability")
    common = 2 - z + tied / z
    left = common + 3*use_p/success_p + 2*use_q/success_q
    right = common + 2*use_p/success_p + 3*use_q/success_q
    neutral = 2*common + (use_p + use_q)*(5/success_p + 5/success_q)/2
    reverse = 2*common + 5*use_p/success_q + 5*use_q/success_p
    return {"paired": 2/z, "routed": left + right, "routed_p": left, "routed_q": right,
            "fixed_3p2q": 5/success_p, "fixed_2p3q": 5/success_q,
            "random_direction": neutral, "reverse_direction": reverse,
            "route_3p2q_mass": use_p, "route_2p3q_mass": use_q, "tie_mass": tied,
            "success_3p2q": success_p, "success_2p3q": success_q}
