"""Ordered simple joint half-power gate (alpha=3/2); native, label-only.

Runner hook: simple_prefix(oracle, rng, M, L=1.0, B=1024).  B is *passed*
tickets per wave, not attempted proposals or a multiple of M.  Both the
ordinary CALM word Oracle and FastFIFO(oracle, Stop) are supported; draw_one
is the only source of words and tick is the existing wall-clock guard.  The
Oracle alone bills physical, invalid, or prefetched rows. A cutoff propagates
and invalidates the entire group (deadline-conditioned labels need not be IID).

Like the other native arms, auxiliary uniforms and exponential times use a
finite-precision PRNG. Mathematical exactness is for ideal auxiliaries.
"""
from heapq import heappop, heappush
from math import isfinite
from operator import index

# Dev-locked preset: alpha=1.5, L=1, B=1024, M=32 on the holdout.
FROZEN_L = 1.0
FROZEN_B = 1024


def _prepare(draw, rng, B, L):
    # Independent raw match for type I; every failure and unused suffix paid.
    # min of two uniforms has density 2(1-u), so its square gives the
    # short-clock law g(t) proportional to t^(-1/2)-L^(-1/2).
    emit = []
    rand = rng.random
    type_one = L / (1.0 + L)
    while len(emit) < B:
        x = draw()
        a = rand() < type_one
        if a:
            if draw() != x:
                continue
            u = min(1.0 - rand(), 1.0 - rand())
            h = L * u * u
        else:
            u = 1.0 - rand()
            h = L / (u * u)
        emit.append((x, a, h))
    return emit


def _ordered_wave(draw, tick, jobs, need, gap):
    """Return available chronological successes, capped at need.

    One rate-one marked Poisson process; the active head of each label's
    FIFO listens only for that label. The stream uses a paid mark only when
    its event actually occurs before this stopping prefix. A virtual clock
    expiry consumes no word. Same-time boundaries resolve expiry before hit.
    """
    if need <= 0:
        raise ValueError("need must be positive")
    b = len(jobs)
    if not b:
        return []
    active = {}
    nxt = [-1] * b
    for j in range(b - 1, -1, -1):
        word = jobs[j][0]
        nxt[j] = active.get(word, -1)
        active[word] = j
    # Heap keys never compare labels. Slots are unique.
    heap = []
    for j in active.values():
        heappush(heap, (jobs[j][2], j))
    state = bytearray(b)  # 0 unresolved, 1 failure, 2 success
    frontier = 0
    out = []
    n_closed = 0
    next_event = gap()
    while heap:
        expiry, j = heap[0]
        if state[j]:
            heappop(heap)
            continue
        if expiry <= next_event:
            heappop(heap)
            now = expiry
            hit = False
            word = jobs[j][0]
        else:
            now = next_event
            word = draw()  # even misses are physically paid
            next_event += gap()
            j = active.get(word, -1)
            if j < 0:
                continue
            hit = True
        a = jobs[j][1]
        state[j] = 2 if hit != a else 1
        n_closed += 1
        if not (n_closed & 63):
            tick()  # a long sequence of private timer-expiries can buy no raw word
        while frontier < b and state[frontier]:
            if state[frontier] == 2:
                out.append(jobs[frontier][0])
                if len(out) == need:
                    tick()
                    return out
            frontier += 1
        k = nxt[j]
        if k < 0:
            del active[word]
        else:
            active[word] = k
            heappush(heap, (now + jobs[k][2], k))
    tick()
    return out


def simple_prefix(oracle, rng, M, L=FROZEN_L, B=FROZEN_B):
    """Deliver exactly M labels in candidate order, or raise Oracle's Stop.

    No label probabilities, golds, counts, state-conditioned accelerators,
    peek-ahead, or uncharged proposal draws are available to this method.
    """
    M, B = index(M), index(B)
    if M < 1 or B < 1 or not isfinite(L) or L <= 0:
        raise ValueError("require M,B positive integers and L finite positive")
    draw, tick = oracle.draw_one, oracle.tick
    gap = lambda: rng.expovariate(1.0)
    out = []
    while len(out) < M:
        tick()
        jobs = _prepare(draw, rng, B, L)
        tick()  # timer bookkeeping and cutoff are not free wall time
        out.extend(_ordered_wave(draw, tick, jobs, M - len(out), gap))
    tick()
    return out
