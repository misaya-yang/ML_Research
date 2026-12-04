from fractions import Fraction as Q
from math import factorial

def S(x, order):
    """Integral series after factoring x^(1/4); odd=lower, even=upper."""
    return sum((-x)**j/(factorial(j)*(Q(1,4)+j)) for j in range(order+1))

def exp_minus(x, order):
    return sum((-x)**j/factorial(j) for j in range(order+1))

z = Q(8,5)
rootlo = Q(112468265,10**8)
assert rootlo**4 < z < (rootlo+Q(1,10**8))**4

gamma_up = 2*S(Q(16),80)+1/(8*sum(Q(16)**j/factorial(j) for j in range(41)))
bracket_up = 4-2*S(z,23)+(2*(1-exp_minus(z,23))-z)/z
assert bracket_up<0 and gamma_up>0
upper = 1+rootlo*bracket_up/gamma_up
assert upper<Q(597,2000)
print('certified upper for uniform gate coefficient:',float(upper),'< 0.2985')
