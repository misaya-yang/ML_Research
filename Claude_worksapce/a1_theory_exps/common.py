"""Shared pieces for the A1 theory-validation experiments.

Everything here is CPU-only and needs only numpy (matplotlib is optional, for plots).
The samplers themselves are the repository's reference implementations, imported unchanged:
  Claude_worksapce/A_STAR_Long/calm_quality/{fractional_power,collision_power,calibrated_power}.py
  experiments/pro_screen/theory_review_20261130/exact_monomial_sampler.py
Cost is always the number of oracle draws (source calls), including every rejected attempt.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
import random
import sys
import time
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
for p in (REPO / "Claude_worksapce/A_STAR_Long/calm_quality",
          REPO / "theory/pro_screen_20261130",  # moved 2026-12-05 from experiments/pro_screen/theory_review_20261130
          REPO / "experiments/pro_screen/theory_review_20261130"):
    sys.path.insert(0, str(p))

import fractional_power as FP  # noqa: E402  (repo reference: cftp, power_coin, sample_old, sample_reject)
import collision_power as CP  # noqa: E402  (repo reference: Wald stopped coin, sample_collision)
import calibrated_power as CAL  # noqa: E402  (repo reference: calibrated full-label gate)
import exact_monomial_sampler as EMS  # noqa: E402  (repo reference: doubling leave-out batch)


# ----------------------------------------------------------------------------- oracles

class BudgetExceeded(Exception):
    """Raised inside a sampler when one output exceeds its per-output draw cap."""


class Oracle:
    """IID label oracle backed by vectorised numpy blocks.

    Subclasses implement _block(n) -> np.ndarray of int64 labels.
    `n` counts draws; `cap` (per output) raises BudgetExceeded when exceeded.
    """

    BLOCK = 1 << 15

    def __init__(self, seed: int):
        self.np_rng = np.random.default_rng(seed)
        self.buf: list[int] = []
        self.pos = 0
        self.n = 0
        self.cap = None
        self._start = 0

    def start_output(self, cap=None):
        self._start = self.n
        self.cap = None if cap is None else self.n + cap

    def draw_one(self):
        if self.pos >= len(self.buf):
            self.buf = self._block(self.BLOCK).tolist()
            self.pos = 0
        self.n += 1
        if self.cap is not None and self.n > self.cap:
            raise BudgetExceeded
        x = self.buf[self.pos]
        self.pos += 1
        return x

    def draw_batch(self, k):
        return [self.draw_one() for _ in range(k)]

    def _block(self, n):  # pragma: no cover
        raise NotImplementedError


class Tiered(Oracle):
    """Finitely many tiers; tier j has `counts[j]` labels of mass `masses[j]` each.

    Counts may be astronomically large (a "long tail"); labels are int64 ids.
    Exact functionals (Z_s, mu_r, ...) are computed from (masses, counts).
    """

    def __init__(self, masses, counts, seed):
        super().__init__(seed)
        self.masses = [float(m) for m in masses]
        self.counts = [int(c) for c in counts]
        tot = sum(m * c for m, c in zip(self.masses, self.counts))
        if abs(tot - 1) > 1e-9:
            raise ValueError(f"masses*counts sum to {tot}, not 1")
        self.tier_p = np.array([m * c for m, c in zip(self.masses, self.counts)])
        self.tier_p /= self.tier_p.sum()
        self.offsets = np.cumsum([0] + self.counts[:-1]).astype(np.int64)
        if sum(self.counts) > 2 ** 62:
            raise ValueError("support too large for int64 labels")

    def _block(self, n):
        tier = self.np_rng.choice(len(self.counts), size=n, p=self.tier_p)
        cnt = np.array(self.counts, dtype=np.int64)[tier]
        idx = (self.np_rng.random(n) * cnt).astype(np.int64)
        idx = np.minimum(idx, cnt - 1)
        return self.offsets[tier] + idx

    # exact law, for small finite supports only
    def probs(self):
        if sum(self.counts) > 10 ** 6:
            raise ValueError("support too large to enumerate")
        return np.repeat(self.masses, self.counts)


class Categorical(Oracle):
    """Explicit finite law p (e.g. Zipf, an empirical answer distribution)."""

    def __init__(self, p, seed):
        super().__init__(seed)
        self.p = np.asarray(p, dtype=float)
        self.p = self.p / self.p.sum()
        self.cdf = np.cumsum(self.p)
        self.cdf[-1] = 1.0

    def _block(self, n):
        return np.searchsorted(self.cdf, self.np_rng.random(n), side="right").astype(np.int64)

    def probs(self):
        return self.p


class Geometric(Oracle):
    """Countably infinite law p_x = (1-q) q^x, x = 0, 1, 2, ...  (no truncation)."""

    def __init__(self, q, seed):
        super().__init__(seed)
        self.q = float(q)

    def _block(self, n):
        return self.np_rng.geometric(1 - self.q, size=n).astype(np.int64) - 1

    def probs_trunc(self, n):
        x = np.arange(n)
        return (1 - self.q) * self.q ** x


# ----------------------------------------------------------------------------- families

def family(name, size, seed, **kw):
    """Named input families used across experiments. `size` is the scale parameter m/N."""
    m = int(size)
    if name == "uniform":
        return Tiered([1.0 / m], [m], seed)
    if name == "fair_coin":
        return Tiered([0.5], [2], seed)
    if name == "two_heads_tail":
        # THEOREM.md section 4: p=(2/m, 1/m, rest uniform on ceil(m^d) labels), d>(a-1)/(a-2)
        d = kw.get("d", 4.0)
        tail = int(min(2 ** 60, math.ceil(m ** d)))
        rest = 1 - 3.0 / m
        return Tiered([2.0 / m, 1.0 / m, rest / tail], [1, 1, tail], seed)
    if name == "head_tail":
        # one head of mass a, N tail labels of mass (1-a)/N (worst case for fixed order r<k)
        a, N = float(kw["a"]), int(kw["N"])
        return Tiered([a, (1 - a) / N], [1, N], seed)
    if name == "zipf":
        s = kw.get("s", 1.0)
        w = 1.0 / np.arange(1, m + 1) ** s
        return Categorical(w / w.sum(), seed)
    if name == "geometric":
        return Geometric(kw.get("q", 0.6), seed)
    raise KeyError(name)


def tiers_of(o):
    """(masses, counts) for exact functionals; supports Tiered and Categorical."""
    if isinstance(o, Tiered):
        return o.masses, o.counts
    if isinstance(o, Categorical):
        vals, cnts = np.unique(o.p[o.p > 0], return_counts=True)
        return vals.tolist(), cnts.tolist()
    if isinstance(o, Geometric):
        n = int(math.ceil(math.log(1e-18) / math.log(o.q)))
        p = o.probs_trunc(n)
        return p.tolist(), [1] * n
    raise TypeError(type(o))


# ----------------------------------------------------------------------------- exact functionals

def Z(s, masses, counts):
    return float(sum(c * m ** s for m, c in zip(masses, counts)))


def log_cdf_lt(r, x):
    """log P(Pois(x) < r), vectorised and stable for tiny x."""
    x = np.asarray(x, dtype=float)
    out = np.empty_like(x)
    small = x < 1.0
    xs = x[small]
    tail = np.zeros_like(xs)
    term = np.exp(-xs) * xs ** r / math.factorial(r)
    for j in range(r, r + 60):
        tail += term
        term = term * xs / (j + 1)
    out[small] = np.log1p(-np.minimum(tail, 1 - 1e-300))
    xl = x[~small]
    s = np.zeros_like(xl)
    term = np.ones_like(xl)
    for j in range(r):
        s += term
        term = term * xl / (j + 1)
    out[~small] = -xl + np.log(s)
    return out


def mu(r, masses, counts, grid=8000):
    """E[first r-fold collision time] = int_0^inf prod_x P(Pois(p_x t) < r) dt  (Poissonisation)."""
    if r == 1:
        return 1.0
    pmax, pmin = max(masses), min(masses)
    lo = 1e-4 / pmax
    u = np.linspace(math.log(lo), math.log(400.0 * r / pmin), grid)
    t = np.exp(u)
    lp = np.zeros_like(t)
    for m, c in zip(masses, counts):
        lp += c * log_cdf_lt(r, m * t)
    return float(getattr(np, "trapezoid", getattr(np, "trapz", None))(np.exp(lp + u), u)) + lo


def F_k(k, masses, counts):
    """Explicit integer complexity function of exact_powering_complete_theorem.md, Theorem 1."""
    m = max(masses)
    s = Z(k, masses, counts) ** (1.0 / k)
    qs = (m / s) ** k
    if qs >= 1 - 1e-15:
        return float(k)
    if qs <= 0.5:
        return k / (s - m)
    return max(k, k * k / (1 + math.log(qs / (1 - qs)))) / m


def split_alpha(alpha):
    a = Fraction(alpha)
    k = a.numerator // a.denominator
    return a, k, a - k


def functionals(alpha, masses, counts):
    a, k, b = split_alpha(alpha)
    af = float(a)
    out = {"alpha": str(a), "k": k, "beta": float(b)}
    out["Z_k"] = Z(k, masses, counts)
    out["Z_a"] = Z(af, masses, counts)
    out["Z_am1"] = Z(af - 1, masses, counts)
    out["R"] = out["Z_am1"] / out["Z_a"]
    out["lam"] = out["Z_k"] ** (1.0 / k)
    out["mu_k"] = mu(k, masses, counts)
    out["pmax"] = max(masses)
    out["lower_bound"] = (1 - float(b)) * out["R"] if b else None
    # early-abort rejection: integer l_k/S_k; fractional: R + l_k/Z_a (match-only class identity)
    lk = 2 + sum(Z(j, masses, counts) for j in range(2, k)) if k >= 2 else 1
    out["rejection_exact"] = (lk / out["Z_k"]) if not b else out["R"] + lk / out["Z_a"]
    return out


def q_alpha(alpha, p):
    p = np.asarray(p, dtype=float)
    w = p ** float(Fraction(alpha))
    return w / w.sum()


# ----------------------------------------------------------------------------- samplers

def run_method(method, oracle, rng, alpha, **kw):
    """Return the label of one output. All methods are eventual-exact unless marked biased.

    wald_r{r}   : WALD_STOPPED.md gate with order r (r=1 is the ICLR'27/CALM two-stage scheme)
    wald        : order r = floor(alpha)  (canonical)
    two_stage   : ICLR'27 conclusion / CALM: CFTP(q_k) + Mendo p^beta via match coin  (= wald_r1)
    calibrated  : experiments/a1_fractional calibrated full-label gate
    rejection   : early-abort rejection (+ Mendo for the fractional part)
    cftp        : Collision-map CFTP, integer alpha only
    batch       : doubling leave-out batch (exact_monomial_sampler), integer alpha only
    first_collision (BIASED control), empirical_power_B (BIASED control)
    """
    a, k, b = split_alpha(alpha)
    if method == "wald":
        return CP.sample_collision(oracle, rng, a, r=max(k, 1)) if b else FP.cftp(oracle, k)
    if method.startswith("wald_r"):
        r = int(method[6:])
        return CP.sample_collision(oracle, rng, a, r=r)
    if method == "two_stage":
        return FP.sample_old(oracle, rng, a)
    if method == "calibrated":
        return CAL.sample_calibrated(oracle, rng, a, multiplier=kw.get("multiplier", 1))
    if method == "rejection":
        return FP.sample_reject(oracle, rng, a)
    if method == "cftp":
        assert not b
        return FP.cftp(oracle, k)
    if method == "batch":
        assert not b
        return batch_sample(oracle, rng, k)
    if method == "batch_ref":  # repo reference implementation (slow linear label scan; small supports)
        assert not b
        return EMS.sample_monomial([oracle.draw_one], [k], random=rng).label
    if method == "first_collision":
        assert not b
        return FP.collision(oracle, k)[0]
    if method.startswith("empirical_power_"):
        B = int(method.split("_")[-1])
        c = Counter(oracle.draw_batch(B))
        w = {x: v ** float(a) for x, v in c.items()}
        tot = sum(w.values())
        u = rng.random() * tot
        for x, v in w.items():
            u -= v
            if u <= 0:
                return x
        return x  # float round-off
    raise KeyError(method)


BIASED = ("first_collision", "empirical_power_")


def batch_sample(oracle, rng, k):
    """Same doubling leave-out batch as exact_monomial_sampler.sample_monomial (one source),
    but labels are hashed into a Counter instead of the reference's linear equality scan.
    The acceptance step is the repo's own trial_from_counts, unchanged."""
    multiplier = 1
    while True:
        counts = Counter(oracle.draw_batch(k * multiplier))
        ok, key = EMS.trial_from_counts([counts], (k,), rng)
        if ok:
            return key
        multiplier *= 2


def measure(method, oracle_factory, alpha, reps, seed, cap=None, record_labels=False):
    """Run `reps` independent outputs. Returns dict with costs, censoring and (optionally) labels."""
    costs, censored, labels = [], 0, []
    t0 = time.time()
    for i in range(reps):
        o = oracle_factory(seed * 1_000_003 + i)
        rng = random.Random(seed * 7_919 + i)
        o.start_output(cap)
        try:
            x = run_method(method, o, rng, alpha)
            costs.append(o.n)
            if record_labels:
                labels.append(int(x))
        except BudgetExceeded:
            censored += 1
            costs.append(cap)
    return {"costs": costs, "censored": censored, "labels": labels, "sec": time.time() - t0}


# ----------------------------------------------------------------------------- checkpointing

class Store:
    """Append-only JSONL store keyed by cell id; safe to kill and resume (Colab ~12h sessions).

    One line per finished cell. A cell is small (seconds to minutes), so losing at most one
    in-flight cell on preemption is acceptable. Point --out at Google Drive to persist.
    """

    def __init__(self, out_dir, exp):
        self.dir = Path(out_dir) / exp
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / "cells.jsonl"
        self.done = {}
        if self.path.exists():
            with open(self.path) as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue  # torn last line after a kill
                    self.done[rec["key"]] = rec

    def has(self, key):
        return key in self.done

    def put(self, key, rec):
        rec = dict(rec, key=key, t=time.strftime("%Y-%m-%dT%H:%M:%S"))
        # A crash can leave the last JSON record without a final newline.
        # Separate it before appending so the *next* complete record survives reload.
        with open(self.path, "a+b") as f:
            if f.tell():
                f.seek(-1, os.SEEK_END)
                if f.read(1) != b"\n":
                    f.write(b"\n")
            f.write((json.dumps(rec) + "\n").encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
        self.done[key] = rec

    def records(self):
        return list(self.done.values())


def cell_seed(*parts):
    h = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return int(h[:12], 16)


def summarize_costs(costs, censored=0):
    a = np.asarray(costs, dtype=float)
    n = len(a)
    mean = float(a.mean()) if n else float("nan")
    se = float(a.std(ddof=1) / math.sqrt(n)) if n > 1 else float("nan")
    return {"n": n, "mean": mean, "se": se, "median": float(np.median(a)) if n else float("nan"),
            "censored": censored, "mean_is_lower_bound": bool(censored)}


def fit_slope(x, y):
    lx, ly = np.log(np.asarray(x, float)), np.log(np.asarray(y, float))
    A = np.vstack([lx, np.ones_like(lx)]).T
    coef, res, *_ = np.linalg.lstsq(A, ly, rcond=None)
    n = len(lx)
    if n > 2:
        resid = ly - A @ coef
        s2 = resid @ resid / (n - 2)
        cov = s2 * np.linalg.inv(A.T @ A)
        return float(coef[0]), float(math.sqrt(cov[0, 0]))
    return float(coef[0]), float("nan")


# ----------------------------------------------------------------------------- statistics (no scipy)

def _gammaincc(a, x):
    """Regularised upper incomplete gamma Q(a, x) (Numerical Recipes)."""
    if x <= 0:
        return 1.0
    if x < a + 1:
        ap, s, d = a, 1.0 / a, 1.0 / a
        for _ in range(10000):
            ap += 1
            d *= x / ap
            s += d
            if abs(d) < abs(s) * 1e-15:
                break
        return max(0.0, 1.0 - s * math.exp(-x + a * math.log(x) - math.lgamma(a)))
    b = x + 1 - a
    c = 1e300
    d = 1 / b
    h = d
    for i in range(1, 10000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d
        dl = d * c
        h *= dl
        if abs(dl - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def chi2_sf(stat, df):
    return _gammaincc(df / 2.0, stat / 2.0)


def chi2_gof(labels, support, q, min_expected=5.0):
    """Pearson GOF of observed labels against target q on `support` (+ pooled remainder)."""
    n = len(labels)
    idx = {x: i for i, x in enumerate(support)}
    obs = np.zeros(len(support) + 1)
    for x in labels:
        obs[idx.get(x, len(support))] += 1
    exp = np.append(np.asarray(q, float), max(0.0, 1 - float(np.sum(q)))) * n
    # pool small cells from the tail end (support assumed sorted by decreasing q)
    o2, e2, acc_o, acc_e = [], [], 0.0, 0.0
    for o, e in zip(obs, exp):
        acc_o += o
        acc_e += e
        if acc_e >= min_expected:
            o2.append(acc_o)
            e2.append(acc_e)
            acc_o = acc_e = 0.0
    if acc_e > 0 or acc_o > 0:
        if e2:
            o2[-1] += acc_o
            e2[-1] += acc_e
        else:
            o2, e2 = [acc_o], [acc_e]
    o2, e2 = np.array(o2), np.array(e2)
    if len(e2) < 2:
        return {"stat": 0.0, "df": 0, "p": 1.0, "cells": int(len(e2))}
    if np.any(e2 <= 0):
        return {"stat": float("inf"), "df": len(e2) - 1, "p": 0.0, "cells": int(len(e2))}
    stat = float(((o2 - e2) ** 2 / e2).sum())
    df = len(e2) - 1
    return {"stat": stat, "df": df, "p": chi2_sf(stat, df), "cells": int(len(e2))}


def chi2_lag1_independence(labels, top=8, min_expected=5.0):
    """Contingency test of (X_t, X_{t+1}) on non-overlapping pairs, top categories + 'other'."""
    c = Counter(labels)
    cats = [x for x, _ in c.most_common(top)]
    idx = {x: i for i, x in enumerate(cats)}
    K = len(cats) + 1
    tab = np.zeros((K, K))
    for i in range(0, len(labels) - 1, 2):
        tab[idx.get(labels[i], K - 1), idx.get(labels[i + 1], K - 1)] += 1
    keep_r = tab.sum(1) > 0
    keep_c = tab.sum(0) > 0
    tab = tab[keep_r][:, keep_c]
    if tab.shape[0] < 2 or tab.shape[1] < 2:
        return {"stat": 0.0, "df": 0, "p": 1.0}
    n = tab.sum()
    exp = np.outer(tab.sum(1), tab.sum(0)) / n
    stat = float(((tab - exp) ** 2 / np.where(exp > 0, exp, 1)).sum())
    df = (tab.shape[0] - 1) * (tab.shape[1] - 1)
    return {"stat": stat, "df": df, "p": chi2_sf(stat, df), "min_expected": float(exp.min())}


def holm(pvals, alpha=0.05):
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    reject = [False] * len(pvals)
    m = len(pvals)
    for rank, i in enumerate(order):
        if pvals[i] <= alpha / (m - rank):
            reject[i] = True
        else:
            break
    return reject


def open_text(path, mode="rt"):
    return gzip.open(path, mode) if str(path).endswith(".gz") else open(path, mode)


# ----------------------------------------------------------------------------- cost identities

def wald_identity(alpha, r, masses, counts, ET_k):
    """WALD_STOPPED.md Theorem 1: E[T] = r R + (r/mu_r)^beta (Z_k/Z_alpha) E[T_k].
    r = 1 gives the ICLR'27 two-stage scheme: R + (Z_k/Z_alpha) E[T_k]."""
    a, k, b = split_alpha(alpha)
    af, bf = float(a), float(b)
    R = Z(af - 1, masses, counts) / Z(af, masses, counts)
    m_r = mu(r, masses, counts)
    return r * R + (r / m_r) ** bf * Z(k, masses, counts) / Z(af, masses, counts) * ET_k


def cftp_cost_mc(fam, size, alpha, reps, seed, cap=None, **kw):
    """Monte Carlo mean draw count of the integer CFTP stage (used for Rao-Blackwellised costs)."""
    _, k, _ = split_alpha(alpha)
    r = measure("cftp", lambda s: family(fam, size, s, **kw), str(k), reps, seed, cap=cap)
    return summarize_costs(r["costs"], r["censored"])


def git_rev():
    try:
        import subprocess
        return subprocess.check_output(["git", "-C", str(HERE), "rev-parse", "--short", "HEAD"],
                                       text=True).strip()
    except Exception:
        return "unknown"


def base_args(desc):
    import argparse

    class _AP(argparse.ArgumentParser):
        def parse_args(self, *a, **k):
            ns = super().parse_args(*a, **k)
            if getattr(ns, "budget", 0) is None:
                ns.budget = 3e9 if getattr(ns, "extreme", False) else 3e8
            return ns

    ap = _AP(description=desc)
    ap.add_argument("--out", default=str(HERE / "out"),
                    help="output root (point at /content/drive/MyDrive/... on Colab to survive resets)")
    ap.add_argument("--quick", action="store_true", help="tiny grid, finishes in minutes on a laptop")
    ap.add_argument("--extreme", action="store_true",
                    help="largest grids (ICLR'27 App E scale or beyond); hours to days, resumable")
    ap.add_argument("--reps", type=int, default=None, help="outputs per cell (default depends on exp)")
    ap.add_argument("--budget", type=float, default=None,
                    help="max predicted oracle draws per Monte Carlo cell (default 3e8, 3e9 with --extreme); "
                         "larger cells use the exact formula only")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1),
                    help="processes for experiments that parallelise (exp4, exp5 replay, exp7)")
    ap.add_argument("--max_hours", type=float, default=11.0, help="stop cleanly after this wall time")
    ap.add_argument("--summarize_only", action="store_true")
    ap.add_argument("--seed", type=int, default=20261203)
    return ap


class Clock:
    def __init__(self, hours):
        self.t0 = time.time()
        self.limit = hours * 3600

    def over(self):
        return time.time() - self.t0 > self.limit


def try_plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except Exception:
        return None


def write_text(path, text):
    tmp = str(path) + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def md_table(rows, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(_fmt(r.get(c)) for c in cols) + " |")
    return "\n".join(out)


def _fmt(v):
    if isinstance(v, float):
        if v != v:
            return "nan"
        if abs(v) >= 1e4 or (0 < abs(v) < 1e-2):
            return f"{v:.3g}"
        return f"{v:.3f}" if abs(v) < 10 else f"{v:.1f}"
    return "" if v is None else str(v)
