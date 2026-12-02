"""Collision maps and their length-preserving FMMR imputation. Only label equality and IID calls."""

from collections import Counter


class LabelTape:
    """Intern labels using equality. The caller owns invalid-response handling, cost and caps."""
    def __init__(self, draw):
        self.draw = draw
        self.labels = []
        self.calls = 0

    def index(self, label):
        for i, previous in enumerate(self.labels):
            if previous == label:
                return i
        self.labels.append(label)
        return len(self.labels)-1

    def take(self):
        label = self.draw()
        self.calls += 1
        return self.index(label)


def block(tape, k, limit=None):
    seen = Counter()
    while limit is None or tape.calls < limit:
        winner = tape.take()
        seen[winner] += 1
        if seen[winner] == k:
            return winner, seen.keys() - {winner}
    return None


def append_older(outer, winner, exceptions):
    """Compose the already-built outer map after this newly read, older block."""
    if outer is None:
        return winner, {x: x for x in exceptions}
    default, old = outer
    new_default = old.get(winner, default)
    updated = {}
    for x in exceptions:
        value = old.get(x, default)
        if value != new_default:
            updated[x] = value
    return new_default, updated


def ordinary_index(tape, k):
    outer = None
    while True:
        winner, exceptions = block(tape, k)
        outer = append_older(outer, winner, exceptions)
        if not outer[1]:
            return outer[0]


def fill_index(tape, k, terminal):
    state = terminal
    outer = None
    while True:
        winner, exceptions = block(tape, k)
        previous = state if state in exceptions else winner
        forward_winner = winner if previous == state else state
        outer = append_older(outer, forward_winner, exceptions)
        state = previous
        if not outer[1]:
            assert outer[0] == terminal
            return state


def interruptible_collision(draw, k, rng=None, *, seed_method="two_pass"):
    """A live.run_one-compatible single output. Every call to draw() is on the same fresh tape.

    two_pass pays for an ordinary CFTP seed, raw for one effective sample, and
    winner for a first-collision block. None of these modes returns the seed itself.
    """
    if type(k) is not int or k < 2:
        raise ValueError("k must be an integer of at least 2")
    tape = LabelTape(draw)
    if seed_method == "two_pass":
        seed = ordinary_index(tape, k)
    elif seed_method == "raw":
        seed = tape.take()
    elif seed_method == "winner":
        seed, _ = block(tape, k)
    else:
        raise ValueError("seed_method must be two_pass, raw, or winner")
    return tape.labels[fill_index(tape, k, seed)]


def boundary_attempt(draw, k, rng):
    """Exact partial output through 2k+2 calls. A rejection ends this attempt."""
    if type(k) is not int or k < 2:
        raise ValueError("k must be an integer of at least 2")
    tape = LabelTape(draw)
    limit = 2*k+2
    outer, newest_winner = None, None
    while tape.calls < limit:
        result = block(tape, k, limit)
        if result is None:
            break
        winner, exceptions = result
        outer = append_older(outer, winner, exceptions)
        if not outer[1]:
            if exceptions and newest_winner is not None:
                # Coalescence of two nonconstant blocks inside the window forces
                # each block to have k+1 draws and a single nonwinning label.
                if newest_winner not in exceptions and not rng.getrandbits(1):
                    return False, None
            return True, tape.labels[outer[0]]
        if newest_winner is None:
            newest_winner = winner
    return False, None


def boundary_collision(draw, k, rng):
    """Repeat bounded, independently restarted attempts on the same consecutive IID stream."""
    while True:
        ok, label = boundary_attempt(draw, k, rng)
        if ok:
            return label
