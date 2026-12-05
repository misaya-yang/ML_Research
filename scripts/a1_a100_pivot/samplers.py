"""Exact & baseline black-box samplers for single-source p^k and multi-source monomials.

All samplers operate strictly via black-box draws and label equality.
Batch-aware interfaces allow measuring real GPU forward rounds and wall-clock latency
without artificial serial bottlenecks.
"""

from collections import Counter, deque
from fractions import Fraction
from functools import lru_cache
from math import comb, prod
import random


class BudgetExceeded(Exception):
    pass


class BatchOracle:
    """Wraps a GPU batch draw function `fn(n) -> list[label]` with exact accounting."""

    def __init__(self, batch_fn, default_prefetch=1, max_calls=None):
        self.batch_fn = batch_fn
        self.default_prefetch = max(1, int(default_prefetch))
        self.max_calls = max_calls
        self.buf = deque()
        self.total_calls = 0
        self.logical_draws = 0
        self.gpu_rounds = 0

    def draw_batch(self, n):
        """Draw exactly `n` fresh labels directly in one GPU call (no buffer reuse)."""
        if n <= 0:
            return []
        if self.max_calls is not None and self.total_calls + n > self.max_calls:
            raise BudgetExceeded()
        out = self.batch_fn(n)
        if len(out) != n:
            raise RuntimeError(f"Expected {n} draws, got {len(out)}")
        self.total_calls += n
        self.logical_draws += n
        self.gpu_rounds += 1
        return out

    def draw_one(self):
        """Draw one sequential label, refilling from GPU in chunks of `default_prefetch`."""
        if not self.buf:
            chunk = self.default_prefetch
            if self.max_calls is not None:
                rem = self.max_calls - self.total_calls
                if rem <= 0:
                    raise BudgetExceeded()
                chunk = min(chunk, rem)
            out = self.batch_fn(chunk)
            if len(out) != chunk:
                raise RuntimeError(f"Expected {chunk} draws, got {len(out)}")
            self.total_calls += chunk
            self.gpu_rounds += 1
            self.buf.extend(out)
        self.logical_draws += 1
        return self.buf.popleft()


# ---------------------------------------------------------------------------
# Exact integer helpers for leave-out monomial sampling
# ---------------------------------------------------------------------------

def _weight(counts_vec, powers):
    return prod(comb(c, a) for c, a in zip(counts_vec, powers))


def _reinsertion(counts_vec, powers):
    return prod(comb(c + a, a) for c, a in zip(counts_vec, powers)) - _weight(counts_vec, powers)


def leaveout_trial_single(counts_dict, k, rng):
    """One exact leave-out batch trial for single-source p^k using exact integer arithmetic."""
    weights = {}
    total_c = 0
    for lbl, c in counts_dict.items():
        if c >= k:
            w = comb(c, k)
            weights[lbl] = w
            total_c += w
    if total_c == 0:
        return False, None

    # Sample candidate label proportionally to comb(c, k)
    rank = rng.randrange(total_c)
    chosen = None
    for lbl, w in weights.items():
        rank -= w
        if rank < 0:
            chosen = lbl
            break

    # Residual counts after removing one witness of size k from `chosen`
    chosen_res = counts_dict[chosen] - k
    # For single-source p^k, reinsertion delta g_k(c) = comb(c+k, k) - comb(c, k) is
    # monotonically increasing in c, so the max residual count maximizes g_k!
    max_res = chosen_res
    for lbl, c in counts_dict.items():
        if lbl != chosen and c > max_res:
            max_res = c

    shift = comb(chosen_res + k, k) - comb(chosen_res, k)
    largest = max(1, comb(max_res + k, k) - comb(max_res, k))
    denom = total_c + (largest - shift)
    return rng.randrange(denom) < total_c, chosen


def leaveout_trial_monomial(counts_list, powers, rng):
    """Exact multi-source integer monomial leave-out trial (arbitrary powers >= 1)."""
    # Only labels present in ALL sources with count >= power can have positive weight,
    # while ALL seen labels in ANY source contribute to max reinsertion sensitivity!
    all_labels = set()
    for row in counts_list:
        all_labels.update(row.keys())
    vectors = {lbl: tuple(row.get(lbl, 0) for row in counts_list) for lbl in all_labels}

    weights = {}
    total_c = 0
    for lbl, vec in vectors.items():
        if all(c >= a for c, a in zip(vec, powers)):
            w = _weight(vec, powers)
            weights[lbl] = w
            total_c += w
    if total_c == 0:
        return False, None

    rank = rng.randrange(total_c)
    chosen = None
    for lbl, w in weights.items():
        rank -= w
        if rank < 0:
            chosen = lbl
            break

    res_chosen = tuple(c - a for c, a in zip(vectors[chosen], powers))
    vectors[chosen] = res_chosen
    shift = _reinsertion(res_chosen, powers)
    largest = 1
    for vec in vectors.values():
        r = _reinsertion(vec, powers)
        if r > largest:
            largest = r
    denom = total_c + (largest - shift)
    return rng.randrange(denom) < total_c, chosen


# ---------------------------------------------------------------------------
# Single-source p^k samplers
# ---------------------------------------------------------------------------

def sample_calm_naive_exact(oracle: BatchOracle, k: int, rng: random.Random):
    """CALM Section 5.1 exact rejection (early stopping on first mismatch)."""
    while True:
        first = oracle.draw_one()
        ok = True
        for _ in range(k - 1):
            if oracle.draw_one() != first:
                ok = False
                break
        if ok:
            return first


def sample_calm_official_approx(oracle: BatchOracle, k: int, rng: random.Random, num_samples: int = 200):
    """Faithful reproduction of CALM official modeling_calm.py temperature_sampling (BIASED)."""
    draws = oracle.draw_batch(num_samples)
    counts = Counter(draws)
    for n in range(k, 0, -1):
        cands = [(lbl, comb(c, n)) for lbl, c in counts.items() if c >= n]
        if cands:
            total = sum(w for _, w in cands)
            rank = rng.randrange(total)
            for lbl, w in cands:
                rank -= w
                if rank < 0:
                    return lbl
    return draws[0]


def sample_cftp_collision(oracle: BatchOracle, k: int, rng: random.Random):
    """ICLR'27 Collision-map CFTP for exact p^k."""
    exceptions = None
    default = None
    while True:
        seen = Counter()
        while True:
            w = oracle.draw_one()
            seen[w] += 1
            if seen[w] == k:
                break
        if exceptions is None:
            default = w
            exceptions = {x: x for x in seen if x != w}
        else:
            prev = default
            default = exceptions.get(w, prev)
            exceptions = {
                x: exceptions.get(x, prev)
                for x in seen
                if x != w and exceptions.get(x, prev) != default
            }
        if not exceptions:
            return default


def sample_recursive_power(oracle: BatchOracle, k: int, rng: random.Random):
    """Balanced binary recursive agreement for exact p^k."""
    if k == 1:
        return oracle.draw_one()
    left_k = k // 2
    right_k = k - left_k
    while True:
        a = sample_recursive_power(oracle, left_k, rng)
        b = sample_recursive_power(oracle, right_k, rng)
        if a == b:
            return a


def sample_leaveout_dyadic(oracle: BatchOracle, k: int, rng: random.Random, start_mult: int = 1):
    """Our exact dyadic leave-out batch sampler (batched GPU forwards per doubling)."""
    mult = start_mult
    while True:
        draws = oracle.draw_batch(k * mult)
        counts = Counter(draws)
        ok, lbl = leaveout_trial_single(counts, k, rng)
        if ok:
            return lbl
        mult *= 2


# Exact progressive prefix helper (fast cached integer-ratio computation)
@lru_cache(maxsize=65536)
def _single_old_weight(res_counts_sorted, k):
    """1 / D(r) as exact Fraction for sorted tuple of nonzero residual counts."""
    if not res_counts_sorted:
        return Fraction(1, 1)
    max_r = res_counts_sorted[-1]
    base_c = sum(comb(c, k) for c in res_counts_sorted if c >= k)
    denom = base_c + (comb(max_r + k, k) - comb(max_r, k))
    return Fraction(1, denom)


def _lifted_old_weight(res_counts_sorted, n, k):
    """Exact inherited per-witness coefficient from prefix n-1."""
    total = Fraction(0, 1)
    freq = Counter(res_counts_sorted)
    for cnt, copies in freq.items():
        lst = list(res_counts_sorted)
        lst.remove(cnt)
        if cnt > 1:
            lst.append(cnt - 1)
            lst.sort()
        total += copies * cnt * _single_old_weight(tuple(lst), k)
    return total / n


def _prefix_next_masses(counts_list, k):
    n = sum(counts_list)
    desired = []
    before = []
    for i, c in enumerate(counts_list):
        if c < k:
            desired.append(Fraction(0, 1))
            before.append(Fraction(0, 1))
            continue
        res = []
        for j, v in enumerate(counts_list):
            rv = v - k if j == i else v
            if rv > 0:
                res.append(rv)
        res.sort()
        res_t = tuple(res)
        w = comb(c, k)
        desired.append(w * _single_old_weight(res_t, k))
        if n > k:
            before.append(w * _lifted_old_weight(res_t, n, k))
        else:
            before.append(Fraction(0, 1))
    avail = Fraction(1, 1) - sum(before)
    if avail <= 0:
        return None
    return [(d - b) / avail for d, b in zip(desired, before)]


def _draw_exact_fraction_index(probs, rng):
    """Unbiased exact integer sampling from a list of Fractions summing to <= 1."""
    if not any(probs):
        return None
    lcm_den = 1
    from math import gcd
    for p in probs:
        if p > 0:
            lcm_den = lcm_den * p.denominator // gcd(lcm_den, p.denominator)
    ticket = rng.randrange(lcm_den)
    acc = 0
    for i, p in enumerate(probs):
        if p > 0:
            acc += p.numerator * (lcm_den // p.denominator)
            if ticket < acc:
                return i
    return None


def sample_leaveout_prefix_dyadic(oracle: BatchOracle, k: int, rng: random.Random, max_prefix_cap: int = 32):
    """Exact progressive prefix leave-out with dyadic outer restarts.

    For block sizes <= max_prefix_cap, checks every prefix (achieving optimal deadline
    delivery for n < 3k); for larger dyadic stages switches cleanly to full batch
    leave-out so CPU combinatorics stays O(1) microseconds.
    """
    limit = k
    while True:
        if limit <= max_prefix_cap:
            labels = []
            counts = []
            for n in range(1, limit + 1):
                lbl = oracle.draw_one()
                try:
                    idx = labels.index(lbl)
                    counts[idx] += 1
                except ValueError:
                    labels.append(lbl)
                    counts.append(1)
                if n < k:
                    if limit == k and len(labels) > 1:
                        break
                    continue
                # Fast skip if no label reached k yet
                if max(counts) < k:
                    continue
                masses = _prefix_next_masses(counts, k)
                if masses is None:
                    raise AssertionError("Terminal prefix cannot survive")
                chosen = _draw_exact_fraction_index(masses, rng)
                if chosen is not None:
                    return labels[chosen]
        else:
            draws = oracle.draw_batch(limit)
            ok, lbl = leaveout_trial_single(Counter(draws), k, rng)
            if ok:
                return lbl
        limit *= 2


# ---------------------------------------------------------------------------
# Multi-source monomial prod_j p_j^{alpha_j} samplers
# ---------------------------------------------------------------------------

def sample_monomial_naive_exact(oracles, powers, rng: random.Random):
    """Naive early-stopping exact rejection across multiple sources."""
    while True:
        first = oracles[0].draw_one()
        ok = True
        for s_idx, (orc, a) in enumerate(zip(oracles, powers)):
            needed = a - 1 if s_idx == 0 else a
            for _ in range(needed):
                if orc.draw_one() != first:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return first


def sample_monomial_recursive(oracles, powers, rng: random.Random):
    """Balanced recursive agreement tree across multiple sources."""
    # Expand (source_idx) list of length d = sum(powers)
    leaves = []
    for j, a in enumerate(powers):
        leaves.extend([j] * a)

    def rec(sub):
        if len(sub) == 1:
            return oracles[sub[0]].draw_one()
        mid = len(sub) // 2
        while True:
            a = rec(sub[:mid])
            b = rec(sub[mid:])
            if a == b:
                return a

    return rec(leaves)


def sample_monomial_leaveout_dyadic(oracles, powers, rng: random.Random, start_mult: int = 1):
    """Our exact proportional leave-out batch sampler for arbitrary integer monomials."""
    mult = start_mult
    while True:
        counts_list = []
        for orc, a in zip(oracles, powers):
            draws = orc.draw_batch(a * mult)
            counts_list.append(Counter(draws))
        ok, lbl = leaveout_trial_monomial(counts_list, powers, rng)
        if ok:
            return lbl
        mult *= 2
