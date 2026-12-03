"""Rigorous fair-U2 expected raw draw intervals for the original doubling batch."""
from fractions import Fraction as Q
from math import comb, isqrt
from decimal import Decimal, localcontext
import json

P = 112
GRID = 1 << P


def ceil_int(x,y):
    return (x+y-1)//y


def acceptance(k, n):
    """Outward dyadic intervals for the exact one-batch success probability."""
    u = n-k
    left = max(0,u//2 - 8*(isqrt(u)+1))
    middle = u//2
    atom = comb(u,left)
    numerator_base = comb(n,k)
    sum_left = kept = num_summands = 0
    for j in range(left,middle+1):
        multiplicity = 1 if j==u-j else 2
        weight = atom*multiplicity
        kept += weight
        # g is increasing, so the larger residual cell gets the k reinsertions.
        D = comb(u-j+k,k) + (comb(j,k) if j>=k else 0)
        # floor(GRID * binom(n,k)*weight / (2^(n-1)*D))
        term = ((GRID*numerator_base*weight) >> (n-1))//D
        sum_left += term
        num_summands += 1
        if j < middle:
            atom = atom*(u-j)//(j+1)
    tail_weights = (1 << u) - kept
    # For each j the conditional integrand binom(n,k)*2^(1-k)/D is <=2.
    # Each omitted summand is multiplied by the true binomial mass.
    tail_upper = ceil_int((2*GRID)*tail_weights, 1 << u)
    lo = Q(sum_left,GRID)
    hi = min(Q(1),Q(sum_left+num_summands+tail_upper,GRID))
    assert 0<=lo<=hi<=1
    return lo,hi


def bounded_cost(k):
    n=k
    reach_lo=reach_hi=Q(1)
    paid_lo=paid_hi=Q(0)
    while True:
        if n-k >= 8*k*k:
            # Every subsequent batch has rho <= 5/12, f <= 5/17.
            # Include the current batch at least once and the full worst-case tail.
            total_lo=paid_lo+n*reach_lo
            total_hi=paid_hi+Q(17,7)*n*reach_hi
            if total_hi-total_lo <= Q(k*k,10000000):
                return total_lo,total_hi,n
        paid_lo += n*reach_lo
        paid_hi += n*reach_hi
        p_lo,p_hi=acceptance(k,n)
        reach_lo *= 1-p_hi
        reach_hi *= 1-p_lo
        n *= 2


def lower_dec(x, digits=7):
    scale=10**digits
    q=x.numerator*scale//x.denominator
    return f"{q//scale}.{q%scale:0{digits}d}"


def upper_dec(x, digits=7):
    scale=10**digits
    q=ceil_int(x.numerator*scale,x.denominator)
    return f"{q//scale}.{q%scale:0{digits}d}"


def main():
    out=[]
    for k in (2,4,8,16,32):
        lo,hi,n=bounded_cost(k)
        with localcontext() as ctx:
            ctx.prec=36
            d=Decimal(k)
            f=2*d/((Decimal(2).ln()/d).exp()-1)/(d*d)
        out.append(dict(k=k,paid_raw_draws=[lower_dec(lo),upper_dec(hi)],
                        paid_over_k2=[lower_dec(lo/(k*k)),upper_dec(hi/(k*k))],
                        F_over_k2_decimal=str(f),first_omitted_batch=n))
    print(json.dumps(out,indent=2))


if __name__ == '__main__':
    main()
