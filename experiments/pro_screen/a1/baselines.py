"""Sample-only exact baselines. Each call returns one output and its full query bill."""

from typing import NamedTuple


class Trace(NamedTuple):
    label: object
    p_calls: int
    q_calls: int
    attempts: int
    blocks: int


def paired(draw_p, draw_q):
    attempts = 0
    while True:
        x, y = draw_p(), draw_q()
        attempts += 1
        if x == y:
            return Trace(x, attempts, attempts, attempts, 0)


def marked_cftp(draw_p, draw_q, rng):
    """Square collision-map CFTP on the 50:50 mixture, thinned by two marks.

    draw_p and draw_q return independent hashable labels. rng is a separate
    random.Random or NumPy Generator. No parameter depends on the input laws.
    """
    if hasattr(rng, "getrandbits"):
        def draw_source():
            return rng.getrandbits(1)
    else:
        def draw_source():
            return int(rng.integers(2))

    draw = (draw_p, draw_q)
    calls = [0, 0]
    attempts = 0
    blocks = 0
    while True:
        attempts += 1
        # 0/1 = first source; 2/3 = first two sources equal/different.
        marks = {}
        exceptions = None
        while True:
            blocks += 1
            seen = set()
            while True:
                source = draw_source()
                label = draw[source]()
                calls[source] += 1
                prior = marks.get(label)
                if prior is None:
                    marks[label] = source
                elif prior < 2:
                    marks[label] = 2 + int(prior != source)
                if label in seen:
                    break
                seen.add(label)
            winner = label
            seen.remove(winner)
            if exceptions is None:
                default = winner
                exceptions = {x: x for x in seen}
            else:
                new_default = exceptions.get(winner, default)
                next_exceptions = {}
                for x in seen:
                    value = exceptions.get(x, default)
                    if value != new_default:
                        next_exceptions[x] = value
                default, exceptions = new_default, next_exceptions
            if not exceptions:
                break
        if marks[default] == 3:
            return Trace(default, *calls, attempts, blocks)
