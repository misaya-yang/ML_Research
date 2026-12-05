"""Unknown binary alpha=11/4, 32 marked outputs, no discarded support pilot."""
import argparse
from collections import defaultdict
from fractions import Fraction as F
import hashlib
import json
from math import comb
from pathlib import Path
from random import Random, SystemRandom

from rational_275_escort_32 import (
    A, B, M, H as DEN0, bit, build, fourth_bounds, pick, poly, root,
    root_hi2, scalar, serial_fair_early_upper,
)

N, ELL, EARLY = 256, 28, 88
D = comb(N, EARLY)
H = D * DEN0
TABLE = Path(__file__).with_name("RATIONAL_275_PREFIX_32_TABLE.json")
PIN = "b311720abdf7f4c0d13131e400cecd520a345d750d842660d5f536e9ff0d7151"


def reserve(c):
    """Same-count hypergeometric lift of first 88 all zero / all one."""
    return DEN0 * comb(N-c,EARLY), DEN0 * comb(c,EARLY)


def residual_columns(rows):
    x, y = poly(B,N,ELL), poly(A,M,ELL)
    cols = [[H * comb(M,b) * e for e in x] for b in range(M+1)]
    for c,b,w in rows:
        assert 0 <= c <= N and 0 <= b <= M and w > 0
        k = B*c-A*b
        assert k >= 0 and B*(N-c) >= A*(M-b)
        u = w * comb(N,c)
        for j,v in enumerate(y):
            cols[b][k+j] -= u*v
    return cols


def build_table():
    fixed = []
    for c in range(N+1):
        a,z = reserve(c)
        if a:
            fixed.append((c,0,a))
        if z:
            fixed.append((c,M,z))
    e = residual_columns(fixed)
    assert all(min(row) >= 0 for row in e)
    raw, late = defaultdict(list), defaultdict(list)
    for c,b,w in build(N,ELL):
        raw[c].append((b,w*D))
    for c,row in raw.items():
        capacity = H - sum(reserve(c))
        use = sum(w for _,w in row)
        for b,w in row:
            w = w*capacity//max(capacity,use)
            if w:
                late[b].append((c,w))
    y = poly(A,M,ELL)
    out = []
    for b,row in late.items():
        sub = [0] * len(e[b])
        for c,w in row:
            k = B*c-A*b
            z = w*comb(N,c)
            for j,v in enumerate(y):
                sub[k+j] += v*z
        s = min([F(1)] + [F(r,v) for r,v in zip(e[b],sub) if v])
        for c,w in row:
            f = int(w*s)
            if f:
                out.append((c,b,f))
    return sorted(out)


class PrefixExact275:
    def __init__(self):
        raw = TABLE.read_bytes()
        if hashlib.sha256(raw).hexdigest() != PIN:
            raise ValueError("wrong power-11/4 prefix-exact fixture")
        self.rows = tuple(tuple(x) for x in json.loads(raw))
        fixed = [(c,b,w) for c in range(N+1) for b,w in zip((0,M),reserve(c)) if w]
        self.coeff = residual_columns((*fixed,*self.rows))
        assert all(min(v) >= 0 for v in self.coeff)
        self.weights = [sum(reserve(c)) for c in range(N+1)]
        self.by_count = defaultdict(list)
        for c,b,w in self.rows:
            self.by_count[c].append((b,w))
            self.weights[c] += w
        assert max(self.weights) <= H

    def run(self, source, rng=None, stats=None):
        rng = SystemRandom() if rng is None else rng
        used = 0
        def draw():
            nonlocal used
            v = bit(source)
            used += 1
            return v
        c = sum(draw() for _ in range(EARLY))
        if c in (0,EARLY):
            b = 0 if c == 0 else M
            route = "certain-unanimous-prefix"
        else:
            c += sum(draw() for _ in range(N-EARLY))
            b = pick(self.by_count[c],H-sum(reserve(c)),rng)
            route = "late-fast"
            if b is None:
                a = sum(scalar(draw,rng) for _ in range(M))
                u = sum(root(draw,rng) for _ in range(ELL))
                k = B*c+A*a+u
                vals = [self.coeff[b][k-A*b] if 0 <= k-A*b < len(self.coeff[b]) else 0
                        for b in range(M+1)]
                if not sum(vals):
                    raise AssertionError("exact residual could not account for a native event")
                b = pick(list(enumerate(vals)),sum(vals),rng)
                route = "exact-repair"
        w = [0]*(M-b) + [1]*b
        rng.shuffle(w)
        if stats is not None:
            stats.update(logical=used,route=route)
        return tuple(w)

    def run_marked(self, source, label, rng=None, stats=None):
        marks = ([],[])
        def draw():
            r = source()
            b = label(r)
            if type(b) is not int or b not in (0,1):
                raise ValueError("opaque binary input required")
            marks[b].append(r)
            return b
        return tuple(marks[b].pop() for b in self.run(draw,rng,stats))


def fixture(rows):
    return (json.dumps(rows,separators=(",",":"))+"\n").encode()


def audit():
    from binary_alt_independent_audit import bound_interval
    x = PrefixExact275()
    assert fixture(build_table()) == TABLE.read_bytes()
    s = F(sum(comb(N,c)*w for c,w in enumerate(x.weights)),H*2**N)
    early = F(2,2**EARLY)
    root4 = root_hi2()[1]
    raw_fair = M*(2+4*root4**3)
    paid = 256 - 128*early + (1-s)*(raw_fair+2*ELL+63)
    direct = serial_fair_early_upper()
    paid_direct = 64*(1+sum(1-v for v in direct.values()))
    success_band,_ = bound_interval(x.weights,H,9,11,20)
    f, g = F(9,20), F(11,20)
    _, fhi = fourth_bounds(f)
    _, ghi = fourth_bounds(g)
    zlo,_ = fourth_bounds(F(1,2))
    raw_band = M*(2+f*fhi**3+g*ghi**3)/(zlo**3/2)
    band_paid = 256+(1-success_band)*(raw_band+ELL/f+63)
    restored = defaultdict(int)
    for k in range(256):
        rng = Random(k)
        src = Random(900+k)
        t = iter(range(1<<22))
        p = 0. + (k%17)/16
        stats={}
        out = x.run_marked(lambda:(next(t),int(src.random()<p)), lambda z:z[1],rng,stats)
        assert len(out)==len({i for i,b in out})==M
        assert all(0<=i<stats["logical"] for i,b in out)
        if p in (0,1):
            assert stats=={"logical":EARLY,"route":"certain-unanimous-prefix"}
            assert all(b==p for _,b in out)
        restored[stats["route"]]+=1
    assert min(restored.values())>0 and len(restored)==3
    assert paid < F(26165,100) and s > F(9858,10000)
    return {"pending_fast_rows":len(x.rows), "checked_nonnegative_coefficients":sum(map(len,x.coeff)),
            "fair_by_256":float(s),"fair_rounded_paid_upper":float(paid),
            "fair_scalar_by_256_upper":float(direct[256]),"fair_scalar_rounded_paid_lower":float(paid_direct),
            "band_by_256_lower":float(success_band),"band_rounded_paid_upper":float(band_paid),
            "deterministic_raw_optimum":EARLY,"deterministic_rounded_optimum":128,
            "paths":dict(restored), "table_sha256":PIN}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-table", type=Path)
    a = p.parse_args()
    if a.write_table:
        a.write_table.write_bytes(fixture(build_table()))
    else:
        print(json.dumps(audit(),indent=2,sort_keys=True))
