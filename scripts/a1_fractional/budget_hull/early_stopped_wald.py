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


def cftp_continue(oracle, k, winner, seen):
    """Compose from the image of the first nontrivial CFTP map."""
    from fractional_power import collision
    default = winner
    exc = {x: x for x in seen if x != winner}
    while exc:
        winner, seen, _ = collision(oracle, k)
        new_default = exc.get(winner, default)
        exc = {x: exc.get(x, default) for x in seen if exc.get(x, default) != new_default}
        default = new_default
    return default


def prechecked_wald(oracle, rng, alpha, r=2):
    """Reject one-coin attempts whose independent gate misses the CFTP image."""
    from fractional_power import coin, collision
    k, beta = parse_power(alpha)
    if not beta:
        return cftp(oracle, k)
    if k == 1:
        return early_wald(oracle, rng, alpha, r)
    num, den = beta.numerator, beta.denominator
    while True:
        # Independently pre-sample the first continuation decision of power_coin.
        j1 = coin(rng, num, den)
        if j1:
            winner, seen, _ = collision(oracle, k)
            _, gate, _ = collision(oracle, r)
            rank = rng.randrange(1, r+1)
            if not any(gate.get(y, 0) >= rank for y in seen):
                continue
            x = cftp_continue(oracle, k, winner, seen)
            if gate.get(x, 0) >= rank:
                return x
        else:
            x = cftp(oracle, k)
            j = 1
            while True:
                if stop_gate(oracle, x, rng.randrange(1, r+1), r, True):
                    return x
                if j > 1 and coin(rng, num, den*j):
                    break
                j += 1


def lazy_image_wald(oracle, rng, alpha, r=2):
    """Refine the CFTP image only when a completed gate may accept."""
    from fractional_power import coin, collision
    k, beta = parse_power(alpha)
    if not beta:
        return cftp(oracle, k)
    if k == 1:
        return early_wald(oracle, rng, alpha, r)
    num, den = beta.numerator, beta.denominator
    while True:
        default, seen, _ = collision(oracle, k)
        exc = {x: x for x in seen if x != default}
        image = set(seen)
        possible_accept = set()
        j, stop = 0, False
        while True:
            if not exc:
                x = default
                if x in possible_accept:
                    return x
                while not stop:
                    if stop_gate(oracle, x, rng.randrange(1, r+1), r, True):
                        return x
                    j += 1
                    stop = coin(rng, num, den*j)
                break
            if possible_accept:
                winner, seen, _ = collision(oracle, k)
                next_default = exc.get(winner, default)
                exc = {x: exc.get(x, default) for x in seen if exc.get(x, default) != next_default}
                default = next_default
                image = {default, *exc.values()}
                possible_accept.intersection_update(image)
            elif stop:
                break
            else:
                _, gate, _ = collision(oracle, r)
                rank = rng.randrange(1, r+1)
                possible_accept = {x for x in image if gate.get(x, 0) >= rank}
                j += 1
                stop = coin(rng, num, den*j)


def interleaved_image_wald(oracle, rng, alpha, r=2):
    """Lazy CFTP and lazy stopped gate, resumed exactly where each paused."""
    from fractional_power import coin, collision
    k, beta = parse_power(alpha)
    if not beta:
        return cftp(oracle, k)
    if k == 1:
        return early_wald(oracle, rng, alpha, r)
    num, den = beta.numerator, beta.denominator
    while True:
        default, seen, _ = collision(oracle, k)
        exc = {x: x for x in seen if x != default}
        image = set(seen)
        j = 1
        while True:  # multiple gates for this single proposal
            rank = rng.randrange(1, r+1)
            gate, possible_accept = {}, set()
            closed = False
            while True:
                if possible_accept:
                    if not exc:
                        return default  # singleton and it has crossed the rank
                    winner, seen, _ = collision(oracle, k)
                    next_default = exc.get(winner, default)
                    exc = {x: exc.get(x, default) for x in seen if exc.get(x, default) != next_default}
                    default = next_default
                    image = {default, *exc.values()}
                    possible_accept.intersection_update(image)
                elif closed:
                    break
                else:
                    y = oracle.draw_one()
                    n = gate.get(y, 0) + 1
                    gate[y] = n
                    if n == rank and y in image:
                        possible_accept.add(y)
                    closed = n == r
            if coin(rng, num, den*j):
                break
            j += 1
