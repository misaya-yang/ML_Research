"""Audit reference for EXACT_JOINT_ONE_LOG_MAIN_THEOREM (a62f888).

Only the callback's labels are visible, with stable Python equality/hash. No
probability, support, calibration scale, analysis quantile, or probability-aware
simulation enters the sampler. A "draw" is one callback, including discarded
pilots, all nested retries, and all intervening marked rows.

The mathematical construction uses independent ideal random variates. This
implementation uses IEEE doubles and seeded pseudorandomness, including gamma
inversion and binomial/Poisson clock increments. It is not a certified
exact-real implementation or evidence about GPU time or asymptotic constants.
Explicit audit caps abandon the *whole* group, not the slowest output or a row.
Completed results of capped runs must not be described as conditionally exact.
"""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass
import math
import operator
from random import Random

import numpy as np
from scipy.special import gammainccinv

__all__ = ["sample_group", "AuditLimits", "AuditResult"]


@dataclass(frozen=True)
class AuditLimits:
    max_draws: int = 100_000
    max_rows: int = 1024
    max_log_width: float = 600.
    max_zero_block: int = 10_000_000

    def __post_init__(self):
        for value in (self.max_draws, self.max_rows, self.max_zero_block):
            if type(value) is not int or value < 1:
                raise ValueError("integer audit caps must be positive")
        if not math.isfinite(self.max_log_width) or not 0 < self.max_log_width <= 650.:
            raise ValueError("max_log_width must be in (0,650] for double gamma tails")


@dataclass(frozen=True)
class CycleAudit:
    collision_t: int
    wald_attempts: int
    b: float
    width_power: int
    virtual_width: int
    singletons: int
    packet_successes: int
    touched_factories: int
    mask_checkpoints: int


@dataclass(frozen=True)
class AuditResult:
    outputs: tuple | None
    raw: int
    stages: dict
    cycles: tuple
    termination: str
    single_wald_attempts: int | None = None


class _AuditAbort(Exception):
    pass


class _Bill:
    def __init__(self, draw, limits):
        self.callback = draw
        self.limits = limits
        self.raw = 0
        self.stages = Counter()

    def draw(self, stage):
        if self.raw >= self.limits.max_draws:
            raise _AuditAbort("raw_cap")
        label = self.callback()
        self.raw += 1
        self.stages[stage] += 1
        return label


def _open_uniform(rng):
    u = rng.random()
    while u == 0.:
        u = rng.random()
    return u


def _k_collision(bill, k, stage):
    c = Counter()
    t = 0
    while True:
        x = bill.draw(stage)
        t += 1
        c[x] += 1
        if c[x] == k:
            return t, c


def _fall(n, k):
    return math.prod(range(n-k+1, n+1)) if n >= k else 0


def _integer_candidate(bill, rng, k):
    """Fresh calibrated proposals. W(residue + insertions) is maximized
    by placing all k into a cell with the greatest residual count; increments
    of the per-cell falling factorial are nondecreasing on integer counts.
    A label chosen with weights (counts)_k is a uniform ordered k-tuple label.
    The W/D correction removes that selection's W denominator.
    """
    if k == 1:
        return bill.draw("wald_integer_batch")
    while True:
        m, _ = _k_collision(bill, k, "wald_integer_collision")
        c = Counter(bill.draw("wald_integer_batch") for _ in range(m))
        w = sum(_fall(v, k) for v in c.values())
        if not w:
            continue
        index = rng.randrange(w)
        for label, n in c.items():
            index -= _fall(n, k)
            if index < 0:
                break
        c[label] -= k
        hi = max(c.values())
        d = sum(_fall(v, k) for v in c.values()) + _fall(hi+k, k) - _fall(hi, k)
        if d < w:
            raise AssertionError("invalid exact leave-out ceiling")
        if rng.randrange(d) < w:
            return label


def _wald(bill, rng, k, beta):
    attempts = 0
    while True:
        attempts += 1
        x = _integer_candidate(bill, rng, k)
        failures = 0
        while True:
            if k == 1:
                hit = bill.draw("wald_power_coin") == x
            else:
                _, c = _k_collision(bill, k, "wald_power_coin")
                hit = rng.randrange(k) < c[x]
            if hit:
                return x, attempts
            failures += 1
            if rng.random() < beta/failures:
                break


def _scale(t, attempts, alpha, m, limits):
    terms = [2., 4.*alpha, alpha/min(1.,alpha-1.)]
    if alpha > 2.:
        terms.append((alpha-1.)/min(1.,alpha-2.))
    # Strict proof slack, including the optional U_N all-label no-alias
    # illustration (J>4 alpha). No exogenous support/width is used.
    power = math.ceil(max(terms))+2
    base = (m+2)*t*attempts
    try:
        log_width = power*math.log(base)
    except OverflowError as e:
        raise _AuditAbort("virtual_width_precision_cap") from e
    if not math.isfinite(log_width) or log_width > limits.max_log_width:
        raise _AuditAbort("virtual_width_precision_cap")
    b = math.exp(-math.log(t)-math.log(attempts)/alpha)
    if not 0. < b <= 1.:
        raise _AuditAbort("scale_precision")
    return b, power, base**power, log_width


class _Hash:
    """Lazy uniform independent hash: no order or string conversion of labels."""
    def __init__(self, width, rng):
        self.width, self.rng, self.mapping = width, rng, {}

    def __call__(self, label):
        try:
            return self.mapping[label]
        except KeyError:
            j = self.rng.randrange(self.width)
            self.mapping[label] = j
            return j


def _log_survival(beta, already, n):
    """log Pr(K>already+n | K>already) for the Sibuya budget K."""
    if n <= 32:
        return math.fsum(math.log1p(-beta/i) for i in range(already+1, already+n+1))
    lo, hi = already+1., already+n+1.
    return (math.lgamma(hi-beta)-math.lgamma(hi)) - (math.lgamma(lo-beta)-math.lgamma(lo))


class _Bits:
    """One bucket's FIFO of M logistic factories on its Bernoulli race bits."""
    def __init__(self, k, beta, m, rng):
        self.k, self.beta, self.m, self.rng = k, beta, m, rng
        self.finished, self.side, self.left, self.fails = 0, -1, 0, 0
        self.ones = []

    def _reset(self):
        self.side, self.left, self.fails = -1, 0, 0

    def _success(self, side):
        if side == 1:
            self.ones.append(self.finished)
        self.finished += 1
        self._reset()

    def one(self):
        if self.finished == self.m:
            return
        if self.side == -1:
            self.side, self.left = 1, self.k-1
        elif self.left:
            if self.side == 1:
                self.left -= 1
            else:
                self._reset()
        elif self.side == 1:
            self._success(1)
        else:
            self.fails += 1
            if self.rng.random() < self.beta/self.fails:
                self._reset()

    def zeros(self, n):
        if not n or self.finished == self.m:
            return
        if self.side == 1:
            # First reject the pending attempt (if it does reject). Bulk zero
            # blocks have no observed side-1 successes; sample the exact
            # conditional survival law under fresh private coins at each block.
            if self.left:
                n -= 1
            else:
                log_u = math.log(_open_uniform(self.rng))
                if log_u < _log_survival(self.beta, self.fails, n):
                    self.fails += n
                    return
                lo, hi = 1, n
                while lo < hi:
                    mid = (lo+hi)//2
                    if log_u >= _log_survival(self.beta, self.fails, mid):
                        hi = mid
                    else:
                        lo = mid+1
                n -= lo
            self._reset()
        if self.side == 0:
            wants = self.left+1
            if n < wants:
                self.left -= n
                return
            n -= wants
            self._success(0)
        if self.finished == self.m:
            return
        whole, rem = divmod(n, self.k+1)
        self.finished = min(self.m, self.finished+whole)
        if rem and self.finished < self.m:
            self.side, self.left = 0, self.k-rem


@dataclass
class _ZeroProgress:
    endpoint: float
    last: float = 0.
    seen_pre_endpoint: int = 0


class _ConditionalZeros:
    """Condition on the max of K IID private all-zero completion endpoints.

    Completing M pure zero bits takes (k+1)M independent Exp(b) waits.
    Draw their maximum via the gamma survival inverse and sample its argmax
    uniformly. For a touched nonmax bucket, sample a gamma endpoint
    truncated below that max. Before the endpoint (conditionally), zero
    arrival positions are uniform, so advance by exact binomial counts;
    at the endpoint include its one mark, then use Poisson increments.
    No array, private clock table, or iteration of size K is created.
    """
    def __init__(self, length, b, width, log_width, aux, cap):
        self.length, self.b, self.aux, self.cap = length, b, aux, cap
        self.count_rng = np.random.default_rng(aux.getrandbits(128))
        self.max_tail = -math.expm1(math.log(_open_uniform(aux))*math.exp(-log_width))
        self.star = self._invert(self.max_tail)
        self.winner = aux.randrange(width)
        self.states = {}

    def _invert(self, survival):
        if not 0. < survival < 1.:
            raise _AuditAbort("gamma_endpoint_precision")
        t = float(gammainccinv(self.length, survival))/self.b
        if not math.isfinite(t) or not t > 0.:
            raise _AuditAbort("gamma_endpoint_precision")
        return t

    def count(self, bucket, t):
        state = self.states.get(bucket)
        if state is None:
            if bucket == self.winner:
                s = self.star
            else:
                u = _open_uniform(self.aux)
                s = self._invert((1.-u)+u*self.max_tail)
                if s > self.star:
                    raise _AuditAbort("gamma_order_precision")
            state = self.states[bucket] = _ZeroProgress(s)
        s, last, seen = state.endpoint, state.last, state.seen_pre_endpoint
        if t < last:
            raise AssertionError("nonmonotone conditional calendar")
        n, d = 0, 0
        if last < s:
            left = self.length-1-seen
            if t < s:
                d = int(self.count_rng.binomial(left, (t-last)/(s-last)))
                n = d
            else:
                n, d = left+1, left
        lam = self.b*(t-max(last,s))
        if lam > self.cap:
            raise _AuditAbort("zero_block_precision_cap")
        if lam > 0.:
            n += int(self.count_rng.poisson(lam))
        if n > self.cap:
            raise _AuditAbort("zero_block_precision_cap")
        state.last, state.seen_pre_endpoint = t, seen+d
        return n


def _arrival_after(t, rng):
    nxt = t-math.log1p(-_open_uniform(rng))
    if not math.isfinite(nxt) or nxt <= t:
        raise _AuditAbort("arrival_clock_precision")
    return nxt


def _mask(bill, hashed, k, beta, m, zeros, clock, factory_rng):
    """One physical mark stream: expose a label only within the next window.

    Through S* only touched buckets need clocks; untouched buckets are then
    already all-zero. After S*, double the checkpoint only while some touched
    bucket is unfinished. Some marks are paid after the literal last factory
    transition; this is a faithful ≤2 max(T,S*) stopping schedule, not free
    clock work. Keep positive bits at row indices, never append by finish time.
    """
    star = zeros.star
    checkpoint = star
    when = _arrival_after(0., clock)
    states, active = {}, {}
    checkpoints = 0
    while True:
        while when <= checkpoint:
            j = hashed(bill.draw("phase1_marks"))
            f = active.get(j)
            if f is None and j not in states and when <= star:
                f = states[j] = active[j] = _Bits(k,beta,m,Random(factory_rng.getrandbits(128)))
            if f is not None:
                f.zeros(zeros.count(j,when))
                f.one()
                if f.finished == m:
                    del active[j]
            when = _arrival_after(when,clock)
        for j, f in tuple(active.items()):
            f.zeros(zeros.count(j,checkpoint))
            if f.finished == m:
                del active[j]
        checkpoints += 1
        if not active:
            break
        checkpoint *= 2.
        if not math.isfinite(checkpoint):
            raise _AuditAbort("checkpoint_clock_precision")
    singleton = {}
    duplicate = set()
    for j,f in states.items():
        for row in f.ones:
            if row in singleton:
                duplicate.add(row)
            else:
                singleton[row] = j
    return [(r,j) for r,j in sorted(singleton.items()) if r not in duplicate], len(states), checkpoints


@dataclass
class _Ticket:
    row: int
    started: bool = False
    candidate: object = None
    left: int = 0
    failures: int = 0


def _verify(bill, hashed, rows, k, beta, rng):
    """Fresh shared tape with one test per row. Only marks advance jobs,
    so their timestamps need not be generated in this phase.
    """
    active = {}
    out = {}
    for row,j in rows:
        active.setdefault(j,deque()).append(_Ticket(row))
    while active:
        x = bill.draw("phase2_marks")
        j = hashed(x)
        if j not in active:
            continue
        fifo = active[j]
        f = fifo[0]
        if not f.started:
            f.started, f.candidate, f.left = True, x, k-1
            continue
        match = x == f.candidate
        if f.left:
            if match:
                f.left -= 1
                continue
        elif match:
            out[f.row] = f.candidate
        else:
            f.failures += 1
            if rng.random() >= beta/f.failures:
                continue
        fifo.popleft()  # a failed row is discarded, not retried in this bucket
        if not fifo:
            del active[j]
    return tuple(out[i] for i in sorted(out))


def sample_group(draw, alpha, m, rng=None, *, limits=None):
    """Run the unmodified whole-cycle policy until full return or a censor.

    Pass a no-argument IID callback and fixed noninteger alpha>1, M≥1.
    RNG is a private random.Random-compatible stream, independent of draw.
    A real source can be infinite; resource/cap errors return outputs=None.
    External callback exceptions (source failures) propagate rather than
    being misclassified as a legitimate probabilistic abstention.
    """
    alpha, m = float(alpha), operator.index(m)
    if not math.isfinite(alpha) or alpha <= 1. or alpha.is_integer() or m < 1:
        raise ValueError("require a representable noninteger alpha>1 and M>=1")
    r = rng if rng is not None else Random()
    budget = limits if limits is not None else AuditLimits()
    bill = _Bill(draw,budget)
    k, out, cycles = math.floor(alpha), [], []
    beta = alpha-k
    one_attempts = None
    try:
        if m > budget.max_rows:
            raise _AuditAbort("rows_cap")
        if m == 1:
            x, one_attempts = _wald(bill,Random(r.getrandbits(128)),k,beta)
            out.append(x)
        while len(out) < m:
            # The pilot and all integer retries/power coins use disjoint
            # callback calls, including one discarded first observation for k=1.
            t, _ = _k_collision(bill,k,"cycle_collision")
            x, a = _wald(bill,Random(r.getrandbits(128)),k,beta)
            b, power, width, log_width = _scale(t,a,alpha,m,budget)
            hashed, zero_aux, clock, factory_aux, verifier = (
                Random(r.getrandbits(128)) for _ in range(5)
            )
            hashed = _Hash(width,hashed)
            zeros = _ConditionalZeros((k+1)*m,b,width,log_width,zero_aux,budget.max_zero_block)
            rows,touched,n_check = _mask(bill,hashed,k,beta,m,zeros,clock,factory_aux)
            chosen = _verify(bill,hashed,rows,k,beta,verifier)
            cycles.append(CycleAudit(t,a,b,power,width,len(rows),len(chosen),touched,n_check))
            # Even a last epoch completes (and pays) all M rows; truncate only
            # by output position after the full independent packet.
            out.append(x)
            out.extend(chosen)
    except _AuditAbort as e:
        return AuditResult(None,bill.raw,dict(bill.stages),tuple(cycles),str(e),one_attempts)
    return AuditResult(tuple(out[:m]),bill.raw,dict(bill.stages),tuple(cycles),"complete",one_attempts)
