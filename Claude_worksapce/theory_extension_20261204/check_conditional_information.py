from fractions import Fraction as F
from itertools import product
p = [F(1,2), F(1,3), F(1,6)]
z = sum(x*x for x in p)
q = [x*x/z for x in p]
r = 1-z
for raw in ([1,-2,3], [3,2,-5], [4,0,-2]):
    f = [x-sum(y*u for y,u in zip(raw,p)) for x in raw]
    failed = [(p[i]*p[j]/r,f[i]+f[j]) for i,j in product(range(3), repeat=2) if i!=j]
    mu = sum(w*s for w,s in failed)
    v = sum(w*(s-mu)**2 for w,s in failed)
    actual = r/z*v + r/z**2*mu**2
    qc = sum(w*xi for w,xi in zip(q,f))
    vp = sum(w*xi**2 for w,xi in zip(p,f))
    vq = sum(w*(xi-qc)**2 for w,xi in zip(q,f))
    for i in range(3):
        assert 2*f[i]+r/z*mu == 2*(f[i]-qc)
        assert actual == 2/z*vp-4*vq
    print('score',raw,'conditional variance =',actual)
