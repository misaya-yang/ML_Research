"""Certified p-blind first-only comparator; no final exact service."""
from __future__ import annotations

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from random import SystemRandom

M = 32
STAGES = (64, 128, 192, 256)
TABLE_SHA = "1f03b2e64a3c0ce432ce8c28d77f3bb89cdfe4c77a64b162ea2995ae4b3b92dd"


@lru_cache(maxsize=1)
def load():
    raw = Path(__file__).with_name("policy.json").read_bytes()
    if sha256(raw).hexdigest() != TABLE_SHA:
        raise ValueError("unexpected adaptive approximation policy bytes")
    fixture = json.loads(raw)
    denom = fixture["den"]
    rows = {}
    for n in STAGES:
        half = tuple(tuple(r) for r in fixture["rows"][str(n)])
        full = half + tuple(tuple(reversed(r[:-1])) + r[-1:] for r in half[-2::-1])
        if len(full) != n + 1:
            raise ValueError("invalid checkpoint width")
        for c, row in enumerate(full):
            valid = len(row) == M + 2 and sum(row) == denom and all(
                type(w) is int and w >= 0 for w in row
            )
            feasible = all(not w or b <= c and M-b <= n-c for b,w in enumerate(row[:M+1]))
            if not valid or not feasible or (n == STAGES[-1] and row[-1]):
                raise ValueError("invalid or non-marked kernel")
        rows[n] = full
    return denom, rows


def run_marked(source, label, rng=None, stats=None):
    """Return an ordered, always-available marked group by 256 rows."""
    rng = SystemRandom() if rng is None else rng
    denom, rows = load()
    marks = ([], [])
    for n in STAGES:
        for _ in range(64):
            x = source()
            b = label(x)
            if type(b) is not int or b not in (0, 1):
                raise ValueError("invalid binary source mark")
            marks[b].append(x)
        q = rng.randrange(denom)
        for b, weight in enumerate(rows[n][len(marks[1])]):
            if q < weight:
                break
            q -= weight
        if b != M + 1:
            y = marks[0][:M-b] + marks[1][:b]
            rng.shuffle(y)
            if stats is not None:
                stats.update(logical=n, physical=n, route="adaptive-first-only")
            return tuple(y)
    raise AssertionError("terminal checkpoint failed to return")
