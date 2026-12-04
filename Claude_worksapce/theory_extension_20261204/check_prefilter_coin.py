from fractions import Fraction as F
from itertools import product
from math import comb,prod

def check(n,b,p):
    m=len(p)
    def norm(counts):
        return 1+F(b,n)*(1+max(counts))
    kappa=F(0)
    for y in product(range(m),repeat=n-1):
        kappa+=prod(p[j] for j in y)/norm([y.count(j) for j in range(m)])
    observed=[F(0)]*m
    for y in product(range(m),repeat=n):
        mass=prod(p[j] for j in y)
        counts=[y.count(j) for j in range(m)]
        for x in set(y[:b]):
            r=counts[x]
            v=counts.copy();v[x]-=1
            H=1-F(comb(n-r,b),comb(n,b))
            g=F(b*r,n)/(norm(v)*H)
            assert 0<=g<=1
            observed[x]+=mass*g
    assert observed==[b*w*kappa for w in p]
    print(n,b,p,'passed:',observed)

for p in ([F(1,2),F(1,3),F(1,6)],[F(9,10),F(1,30),F(1,15)],[F(1,4)]*4):
    for n,b in [(3,1),(5,2),(6,6)]:
        check(n,b,p)
