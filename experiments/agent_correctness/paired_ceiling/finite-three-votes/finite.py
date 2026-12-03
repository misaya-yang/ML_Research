"""Exact three-vote rule. Parameters a,b,c,h are signed advantages, not accuracies."""

from fractions import Fraction as F
from itertools import product
import json


def moment_range(a, b):
    if a == 1:
        return F(1), F(1)
    return -b+(a+b)**2/(1+a), b-(a-b)**2/(1-a)


def plan(a, b, c, h_low, h_high):
    a, b, c, h_low, h_high = map(F, (a, b, c, h_low, h_high))
    if not (0 <= a <= 1 and a*a <= b <= 1 and 0 <= c <= 1):
        raise ValueError("infeasible moments or source mean")
    p = (1+3*b)/4
    q = 1-p
    lo, hi = max(h_low, 0, c-p), min(h_high, q, c)
    if lo > hi:
        raise ValueError("infeasible band calibration")
    L, U = moment_range(a, b)
    u = lambda m: (3*a+m)/4
    s = lambda m: 3*(a-m)/4
    values = {"external": c, "majority": (3*a-U)/2, "random_pair": a+2*lo/3,
              "self_on_unanimity": u(L)+lo, "external_on_unanimity": c-hi+s(U)}
    rule = max(values, key=values.get)
    D = values[rule]
    h = max(lo, c+s(U)-D)
    m = max(L, 3*a-2*D, a-4*(D-c+h)/3)
    m = max(-3*a, min(a, m))
    assert lo <= h <= hi and L <= m <= U
    assert max(abs(u(m)), c-h) + max(abs(s(m)), h) == D
    return {"rule": rule, "values": values, "advantage": D, "accuracy": (1+D)/2,
            "worst_m": m, "worst_h": h}


def select(votes, external, rule, rng):
    """rng supplies a private random sample of a pair, independent of the source."""
    if len(votes) != 3 or any(x not in (-1, 1) for x in (*votes, external)):
        raise ValueError("three signed votes and one signed source required")
    majority = 1 if sum(votes) > 0 else -1
    unanimous = abs(sum(votes)) == 3
    if rule == "random_pair":
        i, j = rng.sample(range(3), 2)
        return votes[i] if votes[i] == votes[j] else external
    return {"majority": majority, "external": external,
            "self_on_unanimity": majority if unanimous else external,
            "external_on_unanimity": external if unanimous else majority}[rule]


def two_point(a, x, y):
    if x == y:
        assert x == a
        return {a: F(1)}
    return {x: (y-a)/(y-x), y: (a-x)/(y-x)}


def latent(a, b, m):
    if a == 1:
        return {F(1): F(1)}
    L, U = moment_range(a, b)
    l = two_point(a, F(-1), (a+b)/(1+a))
    u = two_point(a, (a-b)/(1-a), F(1))
    weight = (m-L)/(U-L) if U != L else F(0)
    out = {t: (1-weight)*l.get(t, 0)+weight*u.get(t, 0) for t in l.keys() | u.keys()}
    assert min(out.values()) >= 0
    assert [sum(v*t**k for t,v in out.items()) for k in range(4)] == [1,a,b,m]
    return out


def bayes_upper(a, b, c, result):
    """Integrate the full ordered transcript under a feasible least-favourable law."""
    h = result["worst_h"]
    p = (1+3*b)/4
    law = latent(a,b,result["worst_m"])
    cells = {}
    for truth in (-1,1):
        for votes in product((-1,1), repeat=3):
            for w in (-1,1):
                mass = F(0)
                for t,prob in law.items():
                    z = prob/2
                    for x in votes:
                        z *= (1+x*truth*t)/2
                    if not z:
                        continue
                    reliability = (c-h)/p if abs(sum(votes))==3 else h/(1-p)
                    mass += z*(1+w*truth*reliability)/2
                cells.setdefault((votes,w), {})[truth] = mass
    assert sum(sum(x.values()) for x in cells.values())==1
    # Exercise select itself, with all three choices of the private pair.
    class Pair:
        def __init__(self, i, j):
            self.indices = (i,j)
        def sample(self, choices, size):
            assert list(choices)==[0,1,2] and size==2
            return self.indices
    if result["rule"]=="random_pair":
        seeds = [Pair(0,1),Pair(0,2),Pair(1,2)]
    else:
        seeds = [None]
    actual = sum((r[1]-r[-1])*select(votes,w,result["rule"],rng)
                 for rng in seeds for (votes,w),r in cells.items()) / len(seeds)
    assert actual == result["advantage"]
    return sum(abs(x[1]-x[-1]) for x in cells.values())


def fixed_band_minimum(a, b, c, h):
    """Independent 1D check by enumerating the breakpoints of the absolute values."""
    L, U = moment_range(a,b)
    x = c-h
    points = [L,U, -3*a+4*x, -3*a-4*x, a-4*h/3, a+4*h/3]
    return min(max(abs(3*a+m)/4,x)+max(3*abs(a-m)/4,h) for m in points if L<=m<=U)


def precommitted_feasible(a,b,c,lo,hi):
    """Is there any precommitted source independent of the vote draws given H,T?"""
    a,b,c,lo,hi = map(F,(a,b,c,lo,hi))
    if not (0 <= a <= 1 and a*a <= b <= 1 and 0 <= c <= 1):
        return False
    p, q = (1+3*b)/4, 3*(1-b)/4
    lo, hi = max(lo,0,c-p), min(hi,q,c)
    if lo>hi:
        return False
    plus, minus = (1+c)/2, (1-c)/2
    zmin = max(F(0), b-minus, (b+c-4*hi/3)/2)
    zmax = min(b, plus, (b+c-4*lo/3)/2)
    if zmin>zmax:
        return False
    z = max(zmin, min(zmax, plus*b))
    one, two = plus*z, minus*(b-z)
    gap = a*a-one-two
    return gap<=0 or gap**2 <= 4*one*two


def checks():
    checked = 0
    for a in (F(0),F(1,8),F(1,4),F(1,2),F(3,4),F(1)):
        for b in sorted({a*a, (a*a+a)/2, a, (1+a)/2, F(1)}):
            p = (1+3*b)/4
            for c in (F(0),F(1,8),F(5,16),F(1,2),F(3,4),F(1)):
                natural = max(F(0),c-p), min(c,1-p)
                calibrated = (1-p)*c
                assert precommitted_feasible(a,b,c,calibrated,calibrated)
                middle = sum(natural)/2
                for lo,hi in set((natural,(natural[0],middle),(middle,natural[1]),(middle,middle))):
                    result = plan(a,b,c,lo,hi)
                    h = result["worst_h"]
                    assert result["advantage"] == fixed_band_minimum(a,b,c,h)
                    assert result["advantage"] == bayes_upper(a,b,c,result)
                    if precommitted_feasible(a,b,c,lo,hi):
                        v = result["values"]
                        assert v["external_on_unanimity"] <= max(v["majority"],v["external"])
                    checked += 1
    example = plan(F(1,4),F(1,8),F(5,16),F(1,32),F(1,16))
    assert example["rule"]=="external_on_unanimity" and example["advantage"]==F(23,64)
    assert not precommitted_feasible(F(1,4),F(1,8),F(5,16),F(1,32),F(1,16))
    a,b,c = F(1,2),F(2,5),F(1,2)
    h = 3*(1-b)*c/4
    usual = plan(a,b,c,h,h)
    assert usual["rule"]=="random_pair" and usual["accuracy"]==F(33,40)
    return {"parameter_cases":checked, "equal_band_example":usual, "reverse_gate_observational_example":example,
            "independent_fixed_source_necessary_h_lower_in_reverse_example":F(3,4)*(F(5,16)-F(1,8)),
            "reverse_example_improvement_over_monotone_accuracy":(F(23,64)-F(31,96))/2}


if __name__ == "__main__":
    print(json.dumps(checks(), default=str, sort_keys=True, indent=2))
