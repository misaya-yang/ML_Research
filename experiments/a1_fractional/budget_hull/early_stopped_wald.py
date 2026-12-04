"""Exact Wald gate, short-circuit at the first decisive success."""
from fractional_power import cftp, parse_power, power_coin


def stop_gate(oracle, x, rank, r=2, early=True):
    """Coin event: x's rank-th hit occurs no later than the first r-collision."""
    counts = {}
    xhits = 0
    while True:
        y = oracle.draw_one()
        if y == x:
            xhits += 1
            if early and xhits == rank:
                return True
        count = counts.get(y, 0) + 1
        if count == r:
            return xhits >= rank
        counts[y] = count


def _sample(oracle, rng, alpha, r, early):
    k, beta = parse_power(alpha)
    if not beta:
        return cftp(oracle, k)
    while True:
        x = cftp(oracle, k)
        if power_coin(rng, beta, lambda: stop_gate(oracle, x, rng.randrange(1, r + 1), r, early)):
            return x


def early_wald(oracle, rng, alpha, r=2):
    return _sample(oracle, rng, alpha, r, True)


def full_wald(oracle, rng, alpha, r=2):
    """Same law as original Wald, but draws the independent rank up front."""
    return _sample(oracle, rng, alpha, r, False)
