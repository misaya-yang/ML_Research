"""Independent checks for fixed-order Wald gates, with exact and multiprecision arithmetic."""

from decimal import Decimal, localcontext
from fractions import Fraction as F
from functools import lru_cache
from math import factorial
from itertools import combinations, combinations_with_replacement

import mpmath as mp


def exact_wald(probs, order):
    """Propagate counts and the whole vector of terminal gate probabilities."""
    @lru_cache(None)
    def solve(counts):
        if max(counts) == order:
            return F(0), tuple(F(c, order) for c in counts)
        length = F(1)
        wins = [F(0)] * len(counts)
        for i, mass in enumerate(probs):
            after = list(counts)
            after[i] += 1
            cost, coins = solve(tuple(after))
            length += mass * cost
            for j, probability in enumerate(coins):
                wins[j] += mass * probability
        return length, tuple(wins)
    length, wins = solve((0,) * len(probs))
    assert wins == tuple(length * p / order for p in probs)
    return length


def uniform_square_mean(size):
    survival = F(1)
    mean = survival
    for already_seen in range(size):
        survival *= F(size - already_seen, size)
        mean += survival
    return mean


def exact_checks():
    cases = labels = 0
    for nlabels in (1, 2, 3, 4):
        for weights in combinations_with_replacement(range(1, 4), nlabels):
            probs = tuple(F(q, sum(weights)) for q in weights)
            for order in range(1, 5):
                exact_wald(probs, order)
                cases += 1
                labels += nlabels
    print(f'Wald DP: {cases} distributions/orders, {labels} exact identities.')
    size = 256
    mu = uniform_square_mean(size)
    # Rigorous rational inequality, avoiding any reliance on rounded roots.
    threshold = 10 * (F(1, 4) + F(11, 4 * size)) - 2
    assert 8 * mu / size > threshold**4
    # In fact, the ratio to the strengthened score certificate exceeds 11.1109.
    sharper = F(111109, 10000) * (F(1, 4) + F(11, 4 * size)) - 2
    assert 8 * mu / size > sharper**4
    with localcontext() as ctx:
        ctx.prec = 60
        mu_d = Decimal(mu.numerator) / Decimal(mu.denominator)
        ratio_R = 2 + (8 * mu_d / size).sqrt().sqrt()
        print('P4 uniform N=256; proposal cost bounded below by integer witness:')
        print(f'  mu_2 = {mu_d:.18f}')
        print(f'  Wald/R >= {ratio_R:.18f}')
        print(f'  Wald/(delta R) >= {4 * ratio_R:.18f}')
        print(f'  Wald/(delta R+alpha) >= {ratio_R / (Decimal(1)/4+Decimal(11)/(4*size)):.18f}')

    size = 2048
    mu = uniform_square_mean(size)
    reference = F(1, 4) + F(11, 4*size)
    assert 8*mu/size > (F(106949, 10000)*reference - 2)**4
    assert 27 * size**2 < (size*reference)**3
    with localcontext() as ctx:
        ctx.prec = 45
        mu_d = Decimal(mu.numerator)/Decimal(mu.denominator)
        print('P4 uniform N=2048: Wald / all three repository certificates >=',
              (2+(8*mu_d/size).sqrt().sqrt())/(Decimal(1)/4+Decimal(11)/(4*size)))


def square_checks():
    # e^2 exceeds every Taylor partial sum. The elementary pi upper bound
    # 3.1416 also follows here from Machin's identity and alternating sums.
    e2_lower = sum((F(2)**j)/factorial(j) for j in range(14))
    assert 1/e2_lower < F(135336, 10**6)
    def atan_partial(inv, last):
        return sum(F((-1)**j, (2*j+1)*inv**(2*j+1)) for j in range(last+1))
    pi_upper = 16*atan_partial(5, 6) - 4*atan_partial(239, 1)
    assert pi_upper < F(31416, 10000)
    rho_upper = (1+F(135336, 10**6))/2
    B_upper = F(15, 4)+pi_upper*rho_upper**2/(2*(1-rho_upper))
    bb=F(4921,1000)
    assert B_upper < bb
    z=F(5562,10000)
    assert 4*(2+F(7,4)*bb*z) < F(2717,100)
    assert bb/(11*z**7) < F(2717,100)
    # For each small catalogue law, enumerate the blocks resulting from repeated labels.
    number = 0
    for nlabels in range(1, 6):
        for weights in combinations_with_replacement(range(1, 4), nlabels):
            law = [F(x, sum(weights)) for x in weights]
            blocks = {}
            def visit(sequence, probability):
                seen = frozenset(sequence)
                for i, mass in enumerate(law):
                    if i in seen:
                        key = (seen, seen-{i})
                        blocks[key] = blocks.get(key, F(0)) + probability*mass
                    else:
                        visit(sequence+(i,), probability*mass)
            visit((), F(1))
            assert sum(blocks.values()) == 1
            seen = [sum(v for (ss, _),v in blocks.items() if i in ss) for i in range(nlabels)]
            nonwinner = [sum(v for (_, aa),v in blocks.items() if i in aa) for i in range(nlabels)]
            # 1.5707 < pi/2. The stronger numerical threshold is only a check on this catalogue.
            assert sum(x*y for x,y in zip(seen,nonwinner)) < F(15707,10000)
            assert sum(v*w for (s1,_),v in blocks.items() for (_,a2),w in blocks.items()
                       if not (s1 & a2)) >= F(1,8)
            for i,j in combinations(range(nlabels),2):
                assert sum(v for (_,aa),v in blocks.items() if i in aa or j in aa) < F(56766,100000)
            number += 1
    print(f'CFTP: exact enumeration of {number} finite laws; rational B<4.921 and U/L<27.17 certificates passed.')


def shape_and_gate(alpha_frac, order, exponent):
    """Use the integer witness mu_k as proposal lower bound, not a fitted sampler."""
    k = int(alpha_frac)
    alpha = mp.mpf(alpha_frac.numerator) / alpha_frac.denominator
    beta = alpha - k
    s = alpha - 1
    a = mp.mpf(10) ** (-exponent)
    dust_count = int(mp.nint(mp.mpf(10) ** int(exponent * (alpha_frac - 1) / (alpha_frac - 2))))
    dust_mass = (1 - a) / dust_count

    def moment(power):
        return a**power + dust_count * dust_mass**power

    def mu_power(r):
        if r == 1:
            return mp.mpf(1)
        scale = moment(r) ** (1 / mp.mpf(r))
        # When z is extremely small, use the lower regularized gamma (a Poisson tail).
        # The integral is in units of 1/||p||_r. Its omitted tail past 200
        # is bounded by integral_200^infinity e^-t sum_{i<r} t^i/i! dt.
        def log_survival(z):
            if z < r:
                return mp.log1p(-mp.gammainc(r, 0, z, regularized=True))
            return -z + mp.log(sum(z**i / factorial(i) for i in range(r)))
        def integrand(t):
            return mp.exp(log_survival(a*t/scale) + dust_count * log_survival(dust_mass*t/scale))
        integral = mp.quad(integrand, [0, 1, 3, 8, 20, 50, 100, 200])
        return integral / scale

    R = moment(s) / moment(alpha)
    excess = (order / mu_power(order))**beta * moment(k) * mu_power(k) / moment(s)
    return R, excess


def numerical_slopes():
    mp.mp.dps = 55
    print('C5: extremal one-head family. Secant slope of the witness-based excess (TW/R-r), not the whole cost.')
    for al, r in [(F(11, 4), 1), (F(7, 2), 2), (F(15, 4), 2), (F(17, 4), 3)]:
        s = al - 1
        step = (s - 1).numerator
        powers = [8*step, 16*step]
        values = [shape_and_gate(al, r, e) for e in powers]
        (R1, v1), (R2, v2) = values
        eta = (al - int(al))*(s-r)/(r*(s-1))
        slope = mp.log(v2/v1)/mp.log(R2/R1)
        assert abs(slope - mp.mpf(eta.numerator)/eta.denominator) < mp.mpf('0.0001')
        print(f'  alpha={al}, r={r}, log10(1/head)={powers}, eta={eta}, measured={mp.nstr(slope, 12)}')


if __name__ == '__main__':
    exact_checks()
    square_checks()
    numerical_slopes()
