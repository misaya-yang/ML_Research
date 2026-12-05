#!/usr/bin/env python3
"""Finite CPU frontiers for the Gaussian count-control; no Monte Carlo or GPU.

Labels of the output are exchangeable, so numeric count TV is whole-word TV.
This is a transparently crude comparator, not a uniform certified TV bound.
"""
from math import comb, erfc, exp, log, sqrt
import argparse, json

ALPHA = 1.5
M = 128
CAP = 224
PANEL = (.20, .23, .26, .29, .35, .40, .50, .60, .65, .71, .74, .77, .80)


def power(p):
    a, b = p**ALPHA, (1-p)**ALPHA
    return a/(a+b)


def coeff(n, p):
    return [comb(n,k) * p**k * (1-p)**(n-k) for k in range(n+1)]


def table(n, m, gaussian):
    result=[]
    for c in range(n+1):
        x=(c + .5)/(n+1)
        y=power(x)
        v, w=x*(1-x), y*(1-y)
        if not gaussian:
            result.append(coeff(m, y))
            continue
        g=ALPHA*w/v
        curvature=g*(ALPHA*(1-2*y)-(1-2*x))/v
        # First-order correction of smoothed input and nonlinear plug-in means.
        y0=y + (g*(x-.5)-.5*curvature*v)/n
        sd=sqrt(max(.25,m*w-m*m*g*g*v/n))
        cdf=[.5*erfc((m*y0-b-.5)/(sqrt(2)*sd)) for b in range(m)]
        result.append([v-u for u,v in zip([0.]+cdf,cdf+[1.])])
    return result


def tv(p, n, m, kernel):
    weights=coeff(n,p); ref=coeff(m,power(p))
    return .5*sum(abs(sum(w*r[b] for w,r in zip(weights,kernel))-a)
                   for b,a in enumerate(ref))


def exact_upper(p, n, m, g, eta):
    a=-eta*g
    omega=eta/(1+eta)
    def cumul(q,z):
        return log(1-q+q*exp(z))
    q=power(p)
    U=omega*cumul(p,g)+(1-omega)*cumul(p,a)
    V=omega*cumul(q,ALPHA*g)+(1-omega)*cumul(q,ALPHA*a)
    return min(1.,exp(n*U-m*V))


def numeric_demo():
    f=table(CAP,M,True)
    g=table(CAP,M,False)
    rows=[]
    for p in PANEL:
        rows.append({"p":p,"count_corrected_tv":tv(p,CAP,M,f),
                     "plug_in_binomial_tv":tv(p,CAP,M,g)})
    return {"alpha":ALPHA,"outputs":M,"raw_cap":CAP,
        "independent_numeric_float_count_tv":rows,
        "exact_delivery_upper_at_p80_with_admissible_two_tilts":exact_upper(.8,CAP,M,-log(16),.25)}
    

# Frozen native-like 3x64 budget, still an analytic bit-oracle test.
# Float is only used to *choose* a stochastic control, never to check
# the TV of the final rational rows below.
def three_burst_row_weights():
    from hashlib import sha256
    from struct import pack
    n,m=192,128
    denom=2**32
    W=[]
    for row in table(n,m,True):
        r=[int(v*denom) for v in row]
        # Whole-integer tail fill is part of the fixed policy, not rounding
        # on a function of p. Use the most probable cell deterministically.
        r[max(range(m+1),key=lambda j:row[j])]+=denom-sum(r)
        assert min(r)>=0 and max(r)<denom and sum(r)==denom
        W.append(r)
    digest=sha256(b"".join(pack(">I",v) for r in W for v in r)).hexdigest()
    assert digest=="fe2707cbcf2c8b9a555d73a93fb73bc68a0daf5ae062b344c2f326878dbf322d"
    return W,digest


def three_burst_output(rows, draw_bit, rng):
    """Use fixed compiled counts; private rng is an ordinary Random-like source."""
    n,m=192,128
    tape=[draw_bit() for _ in range(n)]
    if any(type(v) is not int or v not in (0,1) for v in tape):
        raise ValueError("not billed IID bit values")
    j=rng.getrandbits(32)
    for b,w in enumerate(rows[sum(tape)]):
        if j<w:
            word=[1]*b+[0]*(m-b)
            rng.shuffle(word)
            return word
        j-=w
    raise AssertionError("row probability is not normalized")


def certified_three_burst():
    from math import isqrt
    from fractions import Fraction

    n,m=192,128
    denom,qden=2**32,2**40
    W,digest=three_burst_row_weights()

    def weights(k,a,b):
        return [comb(k,j)*a**j*(b-a)**(k-j) for j in range(k+1)]
    den1=10000**n*denom
    den2=qden**m
    cols=list(zip(*W))
    # Directed TV after the target's q enclosure is charged explicitly.
    # q rational truncation <= 2/qden on this grid, so product TV correction
    # by elementary independent coupling <= 2m/qden.
    worst_num,worst_a=0,None
    for a in range(7700,8301):
        w=weights(n,a,10000)
        # approximate a^(3/2) and (b-a)^(3/2) with error < 2^-64 each.
        r=isqrt(a**3 << 128); s=isqrt((10000-a)**3 << 128)
        assert min(r,s)>qden
        q=(qden*r)//(r+s)
        v=weights(m,q,qden)
        total=sum(abs(sum(x*y for x,y in zip(w,col))*den2-z*den1)
                  for col,z in zip(cols,v))
        if total>worst_num:
            worst_num,worst_a=total,a
    grid=Fraction(worst_num,2*den1*den2)+Fraction(2*m,qden)
    # |TV'| <= .5 sqrt(n/v(p)) + .5 alpha sqrt(m v(q))/v(p) < 40:
    # v(p)>=.1411 and q(.77)>.85 hence v(q)<.1275.
    assert Fraction(77,23)**3>Fraction(17,3)**2
    assert Fraction(n,1)/Fraction(1411,10000)<Fraction(369,10)**2
    assert Fraction(9,16)*m*Fraction(1275,10000)/Fraction(1411,10000)**2<Fraction(215,10)**2
    assert Fraction(369,20)+Fraction(215,10)<40
    assert grid+Fraction(40,20000)<Fraction(25,1000)
    # At p=4/5 exact two-tilt deadline bound, raised to the fifth power.
    # Rational sqrt2 lower makes the bound conservative.
    assert Fraction(7071,5000)**2<2
    powered=(Fraction(1,4)**n*Fraction(9,5)**(4*n)
             /(Fraction(1,8)**m*((1+16*Fraction(7071,5000))/9)**(4*m)))
    assert powered<Fraction(1,5000)**5
    def upper_decimal(f,k=10**12):
        return (-(-f.numerator*k//f.denominator))/k
    return {"cap":n,"outputs":m,"grid_points":601,
        "max_grid_p":worst_a/10000,"max_grid_tv_upper":upper_decimal(grid),
        "interval_tv_upper":upper_decimal(grid+Fraction(40,20000)),
        "row_table_sha256":digest,
        "exact_timely_delivery_upper_at_p80":.0002}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--certified-three-burst",action="store_true")
    a=ap.parse_args()
    print(json.dumps(certified_three_burst() if a.certified_three_burst else numeric_demo(),
                     sort_keys=True,indent=2))
