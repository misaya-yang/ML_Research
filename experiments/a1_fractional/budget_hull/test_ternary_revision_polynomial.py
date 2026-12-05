"""Exact certificates for the ternary revision lower-bound witness.

No dependencies, wheels, RNG, model, or GPU. Checks all t>=0 by
coefficient comparison; the decimals printed are diagnostics only.
"""
from fractions import Fraction as Q
from math import comb, factorial, log

EPS = Q(3, 4)
K = 32                      # Coefficient in exp(K*t*t).
M = 3
C = Q(1, 8)
N = 6*(M+1)                 # Degree of P(z) = (1-z^6)(1-z^6/8)^3.


def square(a):
    n = len(a)-1
    return [sum(a[i]*a[j-i] for i in range(max(0,j-n), min(n,j)+1))
            for j in range(2*n+1)]


# [w^j](1-w)(1-w/8)^3, where w=z^6.
base = [(-C)**j*comb(M,j) if j<=M else Q(0) for j in range(M+2)]
p = [base[j]-(base[j-1] if j else 0) for j in range(M+2)]

# For z=1+w and t=|w|, triangle inequality bounds |P(z)|/EPS
# by the nonnegative polynomial a(t). Its constant term is zero.
a = [abs(sum(p[j]*comb(6*j,l) for j in range(M+2) if 6*j>=l))/EPS
     for l in range(N+1)]
assert a[0] == 0
c = square(a)
assert c[0] == c[1] == 0

# Majorize 1+a(t)^2 by exp(32 t^2). At monomial t^(2j), s is
# the slack after assigning c_(2j) and the previous odd term's
# upper-degree piece. Charge at most floor(1024*s)/1024 of it to
# c_(2j+1)*t^(2j+1), and pay the rest in degree 2j+2 via AM-GM.
s = Q(K)-c[2]
root_slacks = [s]
for j in range(1,N):
    x = Q((1024*s)//1,1024)
    assert x > 0, (j,s)
    s = Q(K**(j+1),factorial(j+1))-c[2*j+2]-c[2*j+1]**2/(4*x)
    root_slacks.append(s)
assert min(root_slacks) > 0

# At z=0, use |P(z)| <= (1+t^6)(1+t^6/8)^3. The series of
# (EPS^2+upper_bound^2)/(EPS^2+1) is a constant 1 and positive
# powers t^(6j), so only the matching even exp coefficients matter.
b0 = [C**j*comb(M,j) if j<=M else Q(0) for j in range(M+2)]
b = [b0[j]+(b0[j-1] if j else 0) for j in range(M+2)]
bsq = square(b)
origin_slacks = [Q(K**(3*j),factorial(3*j))-bsq[j]/(1+EPS**2)
                 for j in range(1,len(bsq))]
assert min(origin_slacks) > 0

print('root exact coefficient checks:', len(root_slacks), 'minimum slack:', min(root_slacks))
print('origin exact coefficient checks:', len(origin_slacks))
print('ternary strict multiplicative gap:', 1+log(1+float(1/EPS**2))/K)
