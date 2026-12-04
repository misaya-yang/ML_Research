"""Exact rational conditional scores for the raw power factory and a bucket lift."""
from fractions import Fraction as Q
from math import isqrt


def power_s(squared_weights, exponent):
    total=sum(x*x for x in squared_weights)
    # Relative to 1/sqrt(total); use square totals or integer exponents.
    p=[Q(x*x,total) for x in squared_weights]
    if exponent.denominator==1:
        return [u**int(exponent) for u in p]
    root=isqrt(total)
    assert root*root==total and exponent.denominator==2
    return [Q(x,root)**exponent.numerator for x in squared_weights]


def check_score(w,a):
    k=a.numerator//a.denominator
    fractional=(a.denominator!=1)
    h=k+int(fractional)
    d=h-a
    p=power_s(w,Q(1))
    mass=power_s(w,a)
    za=sum(mass)
    q=[x/za for x in mass]
    # A successful all-equal proposal followed by a successful fractional coin.
    # Conditional failed matches before its first hit have an NB(d,p_y) law.
    success_lengths=[h+d*(1-u)/u for u in p]
    success_counts=[[h if i==y else d*v/p[y] for i,v in enumerate(p)]
                    for y in range(len(p))]
    round_cost=Q(k)+(sum(power_s(w,a-1)) if fractional else Q())
    mean_time=round_cost/za
    failed_time=mean_time-sum(qy*t for qy,t in zip(q,success_lengths))
    failed_counts=[v*mean_time-sum(q[y]*success_counts[y][i] for y in range(len(p)))
                   for i,v in enumerate(p)]
    extra=Q()
    for y,qy in enumerate(q):
        time=failed_time+success_lengths[y]
        for i,v in enumerate(p):
            hits=failed_counts[i]+success_counts[y][i]
            assert hits-v*time==a*(int(i==y)-q[i])
        extra+=qy/p[y]*(failed_counts[y]+success_counts[y][y]-h)
    lower=d*sum(qy/v for qy,v in zip(q,p))+a*sum(qy*qy/v for qy,v in zip(q,p))
    assert lower+extra==mean_time
    return mean_time,lower,extra


def main():
    for a in (Q(2),Q(3),Q(4),Q(3,2),Q(5,2)):
        for w in ((3,4),(1,2,2),(1,4,8)):
            mt,low,extra=check_score(w,a)
            print(f"a={a}, sqrt-weights={w}, T={mt}, score={low}, excess={extra}")
    # Two buckets of mass 1/2. The first contains roots 3/5,4/5,
    # the second a singleton. k=2, a=5/2.
    roots=(Q(3,5),Q(4,5),Q(1))
    mass=[v**5 / 2 for v in roots]
    success=sum(mass)
    tail_cost=sum(v**3-v**4 for v in roots)
    assert success==Q(2196,3125)
    assert tail_cost/success==Q(295,1098)
    assert [x/success for x in mass]==[Q(x,4392) for x in (243,1024,3125)]
    print(f"Bucket lift: success={success}, additional draws per output={tail_cost/success}.")
    print("All 15 laws/exponents and the bucket lift passed exactly.")


if __name__=="__main__":
    main()
