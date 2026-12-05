#!/usr/bin/env python3
"""Finite offline sum for revision in the sealed 11/4, m=32 hybrid.

Known p is used only to weight analytic validation fibers, not by the
online coupling. Output numerical checks are expectation calculations
over the pinned ideal IID population, not measurements on CALM-L traces.
"""
from __future__ import annotations

import argparse
import json
from math import comb

import numpy as np

from rational_275_approx_256 import DEN
from rational_275_first_then_final import components
from rational_275_three_checkpoint import A, D, ELL, H, M, N1, PIN


def binom(n: int, p: float) -> np.ndarray:
    a = np.arange(n + 1)
    return np.array([comb(n, int(k)) for k in a], dtype=float) * p**a * (1-p)**(n-a)


def fiber_arrays() -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray]]:
    exact, fallback, _ = components()
    n_k = D*N1 + A*M + ELL + 1
    k = D*np.arange(N1+1)[:, None, None] + A*np.arange(M+1)[None, :, None] + np.arange(ELL+1)[None, None, :]
    g = np.zeros((n_k, M+1))
    for b, col in enumerate(exact.coeff):
        g[A*b:A*b + len(col), b] = col
    s = g.sum(axis=1, keepdims=True)
    np.divide(g, s, out=g, where=s != 0)
    assert k.max() + 1 == n_k

    # Do the actual calculation from integer arithmetic, not float subtraction.
    from fractions import Fraction
    miss = np.array([float(late-Fraction(exact.sums[1][c], H)) for c, late in enumerate(exact.late_budget)])
    raw_f = np.array(fallback, dtype=float) / DEN
    assert np.allclose(raw_f.sum(axis=-1), 1)
    assert np.all(s[k[miss > 0]] > 0)
    f = raw_f[:, None, None, :]
    g = g[k]
    b = np.arange(M+1)
    ci = (f*g).sum(axis=-1)
    co = np.minimum(f, g).sum(axis=-1)
    h0 = (f*b).sum(axis=-1)
    h1 = (g*b).sum(axis=-1)
    hi = (h0+h1) - (2/M)*h0*h1
    ho = np.abs(np.cumsum(f-g, axis=-1)[..., :-1]).sum(axis=-1)
    assert np.all(co + 1e-11 >= ci)
    assert np.all(hi[miss > 0] + 1e-11 >= ho[miss > 0])

    # Existing independent order can still retain the whole word when
    # equal counts happen to get an identical uniformly random order.
    inv_orderings = np.array([1 / comb(M, int(i)) for i in b])
    hit_word = (f*g*inv_orderings).sum(axis=-1)
    return miss, k, {
        "old_count_edit": 1-ci, "best_count_or_word_edit": 1-co,
        "old_word_edit": 1-hit_word, "old_hamming": hi, "best_hamming": ho,
    }


def evaluate(p: float, miss: np.ndarray, metrics: dict[str, np.ndarray]) -> dict:
    a = A / D
    q = p**a / (p**a+(1-p)**a)
    r = p**(1/D) / (p**(1/D)+(1-p)**(1/D))
    w = (binom(N1,p)*miss)[:,None,None] * binom(M,q)[None,:,None] * binom(ELL,r)[None,None,:]
    both = {name: float(np.einsum("ijk,ijk->", w, value)) for name,value in metrics.items()}
    dw = float(w.sum())
    return {
        "p": p, "provisional_probability": dw,
        "unconditional": both,
        "conditional_on_provisional": {name: val/dw for name,val in both.items()},
    }


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--p", type=float, nargs="+", default=[.25,.30,.33,.35,.40,.45,.50,.55,.60,.65,.67,.70,.75])
    args = cli.parse_args()
    if not all(0 < p < 1 for p in args.p):
        cli.error("p must be strictly inside (0,1)")
    miss, _, metrics = fiber_arrays()
    results = [evaluate(p, miss, metrics) for p in args.p]
    print(json.dumps({
        "schema": "a1-275-analytic-revision-sweep-v1",
        "method": "deterministic forward sum, not calibration or timing",
        "exact_table_sha256": PIN, "results": results,
    }, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
