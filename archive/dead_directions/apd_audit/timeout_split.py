"""Split a capped exact sampler's outputs into "delivered before the cap" vs "fallback after it".

Why: an exact sampler run under a per-output draw cap B (a timeout) returns either a true exact sample
(delivered) or, after the cap, some fallback output. A comparison "capped exact arm vs cheap baseline"
can then be won by the fallback alone. This module attributes the arm's advantage to the two parts on
paired draws, so a win can be credited to exact sampling only if the delivered part carries it.

Stdlib only, so the theory replay (a1_theory_exps/exp5_llm_replay.py) can import it unchanged:

    sys.path.insert(0, ".../Claude_worksapce/APD_audit")
    from timeout_split import run_with_timeout, attribute, pooled_attribution, StreamOracle, Timeout

Pairing contract: for each repetition, the exact arm and the baseline see the SAME B draws (a
StreamOracle over one pre-drawn stream). The exact arm may stop early (delivered) and ignore the rest;
the baseline uses all B draws. Then, per repetition, d = value(arm) - value(baseline) and
    total  = mean(d) = delivered_contrib + fallback_contrib,
    delivered_contrib = mean(1[delivered] * d),  fallback_contrib = mean(1[fallback] * d).
With fallback := baseline on the same stream, fallback_contrib is 0 and the arm's whole advantage is the
delivered part; that is the version of the capped arm that credits exactness and nothing else.
"""
import random


class Timeout(Exception):
    """Raised by StreamOracle when an output would need more than `cap` draws."""


class StreamOracle:
    """Serves draws from one pre-drawn stream; raises Timeout past the cap (default: stream length)."""

    def __init__(self, stream, cap=None):
        self.stream = stream
        self.cap = len(stream) if cap is None else min(cap, len(stream))
        self.n = 0

    def draw_one(self):
        if self.n >= self.cap:
            raise Timeout
        x = self.stream[self.n]
        self.n += 1
        return x

    @property
    def trace(self):
        return self.stream[:self.n]


def run_with_timeout(sample, oracle, rng, timeout_exc=Timeout):
    """Run sample(oracle, rng) once. Returns (delivered: bool, output or None, draws used for this output).

    `timeout_exc` lets other oracles plug in their own budget exception (e.g. common.BudgetExceeded in the
    theory replay; pass a tuple to catch several)."""
    start = getattr(oracle, "n", 0)
    try:
        x = sample(oracle, rng)
        return True, x, getattr(oracle, "n", 0) - start
    except timeout_exc:
        return False, None, getattr(oracle, "n", 0) - start


def attribute(delivered, arm_value, base_value):
    """Per-unit (e.g. per question) attribution from paired repetitions.

    delivered: list of bools; arm_value: value of the capped arm's output per rep (exact output if
    delivered, fallback output otherwise); base_value: baseline value on the same draws per rep."""
    n = len(delivered)
    if n == 0 or n != len(arm_value) or n != len(base_value):
        raise ValueError("need equal, non-empty lists")
    d = [a - b for a, b in zip(arm_value, base_value)]
    dc = sum(x for x, ok in zip(d, delivered) if ok) / n
    fc = sum(x for x, ok in zip(d, delivered) if not ok) / n
    nd = sum(1 for ok in delivered if ok)
    return {"n": n, "delivery": nd / n, "total": dc + fc, "delivered_contrib": dc, "fallback_contrib": fc,
            # mean advantage on delivered reps alone (conditional; None if none delivered)
            "delivered_mean_adv": (sum(x for x, ok in zip(d, delivered) if ok) / nd) if nd else None}


def _mean(xs):
    return sum(xs) / len(xs)


def _boot(units, key, n_boot, rng):
    xs = [u[key] for u in units]
    m = _mean(xs)
    bs = sorted(_mean([xs[rng.randrange(len(xs))] for _ in xs]) for _ in range(n_boot))
    return m, bs[int(0.025 * n_boot)], bs[min(n_boot - 1, int(0.975 * n_boot))]


def pooled_attribution(units, n_boot=4000, seed=0):
    """Average per-unit attributions; percentile bootstrap that resamples units (questions / prompts).

    Returns means and 95% CIs for total, delivered_contrib, fallback_contrib, and the verdict of
    exactness_credit(): the advantage may be credited to exact sampling only if the delivered
    contribution's lower bound is > 0."""
    if not units:
        return None
    rng = random.Random(seed)
    out = {"n_units": len(units), "delivery": _mean([u["delivery"] for u in units])}
    for k in ("total", "delivered_contrib", "fallback_contrib"):
        m, lo, hi = _boot(units, k, n_boot, rng)
        out[k], out[k + "_lo"], out[k + "_hi"] = m, lo, hi
    out["exactness_credit"] = exactness_credit(out)
    return out


def exactness_credit(p):
    """Kill rule: if the capped arm's advantage is not carried by outputs delivered before the cap
    (delivered_contrib lower bound <= 0), it cannot be credited to exact sampling."""
    return bool(p["delivered_contrib_lo"] > 0)
