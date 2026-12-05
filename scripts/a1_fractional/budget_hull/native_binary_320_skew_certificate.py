#!/usr/bin/env python3
"""Pinned five-burst, always-return approximation of an ordered q_(3/2)^128 batch.

The floating constructor proposes integer row weights only. The receipt
certifies the fixed integer artifact, with no numerical CDF in the sampler
or proof and no sampled source probability passed to the policy.
"""
import argparse
from bisect import bisect_right
from fractions import Fraction
from functools import lru_cache
import hashlib
from itertools import accumulate
import json
from math import comb, erfc, fsum, sqrt
from pathlib import Path
from random import Random, SystemRandom
import struct

from binary_quantile_approx_control import S, bin_interval, ceil, q_interval

N, M, DEN = 320, 128, 1 << 32
ROWS = Path(__file__).with_name("native_binary_320_skew_rows.json")
ROW_SHA = "c8e2700172eb1f68a35062f036fd159e76bb2c051c0ce7be3a7e0053d2ffebab"


def normal_cdf(a):
    return .5 * erfc(-a / sqrt(2))


def normal_quadratic_cdf(t, mu, sd, beta):
    # Law of mu + sd*Z + beta*(Z**2 - 1) for standard Gaussian Z.
    v = t - mu + beta
    if beta == 0:
        return normal_cdf(v / sd)
    discriminant = sd * sd + 4 * beta * v
    if discriminant <= 0:
        return float(beta < 0)
    root = sqrt(discriminant)
    a = 2 * v / (sd + root)  # numerically stable near the center
    b = (-sd - root) / (2 * beta)
    return (normal_cdf(a) - normal_cdf(b) if beta > 0
            else normal_cdf(a) + normal_cdf(-b))


def proposal(c):
    """A higher-order shape correction, not a plug-in IID binomial."""
    x = (c + .5) / (N + 1)
    q = x**1.5 / (x**1.5 + (1-x)**1.5)
    v, w, v1 = x*(1-x), q*(1-q), 1-2*x
    g = 1.5 * w / v                   # derivative q'
    h = g * (1.5*(1-2*q) - v1) / v    # derivative q''
    a = M*w - M*M*g*g*v/N
    a1 = M*g*(1-2*q) - M*M*(2*g*h*v+g*g*v1)/N
    # Leading third cumulant of a mixture:
    # κ3(E[Y|C]) + 3 Cov(E[Y|C],Var[Y|C]) + Eκ3(Y|C).
    # Match the target after subtracting the first two terms.
    k3 = (M*w*(1-2*q) - M**3/N**2*(g**3*v*v1+3*g*g*h*v*v)
          - 3*M*g*a1*v/N)
    mu = M*(q + (g*(x-.5)-.5*h*v)/N)
    var = max(.25, a-1/12)           # de-rounding correction
    width = sqrt(var)
    beta = 0.
    # With sd^2 = var-2 beta^2, κ3 = 6 beta var-4 beta^3.
    for _ in range(10):
        step = (k3-(6*beta*var-4*beta**3)) / max(1e-9,6*var-12*beta**2)
        beta += min(width/20, max(-width/20, step))
        beta = min(.55*width, max(-.55*width, beta))
    sd = sqrt(var-2*beta*beta)
    cut = [0., *(normal_quadratic_cdf(j+.5, mu, sd, beta)
                 for j in range(M)), 1.]
    weights = [max(0., b-a) for a,b in zip(cut,cut[1:])]
    lo, hi = max(0, M-(N-c)), min(M,c)
    weights[lo] += fsum(weights[:lo])
    weights[:lo] = [0.]*lo
    weights[hi] += fsum(weights[hi+1:])
    weights[hi+1:] = [0.]*(M-hi)
    return weights


def emit_proposal():
    """JSON sufficient to freeze all integer rows, independent of the proof."""
    half = []
    for c in range(N//2+1):
        a, b = proposal(c), proposal(N-c)[::-1]
        v = [(x+y)/2 for x,y in zip(a,b)]
        scale = DEN/fsum(v)
        w = [int(x*scale) for x in v]
        where = M//2 if c==N//2 else max(range(M+1),key=v.__getitem__)
        w[where] += DEN-sum(w)
        assert min(w)>=0 and sum(w)==DEN
        assert all(not k or (j<=c and M-j<=N-c) for j,k in enumerate(w))
        nz = [j for j,k in enumerate(w) if k]
        half.append([nz[0],*w[nz[0]:nz[-1]+1]])
    return {"raw":N,"outputs":M,"denominator":DEN,"half_rows":half}


@lru_cache(maxsize=1)
def load_rows():
    x = json.loads(ROWS.read_text())
    if (x["raw"],x["outputs"],x["denominator"],len(x["half_rows"])) != (N,M,DEN,N//2+1):
        raise ValueError("invalid row artifact contract")
    rows = []
    for c, (offset, *inside) in enumerate(x["half_rows"]):
        if (type(offset) is not int or not inside or not 0 <= offset <= M
                or offset + len(inside)>M+1 or any(type(w) is not int or w<0 for w in inside)
                or sum(inside)!=DEN):
            raise ValueError("invalid integer probability row")
        row = (0,)*offset+tuple(inside)+(0,)*(M+1-offset-len(inside))
        if any(w and (b>c or M-b>N-c) for b,w in enumerate(row)):
            raise ValueError("row requests missing original payloads")
        rows.append(row)
    if rows[-1] != rows[-1][::-1]:
        raise ValueError("central row must reflect exactly")
    rows.extend(x[::-1] for x in rows[-2::-1])
    digest = hashlib.sha256(b"".join(struct.pack(">Q",w) for r in rows for w in r)).hexdigest()
    if digest != ROW_SHA:
        raise ValueError(f"unrecognized pinned table SHA: {digest}")
    return tuple(rows), digest


@lru_cache(maxsize=1)
def cumulative_rows():
    rows, _ = load_rows()
    return tuple(tuple(accumulate(r)) for r in rows)


def sampler_marked(label):
    """Return 128 ordered, distinct original rows. No fitted source input."""
    cdfs = cumulative_rows()
    def sample(draw_row,rng=None):
        rng = SystemRandom() if rng is None else rng
        by_label = [[],[]]
        for _ in range(N):
            row = draw_row()
            x = label(row)
            if type(x) is not int or x not in (0,1):
                raise ValueError("nonbinary provider")
            by_label[x].append(row)
        j = bisect_right(cdfs[len(by_label[1])], rng.getrandbits(32))
        order = [1]*j+[0]*(M-j)
        rng.shuffle(order)
        return tuple(by_label[b].pop() for b in order)
    return sample


def sampler():
    return sampler_marked(lambda bit:bit)


def run_paid(block64,label=None,rng=None,counters=None):
    """Live and replay use the same five exclusively billed 64-row refills."""
    from binary_alt_independent_runtime import PaidRows64
    draw = PaidRows64(block64)
    sample = sampler() if label is None else sampler_marked(label)
    result = sample(draw,rng)
    assert draw.logical==draw.physical==N
    if counters is not None:
        counters.update(physical_paid=draw.physical,logical_rows=draw.logical)
    return result


def smoke():
    """Forced count coverage and provenance, never evidence of target fidelity."""
    for c in range(N+1):
        source = [(int(i<c),i) for i in range(N)]
        used = 0
        def burst():
            nonlocal used
            out = source[used:used+64]
            used += len(out)
            return out
        score = {}
        out = run_paid(burst,lambda row:row[0],Random(c),score)
        assert len(out)==len(set(out))==M and set(out)<=set(source)
        assert score["physical_paid"]==score["logical_rows"]==used==N
    return N+1


def certify():
    rows, digest = load_rows()
    sparse = [tuple((b,w) for b,w in enumerate(r) if w) for r in rows]
    xn,yn = [comb(N,k) for k in range(N+1)],[comb(M,k) for k in range(M+1)]
    worst = 0,0
    d = 8000
    for k in range(d//5,d//2+1):
        a,b = bin_interval(N,S*k//d,ceil(S*k,d),xn)
        ql,qu = q_interval(k,d)
        q0,q1 = bin_interval(M,ql,qu,yn)
        lo,hi = [0]*(M+1),[0]*(M+1)
        for c,r in enumerate(sparse):
            for j,w in r:
                lo[j] += a[c]*w//DEN
                hi[j] += ceil(b[c]*w,DEN)
        worst = max(worst,(sum(max(h-a,b-l) for l,h,a,b in zip(lo,hi,q0,q1)),k))
    # For n Bernoulli samples, ||Law_n''||_1 <= sqrt(2n(n-1))/v.
    # The first derivative <= sqrt(n/v). A stochastic row map contracts
    # both bounds. Chain rule for target q(p); q ranges from 1/9 to 8/9.
    # Exactly the same finite-burst domain and derivative bound as the
    # registered non-skew 320-row control, independent of the kernel.
    v,w = Fraction(4,25),Fraction(8,81)
    L = Fraction(3,8)/v
    Q = Fraction(3,8)*(Fraction(3,2)*Fraction(7,9)+Fraction(3,5))/v**2
    assert M/w<37**2 and Fraction(142,100)**2>2
    assert Fraction(142,100)*(N/v+L**2*M/w)+37*Q < 16000
    grid = Fraction(worst[0],2*S)
    # On each cell use linear interpolation of the signed law, then
    # halve the l1 interpolation penalty to obtain total variation.
    uniform = grid+Fraction(16000,16*d*d)
    assert uniform < Fraction(1,1000)
    up = lambda x: ceil(x.numerator*10**12,x.denominator)/10**12
    return {"raw":N,"physical_bursts":5,"outputs":M,"order":"uniform_given_count",
            "distinct_original_payloads":True,"source_interval":[.2,.8],
            "fixed_point_bits":512,"row_sha256":digest,"grid_points_half":2401,
            "mesh":"1/8000","grid_worst_p":worst[1]/d,"grid_tv_upper":up(grid),
            "full_ordered_marked_TV_upper":up(uniform)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument("--emit-proposal",action="store_true")
    modes.add_argument("--smoke",action="store_true")
    args = ap.parse_args()
    if args.emit_proposal:
        print(json.dumps(emit_proposal(),separators=(",",":")))
    else:
        print(json.dumps({"checked_source_counts":smoke()} if args.smoke else certify(),
                         indent=2,sort_keys=True))
