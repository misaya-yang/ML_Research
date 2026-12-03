"""Sample-only independent-threshold gates. Generators yield once per paid IID label."""

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction as F
from itertools import product
import json
from math import comb, isqrt, prod
from random import Random


def counts_by_equality(samples):
    labels, counts = [], []
    for sample in samples:
        for index, label in enumerate(labels):
            if label == sample:
                counts[index] += 1
                break
        else:
            labels.append(sample)
            counts.append(1)
    return labels, counts


def insertion_bound(rest, k):
    total = sum(comb(v, k) for v in rest)
    largest = max(rest, default=0)
    return total + comb(largest + k, k) - comb(largest, k)


def gate_weights(counts, k, threshold):
    weights = [0] * len(counts)
    for i, y in enumerate(counts):
        if y >= k:
            rest = list(counts)
            rest[i] -= k
            if insertion_bound(rest, k) <= threshold:
                weights[i] = comb(y, k)
    assert sum(weights) <= threshold
    return weights


def read_batch(n):
    samples = []
    for _ in range(n):
        samples.append((yield))
    return counts_by_equality(samples)


def try_gate(n, k, threshold, rng):
    labels, counts = yield from read_batch(n)
    ticket = rng.randrange(threshold)
    for label, w in zip(labels, gate_weights(counts, k, threshold)):
        if ticket < w:
            return True, label
        ticket -= w
    return False, None


def residual_pilot(k, rng):
    """No tuning inputs: ten tries per doubling, including all pilots and failed batches."""
    if type(k) is not int or k < 1:
        raise ValueError("Expected a positive integer power")
    n = k
    while True:
        for _ in range(10):
            _, rest = yield from read_batch(n - k)
            ok, label = yield from try_gate(n, k, insertion_bound(rest, k), rng)
            if ok:
                return label
        n *= 2


def full_pilot(k, rng, n=None):
    """Estimate the main-batch maximum count on an independent paid n-sample pilot."""
    if type(k) is not int or k < 1:
        raise ValueError("Expected a positive integer power")
    if n is None:
        n = 32 * k * (1 + isqrt(k - 1))
    if n < k:
        raise ValueError("The main batch must cover k samples")
    while True:
        _, pilot_counts = yield from read_batch(n)
        threshold = 4 * max(1, comb(max(pilot_counts), k))
        ok, label = yield from try_gate(n, k, threshold, rng)
        if ok:
            return label
        # A fixed n and scalar threshold can otherwise make other input laws
        # impossible to accept. This trial charges k fresh draws, even on failure.
        labels, _ = yield from read_batch(k)
        if len(labels) == 1:
            return labels[0]


def recursive(k):
    """An ordinary balanced restart tree at powers of two."""
    if k < 1 or k & (k - 1):
        raise ValueError("Balanced recursion here requires a positive power of two")
    if k == 1:
        return (yield)
    while True:
        left = yield from recursive(k // 2)
        right = yield from recursive(k // 2)
        if left == right:
            return left


def race(k, rng):
    """Alternate individual IID calls of the residual pilot and balanced tree."""
    arms = [residual_pilot(k, rng), recursive(k)]
    for arm in arms:
        next(arm)
    while True:
        for arm in arms:
            value = yield
            try:
                arm.send(value)
            except StopIteration as end:
                return end.value


def sample(program, iid):
    """Run a generator on a fresh exact source; return its output and complete call count."""
    next(program)
    calls = 0
    while True:
        label = iid()
        calls += 1
        try:
            program.send(label)
        except StopIteration as end:
            return end.value, calls


def all_counts(n, p):
    """Enumerate ordered tapes of a small, explicitly given law for finite algebra checks."""
    masses = defaultdict(F)
    for tape in product(range(len(p)), repeat=n):
        freq = Counter(tape)
        masses[tuple(freq[x] for x in range(len(p)))] += prod(p[x] for x in tape)
    return dict(masses)


def finite_check(p):
    n, k = 4, 2
    z = sum(x**k for x in p)
    scale = comb(n, k) * z
    main = all_counts(n, p)
    envelope = defaultdict(F)
    for rest, weight in all_counts(n - k, p).items():
        envelope[insertion_bound(rest, k)] += weight
    full_threshold = defaultdict(F)
    for counts, mass in main.items():
        full_threshold[4 * max(1, comb(max(counts), k))] += mass
    results = {}
    for name, thresholds in [("residual_pilot", envelope), ("full_pilot", full_threshold),
                             ("threshold_3", {3: F(1)}), ("threshold_6", {6: F(1)})]:
        labels = [F(0)] * len(p)
        for m, pm in thresholds.items():
            for counts, mass in main.items():
                for i, w in enumerate(gate_weights(counts, k, m)):
                    labels[i] += pm * mass * F(w, m)
        prob = sum(labels)
        predicted = scale * sum(pm * sum(w for h, w in envelope.items() if h <= m) / m
                                for m, pm in thresholds.items())
        assert prob == predicted and all(v * z == prob * x**k for x, v in zip(p, labels))
        results[name] = {"success": str(prob), "joint_output_masses": list(map(str, labels))}
    local = scale * sum(w / h for h, w in envelope.items())
    best = max(F(results[k]["success"]) for k in ("threshold_3", "threshold_6"))
    return {"p": list(map(str, p)), "k": k, "n": n, "residual_envelope": {str(h): str(w) for h, w in envelope.items()},
            "local_success": str(local), "best_independent_threshold_success": str(best),
            "same_batch_success_ratio": str(local / best), "rules": results}


def multinomial(n, weights):
    """Enumerate histograms with exact integer masses, divided later by sum(weights)**n."""
    if len(weights) == 1:
        yield (n,), weights[0]**n
        return
    for count in range(n + 1):
        prefix = comb(n, count) * weights[0]**count
        for tail, mass in multinomial(n - count, weights[1:]):
            yield (count,) + tail, prefix * mass


def batch_certificate(k, n, weights):
    """Exact fixed-batch comparison on an explicitly enumerated finite rational input."""
    if not weights or min(weights) < 1 or not 1 <= k <= n:
        raise ValueError("Expected positive integer weights and 1 <= k <= n")
    total = sum(weights)
    z = sum(F(x, total)**k for x in weights)
    scale = comb(n, k) * z
    distribution = Counter()
    for rest, mass in multinomial(n - k, weights):
        distribution[insertion_bound(rest, k)] += mass
    normalizer = total**(n - k)
    assert sum(distribution.values()) == normalizer
    support = sorted(distribution)
    cumulative = [0]
    for h in support:
        cumulative.append(cumulative[-1] + distribution[h])

    def gate(m):
        return scale * F(cumulative[bisect_right(support, m)], normalizer * m)

    best_m = max(support, key=gate)
    local = scale * sum(F(mass, normalizer * h) for h, mass in distribution.items())
    pilot = sum(F(mass, normalizer) * gate(h) for h, mass in distribution.items())
    full = Counter()
    for counts, mass in multinomial(n, weights):
        full[4 * max(1, comb(max(counts), k))] += mass
    assert sum(full.values()) == total**n
    full_success = sum(F(mass, total**n) * gate(m) for m, mass in full.items())
    assert 0 < gate(best_m) <= local <= 1 and max(pilot, full_success) <= gate(best_m)
    return {"k": k, "n": n, "weights": weights, "local_success": str(local),
            "best_fixed_threshold": best_m, "best_fixed_threshold_success": str(gate(best_m)),
            "paid_residual_pilot_success": str(pilot), "paid_full_pilot_success": str(full_success),
            "full_pilot_plus_unanimous_expected_calls": str(
                (2*n + (1-full_success)*k) / (full_success + (1-full_success)*z))}


def checks():
    rows = [finite_check((F(1, 3),) * 3), finite_check((F(2, 3), F(1, 6), F(1, 6)))]
    assert [r["same_batch_success_ratio"] for r in rows] == ["5/4", "3/2"]
    for r, weights in zip(rows, ([1, 1, 1], [4, 1, 1])):
        direct = batch_certificate(2, 4, weights)
        assert direct["local_success"] == r["local_success"]
        assert direct["best_fixed_threshold_success"] == r["best_independent_threshold_success"]
        for name in ("full_pilot", "residual_pilot"):
            assert direct["paid_" + name + "_success"] == r["rules"][name]["success"]
    # Unhashable atoms exercise equality-only access. These bounded deterministic
    # smoke tapes check accounting; distributional identities are enumerated above.
    assert sample(residual_pilot(4, Random(1)), lambda: ["head"]) == (["head"], 4)
    assert sample(race(4, Random(1)), lambda: ["head"]) == (["head"], 7)
    chosen, charged = sample(full_pilot(2, Random(1), n=4), lambda: ["head"])
    assert chosen == ["head"] and charged in (8, 10)
    return {"finite_identities": rows, "point_mass_k4": {"pilot_calls": 4, "round_robin_calls": 7},
            "model_calls": 0, "asymptotic_scaling_experiments_run": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=int, nargs="+", metavar="INT",
                        help="Exact finite certificate: power, batch length, positive integer source weights")
    args = parser.parse_args()
    if args.batch and len(args.batch) < 3:
        parser.error("--batch needs k, n and at least one weight")
    result = batch_certificate(*args.batch[:2], args.batch[2:]) if args.batch else checks()
    print(json.dumps(result, indent=2))
