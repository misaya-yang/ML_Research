"""Sample-only escort distributions. Standard library; exact rational coin decisions."""
from collections import Counter
from fractions import Fraction
from math import prod


def coin(rng, num, den):
    return rng.randrange(den) < num


def weighted(rng, weights):
    rank = rng.randrange(sum(weights.values()))
    for x, w in weights.items():
        rank -= w
        if rank < 0:
            return x
    raise AssertionError("empty weighted draw")


def power_coin(rng, a, flip):
    """Exact flip P(success)=q**a for rational 0<a<1, flip has probability q."""
    j = 1
    while True:
        if flip():
            return True
        if coin(rng, a.numerator, a.denominator * j):
            return False
        j += 1


def collision(oracle, k):
    counts = Counter()
    n = 0
    while True:
        x = oracle.draw_one()
        n += 1
        counts[x] += 1
        if counts[x] == k:
            return x, counts, n


def cftp(oracle, k):
    if k == 1:
        return oracle.draw_one()
    winner, seen, _ = collision(oracle, k)
    default = winner
    exc = {x: x for x in seen if x != winner}
    while exc:
        winner, seen, _ = collision(oracle, k)
        new_default = exc.get(winner, default)
        exc = {x: exc.get(x, default) for x in seen if exc.get(x, default) != new_default}
        default = new_default
    return default


def parse_power(alpha):
    if isinstance(alpha, float):
        raise TypeError("Supply a string like '2.75' or a Fraction, not float")
    a = Fraction(alpha)
    if a <= 1:
        raise ValueError("This handoff implements alpha > 1")
    k = a.numerator // a.denominator
    return k, a-k


def sample_old(oracle, rng, alpha):
    k, beta = parse_power(alpha)
    if not beta:
        return cftp(oracle, k)
    while True:
        x = cftp(oracle, k)
        if power_coin(rng, beta, lambda: oracle.draw_one() == x):
            return x


def sample_reject(oracle, rng, alpha):
    k, beta = parse_power(alpha)
    while True:
        x = oracle.draw_one()
        if not all(oracle.draw_one() == x for _ in range(k-1)):
            continue
        if not beta or power_coin(rng, beta, lambda: oracle.draw_one() == x):
            return x


def proposal(oracle, rng, k, n):
    """Return (accepted, label), label may be None. All k+1 blocks are fresh."""
    blocks = [list(oracle.draw_batch(n)) for _ in range(k+1)]
    if any(len(b) != n for b in blocks):
        raise ValueError("draw_batch returned the wrong number of draws")
    counts = [Counter(b) for b in blocks]
    common = set(counts[0])
    for c in counts[1:k]:
        common.intersection_update(c)
    if not common:
        return False, None
    weights = {x: prod(c[x] for c in counts[:k]) * (1 + counts[k][x])
               for x in counts[0] if x in common}
    W = sum(weights.values())
    x = weighted(rng, weights)
    z = rng.choice(blocks[k]) if rng.randrange(1+counts[k][x]) == 0 else x
    for c in counts[:k]:
        c[x] -= 1
    counts[k][z] -= 1
    labels = set().union(*counts)
    # Two virtual unused labels cover equal and distinct unseen refill labels.
    labels.update((object(), object()))
    rows = []
    base = 0
    for u in labels:
        a = prod(c[u] for c in counts[:k])
        b = prod(c[u]+1 for c in counts[:k])
        l = 1+counts[k][u]
        base += a*l
        rows.append((a,b,l))
    best = second = -1
    best_idx = -1
    for i, (a, _, _) in enumerate(rows):
        if a > best:
            best, second, best_idx = a, best, i
        elif a > second:
            second = a
    gain = max(max(b*(l+1)-a*l,
                   (b-a)*l + (second if i == best_idx else best))
               for i,(a,b,l) in enumerate(rows))
    D = base+gain
    assert 0 < W <= D
    return coin(rng, W, D), x


def sample_new(oracle, rng, alpha, multiplier=4):
    k, beta = parse_power(alpha)
    if not beta:
        # Integer control, not a claim of an improved integer algorithm.
        return cftp(oracle, k)
    if k == 1:
        return sample_reject(oracle, rng, alpha)
    if not isinstance(multiplier, int) or multiplier < 1:
        raise ValueError("multiplier must be a positive integer")
    _, _, pilot = collision(oracle, k)
    n = multiplier*pilot
    # Scale fixed for this full output; changing it by a predeclared
    # independent rule is allowed, conditioning on completion is not.
    while True:
        ok, x = proposal(oracle, rng, k, n)
        if not ok:
            continue
        def flip_q():
            while True:
                if rng.randrange(2):
                    if oracle.draw_one() == x:
                        return True
                elif rng.randrange(n) == 0:
                    return False
        if power_coin(rng, beta, flip_q) and power_coin(rng, 1-beta, lambda: not flip_q()):
            return x
