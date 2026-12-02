"""Exact progressive single-source powering. The terminal budget is finite."""

from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from math import comb

from exact_blocks import draw_index, full_masses, original_weight, pattern, residual, sample_block


@lru_cache(maxsize=8192)
def old(rest, k):
    return original_weight(rest, (k,))


def lifted_weight(rest, n, k):
    """Per-witness coefficient inherited from the previous prefix, averaged over its last draw."""
    inherited = Q(0)
    for (cnt,), copies in Counter(rest).items():
        smaller = list(rest)
        smaller.remove((cnt,))
        if cnt > 1:
            smaller.append((cnt-1,))
        inherited += copies * cnt * old(pattern(smaller), k)
    return inherited / n


def next_masses(counts, k):
    """Original-n target remains after subtracting what could already have been emitted."""
    n = sum(counts)
    full = tuple((x,) for x in counts)
    desired = full_masses(full, (k,), lambda rest: old(rest, k))
    before = [Q(0)] * len(counts)
    if n > k:
        for i, count in enumerate(counts):
            if count >= k:
                before[i] = comb(count, k) * lifted_weight(residual(full, i, (k,)), n, k)
    assert all(a >= b for a, b in zip(desired, before)) and sum(desired) <= 1
    available = 1 - sum(before)
    if available == 0:
        return None
    return [(a-b) / available for a, b in zip(desired, before)]


def sample_power_attempt(oracle, k, limit, rng):
    """A finite attempt using only equality and an unbiased randrange. Return flag, label and calls."""
    if type(k) is not int or type(limit) is not int or k < 1 or limit < k:
        raise ValueError("limit must cover a positive integer power")
    labels, counts = [], []
    for n in range(1, limit+1):
        label = oracle()
        for i, earlier in enumerate(labels):
            if label == earlier:
                break
        else:
            i = len(labels)
            labels.append(label)
            counts.append(0)
        counts[i] += 1
        if n < k:
            if limit == k and len(labels) > 1:
                return False, None, n
            continue
        masses = next_masses(counts, k)
        if masses is None:
            raise AssertionError("a terminal prefix cannot survive")
        chosen = draw_index(masses, rng)
        if chosen is not None:
            return True, labels[chosen], n
    return False, None, limit


def test_ordered(k, limit, p):
    """Enumerate all complete ordered tapes and absorb private choices exactly."""
    actual = [Q(0)] * len(p)
    expected = [Q(0)] * len(p)
    for seq in product(range(len(p)), repeat=limit):
        mass, survival = Q(1), Q(1)
        counts = [0] * len(p)
        for n, label in enumerate(seq, 1):
            mass *= p[label]
            counts[label] += 1
        wanted = full_masses(tuple((n,) for n in counts), (k,), lambda rest: old(rest, k))
        expected = [a + mass*b for a, b in zip(expected, wanted)]
        counts = [0] * len(p)
        for n, label in enumerate(seq, 1):
            counts[label] += 1
            if n < k or not survival:
                continue
            chances = next_masses(counts, k)
            assert chances is not None
            for i, probability in enumerate(chances):
                actual[i] += mass * survival * probability
            survival *= 1-sum(chances)
    assert actual == expected
    z = sum(x**k for x in p)
    assert all(r*z == x**k*sum(actual) for x, r in zip(p, actual))
    return {"k": k, "limit": limit, "tapes": len(p)**limit,
            "return_masses": list(map(str, actual))}


def binary_success(n, k, p):
    """Exact probability of original one-block acceptance from a residual binomial law."""
    t = n-k
    mean_coefficient = sum(comb(t,i)*p**i*(1-p)**(t-i) *
                           old(pattern(((i,), (t-i,))), k) for i in range(t+1))
    return comb(n,k)*(p**k+(1-p)**k)*mean_coefficient


def binary_costs(k, limit, p):
    successes = [binary_success(n,k,p) for n in range(k,limit+1)]
    s = successes[-1]
    z = p**k+(1-p)**k
    first_mismatch_cost = 1 + sum(p**j+(1-p)**j for j in range(1,k))
    minimal = first_mismatch_cost / z
    if limit == k:
        progressive = one_witness = minimal
    else:
        progressive = (k + sum(1-q for q in successes[:-1])) / s
        one_witness = (limit-(limit-k)*z) / s
    # For a binary input each collision map that sees both labels fixes them
    # both. Coalescence needs a block whose first k labels are all identical.
    first_kfold = sum(comb(n,i)*p**i*(1-p)**(n-i) for n in range(2*k-1)
                      for i in range(n+1) if i < k and n-i < k)
    cftp = first_kfold/z
    binary_lower = Q(k*k) if p == Q(1,2) else k*(2*p**k/z-1)/(2*p-1)
    return {"k": k, "p": str(p), "limit": limit, "old_block": float(limit/s),
            "one_early_witness": float(one_witness),
            "progressive": float(progressive), "early_rejection": float(minimal),
            "collision_map_cftp": float(cftp), "binary_promise_optimum": float(binary_lower),
            "success": float(s)}


def check_minimal_block():
    """Check actual paid draws for both implementations on all 16 fair four-flip tapes."""
    from random import Random
    k = 4
    paid, accepted = 0, 0
    for sequence in product((0, 1), repeat=k):
        first = sample_power_attempt(iter(sequence).__next__, k, k, Random(0))
        second = sample_block([iter(sequence).__next__], (k,), (k,), Random(0))
        assert first == (second[0], second[1], second[2][0])
        accepted += first[0]
        paid += first[2]
    per_attempt = Q(paid, 2**k)
    success = Q(accepted, 2**k)
    per_output = per_attempt / success
    assert (per_attempt, success, per_output) == (Q(11,4), Q(1,8), Q(22))
    prices = binary_costs(k, k, Q(1,2))
    assert prices["progressive"] == prices["one_early_witness"] == per_output
    assert prices["old_block"] == 32
    return {"k": k, "limit": k, "p": "1/2", "tapes": 2**k,
            "mean_paid_per_attempt": str(per_attempt), "success": str(success),
            "mean_paid_per_output": str(per_output), "old_full_payment": "32"}


if __name__ == "__main__":
    import json
    checks = [test_ordered(2, 5, (Q(2,3),Q(1,3))),
              test_ordered(2, 6, (Q(1,2),Q(1,3),Q(1,6))),
              test_ordered(3, 7, (Q(3,4),Q(1,4)))]
    prices = [binary_costs(k, factor*k, p)
              for k in (2,4,6,8) for factor in (2,4) for p in (Q(1,2),Q(3,4))]
    print(json.dumps({"ordered_checks": checks, "finite_restart_costs": prices,
                      "minimal_block_cost_check": check_minimal_block()}, indent=2))
