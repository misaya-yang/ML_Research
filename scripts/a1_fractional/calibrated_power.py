"""Instance-optimal fractional power via an independent full-label gate.

The exact integer candidate is opaque: the gate gets its label only, never its
transcript or random state. All source calls within the gate are fresh. Every
attempt redraws its own independent k-collision pilot and calibration block.
An optional constant integer multiplier changes the pilot scale, not exactness.
Cost is logical source draws. No artificial cap/restart occurs on a slow gate.
"""
from collections import Counter
from fractional_power import cftp, collision, parse_power, power_coin, sample_old


def envelope_coin_ratio(counts, n, x):
    """Integer numerator/denominator of the leave-one-out Bernoulli envelope.

    H_x=sum_i (1/n + 1[Y_i=x])/(2+max_y C_{-i,y}).
    D_i>=1+max C, hence this sum is <=1. For a unique modal label
    h the denominator drops by one exactly when Y_i=h. Thus only one
    maximum/tie scan is needed, even on extremely diffuse labels.
    """
    peak = 0
    unique = False
    mode = None
    for label, v in counts.items():
        if v > peak:
            peak, mode, unique = v, label, True
        elif v == peak:
            unique = False
    if not peak or n < 1:
        raise ValueError("expected a nonempty block")
    num = (1 + counts.get(x, 0)) * n * (peak + 1)
    den = n * (peak + 1) * (peak + 2)
    if unique:
        num += peak * (1 + n * (mode == x))
    return num, den


def calibrated_gate(oracle, rng, x, k, beta, multiplier=1):
    """Returns a binary decision for x; no other candidate information."""
    _, _, tau = collision(oracle, k)
    n = multiplier * tau
    y = oracle.draw_batch(n)
    if len(y) != n:
        raise ValueError("oracle returned a short calibration block")
    num, den = envelope_coin_ratio(Counter(y), n, x)
    if rng.randrange(den) >= num:
        return False

    def q_flip():
        # Bernoulli q=n*p_x/(1+n*p_x), using n/(1+n*p_x) raw draws in mean.
        while rng.randrange(n+1) != 0:
            if oracle.draw_one() == x:
                return True
        return False

    return power_coin(rng, beta, q_flip) and power_coin(rng, 1-beta, lambda: not q_flip())


def sample_calibrated(oracle, rng, alpha, multiplier=1):
    """Generate one eventual exact output from the normalized alpha-power."""
    k, beta = parse_power(alpha)
    if not isinstance(multiplier, int) or isinstance(multiplier, bool) or multiplier < 1:
        raise ValueError("multiplier must be a positive integer")
    if not beta:
        return cftp(oracle, k)
    if k == 1:
        return sample_old(oracle, rng, alpha)
    while True:
        x = cftp(oracle, k)
        if calibrated_gate(oracle, rng, x, k, beta, multiplier):
            return x
