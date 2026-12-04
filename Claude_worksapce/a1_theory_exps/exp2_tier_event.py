"""Distribution-preserving event simulation for a head and N equal tails.

IEEE arithmetic is used in sampling Gamma and truncated Poisson variables.
The simulated quantity is the same CFTP raw draw count, not a new algorithm
with access to the input probabilities. Only the CPU benchmark sees p.
"""
from math import expm1, log
import numpy as np
from scipy.special import gammaincinv


def truncated_prob(k, rate_time):
    # At a first-collision time of another clock, P(Pois(z)=j | j<k).
    # Scaled from the largest power for large z to avoid overflow.
    w = [1.0] * k
    if rate_time > 1:
        for j in range(k-1, 0, -1):
            w[j-1] = w[j] * j / rate_time
    else:
        for j in range(1, k):
            w[j] = w[j-1] * rate_time / j
    z = sum(w)
    return [v/z for v in w]


def tail_counts(probs, n, rng):
    # Draw tiny positive-mass categories first, not the dominant zero
    # bucket, to avoid evaluating tiny probabilities by subtraction.
    left_n, left_p = n, 1.0
    draws = seen = 0
    for j in range(len(probs)-1,0,-1):
        v = int(rng.binomial(left_n,min(1.,probs[j]/left_p))) if left_n else 0
        left_n -= v
        left_p -= probs[j]
        seen += v
        draws += j*v
    return seen, draws


def block(a, n, k, rng, tail_image=None):
    b = (1-a) / n
    head_time = rng.gamma(k) / a
    # CDF of min of n rate-b Gamma(k) variates is 1-(1-F)^n.
    u = max(rng.random(), np.finfo(float).tiny)
    tail_time = gammaincinv(k, -expm1(log(u) / n)) / b
    head_wins = head_time < tail_time
    t = min(head_time, tail_time)
    population = n if head_wins else n-1
    if tail_image is None:
        tracked = population
    else:
        # Tail winner is uniform independent of the elapsed time. Assign it
        # to the current image with probability tail_image/N.
        tracked = tail_image - (not head_wins and rng.random()*n < tail_image)
    probs = truncated_prob(k, b*t)
    tail_seen, tracked_draws = tail_counts(probs, tracked, rng)
    _, other_draws = tail_counts(probs, population-tracked, rng)
    draws = k + tracked_draws + other_draws
    if head_wins:
        return True, False, tail_seen, draws
    h = int(rng.choice(k, p=truncated_prob(k, a*t)))
    return False, h>0, tail_seen, draws+h


def cftp_cost(a, n, k, rng, cap=None):
    if k == 1:
        return 1, False
    head_wins, head_fix, tail_fixed, cost = block(a,n,k,rng)
    if cap is not None and cost > cap:
        return cap, True
    tail_image = tail_fixed + (not head_wins)
    head_image = head_wins or head_fix
    while tail_image + head_image > 1:
        head_wins, head_fix, tail_overlap, block_cost = block(a,n,k,rng,tail_image)
        cost += block_cost
        if cap is not None and cost > cap:
            return cap, True
        head_overlap = head_image and head_fix
        # Add the winner only if some prior image state was not fixed.
        move = (tail_overlap + head_overlap) < (tail_image + head_image)
        tail_image = tail_overlap + int(move and not head_wins)
        head_image = head_overlap or (move and head_wins)
    return cost, False


def sample_costs(a, n, k, reps, seed, cap=None):
    rng=np.random.default_rng(seed)
    costs=[]
    censored=0
    for _ in range(reps):
        x,c=cftp_cost(a,n,k,rng,cap)
        costs.append(x)
        censored += c
    return dict(costs=costs,censored=censored)
