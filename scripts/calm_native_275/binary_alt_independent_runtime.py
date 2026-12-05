"""Exact binary powered batches via column-thinned WIDTH6; no odds input.

This separately identified fast table has lower early delivery than WIDTH6
but its exact repair uses *zero* extra ordinary input rows for smoothing.
Run binary_alt_independent_audit.py for the coefficient and cost certificate.
"""
import hashlib
import json
from fractions import Fraction
from math import comb
from binary_exact_fast_runtime import BinaryFast
from binary_residual_runtime import BinaryResidual

ELL = 16
S = 0
ROW_SHA = "2fd52e00aabd53ea1c987d2bfb881b77460b01557866c295f6fdbfe96f927b50"


def mul_direct(poly, step, degree):
    """Direct independent binomial convolution, not production recurrence."""
    out = [0] * (len(poly) + step*degree)
    for i, a in enumerate(poly):
        if a:
            for j in range(degree+1):
                out[i+step*j] += a*comb(degree, j)
    return out


def construct():
    fast = BinaryFast()  # verifies the original WIDTH6 table bytes and schema
    n, m, h = fast.n, fast.m, fast.den
    lin = [comb(ELL, k) for k in range(ELL+1)]
    a = mul_direct(lin, 2, n)
    bcoef = mul_direct(lin, 3, m)
    cols = [[] for _ in range(m+1)]
    for c, row in fast.rows.items():
        for b,w in row:
            cols[b].append((c,w))
    scales = []
    for b, terms in enumerate(cols):
        shifts = [(2*c-3*b, w*comb(n,c)) for c,w in terms]
        # Otherwise the signed term can sit outside target support.
        if not all(0<=shift and shift+len(bcoef)<=len(a) for shift,_ in shifts):
            raise AssertionError("unsupported fast column")
        u = v = 1
        normal = h*comb(m,b)
        for j, val in enumerate(a) if shifts else ():
            bad = sum(w*bcoef[j-shift] for shift,w in shifts if 0<=j-shift<len(bcoef))
            good = normal*val
            if good*v < bad*u:
                u,v = good,bad
        scales.append(Fraction(u,v))
    for c,row in list(fast.rows.items()):
        fast.rows[c] = [(b, w*scales[b].numerator//scales[b].denominator) for b,w in row]
        if any(w<0 for b,w in fast.rows[c]) or sum(w for b,w in fast.rows[c])>h:
            raise AssertionError("invalid fast row")
    payload=sorted([c,b,w] for c,row in fast.rows.items() for b,w in row)
    digest=hashlib.sha256(json.dumps(payload,separators=(',',':')).encode()).hexdigest()
    if digest != ROW_SHA:
        raise AssertionError("unrecognized column-thinned table")
    return fast, a, bcoef, scales


class ColumnThinnedExact(BinaryResidual):
    """A runnable, paid-raw-bit-only, eventually exact sampler.

    run and run_marked follow BinaryResidual's API. Unknown p is never input.
    The public contract includes independent private random coins.
    """
    def __init__(self):
        fast, a, bcoef, _ = construct()
        super().__init__(ell=ELL,s=S,fast=fast)
        if self.a!=a or self.b!=bcoef:
            raise AssertionError("production polynomial generator disagrees with direct convolution")
        # The digest identifies the separately certified table, and the
        # exact-rational max and downward flooring are valid for every column.
        self.audited=True


class PaidRows64:
    """One fresh exact-width input supplier per joint request.

    The source must produce 64 fresh IID bits or marked rows every time.
    Leftover rows remain available across phases *of this request only*.
    Delete the object at the end; no cross-request reuse/meeting-up.
    """
    def __init__(self, sample_block):
        self.sample_block=sample_block; self.buf=(); self.idx=0
        self.physical=0; self.logical=0

    def __call__(self):
        if self.idx==len(self.buf):
            self.buf=tuple(self.sample_block()); self.idx=0
            if len(self.buf)!=64:
                raise ValueError("provider returned a non-64 physical batch")
            self.physical+=64
        z=self.buf[self.idx]; self.idx+=1; self.logical+=1
        return z
