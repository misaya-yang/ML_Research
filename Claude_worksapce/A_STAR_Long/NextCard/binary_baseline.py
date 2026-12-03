#!/usr/bin/env python3
"""Exact Bernstein certificate for a cheap 3-draw binary approximation."""
from fractions import Fraction as F
from math import comb


def bernstein(a,n):
    return [sum(F(v*comb(j,i),comb(n,i)) for i,v in a.items() if i<=j) for j in range(n+1)]


def split(b):
    left=[b[0]]
    right=[b[-1]]
    while len(b)>1:
        b=[(x+y)/2 for x,y in zip(b,b[1:])]
        left.append(b[0])
        right.append(b[-1])
    return left,right[::-1]


def verify():
    n={8:33,11:-250,12:250,15:-33}
    b={i+s:v for i,v in {0:250,4:33,8:33,12:250}.items() for s in (0,11)}
    for sign in (-1,1):
        a={i:b.get(i,0)+sign*1000*n.get(i,0) for i in b.keys()|n.keys()}
        cells=[bernstein(a,23)]
        for _ in range(3):
            cells=[piece for c in cells for piece in split(c)]
        assert all(min(c)>0 for c in cells)
    print("z=11/250; binary TV < .001, exact positive Bernstein coefficients on 8 subintervals for both signs.")
    delivery=F(283,1000)
    print("3-draw minimum delivery:",float(delivery),
          "30-draw minimum delivery:",float(1-(1-delivery)**10))


if __name__=="__main__":
    verify()
