"""Independent finite and scalar checks for all_h_regular_spectra.md."""
from fractions import Fraction
from itertools import product
from math import comb, exp, fsum, gamma, log, prod
import mpmath as mp
from verify_phase import compositions, exact_histograms


def fall(n, d):
    return prod(range(n - d + 1, n + 1)) if n >= d else 0


def mixture(case):
    nh, h, prob, b = case
    k = h - 1
    def w(cnt):
        return (sum(fall(v, h) for v in cnt)
                + b * (nh - k) * sum(fall(v, k) for v in cnt))
    def den(rc):
        a = max(range(len(rc)), key=rc.__getitem__)
        full = list(rc)
        full[a] += h
        quick = w(full)
        arbitrary = max(w([x + y for x,y in zip(rc,pad)])
                        for pad in compositions(h,len(rc)))
        assert quick == arbitrary
        return quick
    val = [dict() for _ in prob]
    for c, p in exact_histograms(prob, nh):
        for x, cx in enumerate(c):
            r = list(c)
            if cx >= h:
                r[x] -= h
                row = val[x]
                row[1] = row.get(1,0) + p * fall(cx,h) / den(r)
                r[x] += h
            if cx >= k:
                r[x] -= k
                for y, cy in enumerate(r):
                    if not cy:
                        continue
                    r[y] -= 1
                    row = val[x]
                    row[2] = row.get(2,0) + p * b * fall(cx,k) * cy / den(r)
                    r[y] += 1
    j = fall(nh,h) * sum(p / den(c) for c,p in exact_histograms(prob,nh-h))
    for x, u in enumerate(prob):
        assert val[x].get(1,0) == j * u**h
        assert val[x].get(2,0) == j * b * u**k


def geometric():
    mp.mp.dps = 50
    total = 0
    worst = [mp.mpf(0)]*3
    for h,d,r in product((3,4,8,16,128,1000),
                         list(map(mp.mpf,(".001",".1",".51",".99",".999999"))),
                         list(map(mp.mpf,(".0001",".01",".2",".499",".5",".9",".99",".9999")))):
        k=h-1
        def st(q):
            return r**q/(-mp.expm1(q*mp.log(r)))
        raw=(1+r, st(k)/(st(h)+mp.sqrt(st(h))),
             (-mp.expm1((k-d)*mp.log(r)))/(-mp.expm1((k-1)*mp.log(r))))
        assert max(raw) <= 3
        for i,item in enumerate(raw):
            worst[i] = max(worst[i],item)
        total +=1
    print("geometric (A) checks:",total,"maxima:",*[mp.nstr(x,10) for x in worst])


def bounded():
    total=0
    worst=0
    for raw,h,d in product(((1,1),(2,1),(5,3,1),(10,9,8,7,2),(1000,100,1)),
                           (3,4,12,45),(.01,.5,.999)):
        # Ratios relative to the top avoid powers of the normalization.
        top=max(raw); z=[x/top for x in raw]; m=top/sum(raw); k=h-1
        others=z.copy();others.remove(1.)
        st=lambda q: sum(x**q for x in others)
        B=max(raw)/min(raw)
        r1=1/(m*sum(x*x for x in z))
        r2=st(k)/(st(h)+st(h)**.5)
        r3=(1+st(k-1))/(1+st(k-d))
        assert max(r1,r2,r3) <= B*(1+1e-12)
        worst=max(worst,max(r1,r2,r3)/B);total+=1
    print("bounded-ratio checks:",total,"largest ratio / B:",format(worst,'.9f'))


if __name__=='__main__':
    n=0
    for h,extra,p,b in product((2,3,4),(0,1,3),([Fraction(1,3),Fraction(2,3)],
                       [Fraction(1,6),Fraction(1,3),Fraction(1,2)]),
                                (Fraction(1,7),Fraction(1,2),Fraction(3))):
        mixture((h+extra,h,p,b)); n+=1
    print("Gamma two-ticket finite batch identities and every residual-max position: cases=",n)
    geometric();bounded()
