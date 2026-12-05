"""Complete the fixed WIDTH6 binary alpha=3/2 fast map with an exact residual.

Every public sampling entry takes a callback for fresh IID raw p bits.
Unknown p is never queried or estimated. The optional certificates and analytic
oracle in binary_residual_audit.py are not used by the runtime.
"""
from math import comb
from random import SystemRandom
from binary_exact_fast_runtime import BinaryFast

# Multiplier: (1+t)^ELL (1+t^2)^S where t=sqrt(p/(1-p)).
ELL = 16
S = 6000


def mul_binom(base, r, power):
    """Multiply by (1+t^r)^power. Low degree direct integer convolution."""
    if power == 0:
        return base
    out = [0] * (len(base) + r * power)
    for j in range(power + 1):
        h = comb(power, j)
        off = j*r
        for i, a in enumerate(base):
            out[off+i] += h*a
    return out


def product_coeff(factors):
    """Integer coefficients of prod_(r,v) (1+t^r)^v, by ND'=LD.

    Each individual factor has duplicate-free r; logarithmic differentiation
    gives a bounded-width recurrence even when v is many thousands.
    """
    grouped = {}
    for r, v in factors:
        if v:
            grouped[r] = grouped.get(r, 0)+v
    d = sum(r*v for r,v in grouped.items())
    den = [1]
    for r in grouped:
        den = mul_binom(den, r, 1)
    num = [0]*(max(1,len(den)-1))
    for r,v in grouped.items():
        other = [1]
        for j in grouped:
            if j != r:
                other = mul_binom(other, j, 1)
        for i, h in enumerate(other):
            num[r-1+i] += h*r*v
    a = [1]
    for k in range(d//2):
        val = 0
        for j, h in enumerate(num):
            if j <= k:
                val += h*a[k-j]
        for j in range(1, min(k+2,len(den))):
            val -= den[j]*(k-j+1)*a[k-j+1]
        q, rem = divmod(val,k+1)
        if rem:
            raise AssertionError("noninteger logarithmic derivative recurrence")
        a.append(q)
    return a + (a[-2::-1] if not d%2 else a[::-1])


def _bit(sample_bit):
    x = sample_bit()
    if x not in (0,1):
        raise ValueError("binary IID oracle required")
    return int(x)


def root_match(label, draw, rng):
    # Sibuya(1/2) independent private cutoff, lazily sampled.
    j = 1
    while True:
        if draw() == label:
            return True
        if rng.randrange(2*j) == 0:
            return False
        j += 1


def powered_bit(draw, rng, source_exponent):
    # exponent = source exponent 0 or 1, plus 1/2.
    while True:
        label = draw() if source_exponent == 1 else rng.randrange(2)
        if root_match(label, draw, rng):
            return label


class BinaryResidual:
    """Two-stage exact sampler. Each instance loads the certified signed table."""
    def __init__(self, ell=ELL, s=S, fast=None):
        if min(ell,s) < 0:
            raise ValueError("negative multiplier degree")
        self.fast = BinaryFast() if fast is None else fast
        self.ell, self.s = ell, s
        n, m, h = self.fast.n,self.fast.m,self.fast.den
        self.a = product_coeff([(1,ell),(2,n+s)])
        self.b = product_coeff([(1,ell),(2,s),(3,m)])
        self.colweights = [[] for _ in range(m+1)]
        for c, row in self.fast.rows.items():
            ch = comb(n,c)
            for b,w in row:
                self.colweights[b].append((2*c,w*ch))
        self.target = [h*comb(m,b) for b in range(m+1)]
        self.audited = (ell,s) == (ELL,S) and fast is None

    def weights(self, k):
        # H times unnormalized nonnegative integers; huge common denominator
        # cancels. Nondefault multipliers need independent certification.
        out = []
        for b, terms in enumerate(self.colweights):
            j=k-3*b
            if not 0 <= j < len(self.a):
                val = 0
            else:
                val = self.target[b]*self.a[j]
            for shift,h in terms:
                l=k-shift
                if 0 <= l < len(self.b):
                    val-=h*self.b[l]
            out.append(val)
        return out

    def run(self, sample_bit, rng=None, counters=None):
        if not self.audited:
            raise ValueError("nondefault multiplier/kernel needs a global certificate")
        rng = rng if rng is not None else SystemRandom()
        raw = 0
        raw_ones = 0
        def draw():
            nonlocal raw,raw_ones
            z=_bit(sample_bit)
            raw += 1; raw_ones += z
            return z
        x = self.fast.run(draw,rng)
        outcome = "fast"
        if x is None:
            # C in the failed attempt has the required tilted conditional law.
            # Replacing it by an independent Bin(n,p) is wrong.
            c = raw_ones
            a = sum(powered_bit(draw,rng,1) for _ in range(self.fast.m))
            v = sum(draw() for _ in range(self.s))
            u = sum(powered_bit(draw,rng,0) for _ in range(self.ell))
            k = 2*c+3*a+2*v+u
            w = self.weights(k)
            if min(w)<0 or sum(w)<=0:
                raise AssertionError("uncertified/zero failure-column")
            z = rng.randrange(sum(w))
            for b,g in enumerate(w):
                if z<g:break
                z-=g
            order=[1]*b+[0]*(self.fast.m-b)
            rng.shuffle(order)
            x=tuple(order)
            outcome="residual"
        if counters is not None:
            counters.update(raw=raw, route=outcome)
        return x

    def run_marked(self, sample_row, label, rng=None, counters=None):
        """Optionally return distinct input payloads for every target label.

        Only the binary labels enter sampling decisions; an original row
        selected among that label's distinct positions retains its iid mark
        law conditional on the label. No extra paid raw draws are needed.
        """
        rng = rng if rng is not None else SystemRandom()
        pools = [[],[]]
        def bit():
            row=sample_row(); z=label(row)
            if z not in (0,1):raise ValueError("nonbinary label")
            z=int(z); pools[z].append(row); return z
        dest=self.run(bit,rng,counters)
        for z in (0,1):
            if dest.count(z)>len(pools[z]): raise AssertionError("occupancy certificate violated")
            rng.shuffle(pools[z])
        return tuple(pools[z].pop() for z in dest)
