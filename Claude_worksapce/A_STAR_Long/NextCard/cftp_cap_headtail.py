#!/usr/bin/env python3
"""Exact head/tail quotient DP for bounded collision-map CFTP, k=2."""
from functools import lru_cache
from fractions import Fraction
from math import comb, factorial

TAILS=255
HEAD=17
DEN=HEAD+TAILS


@lru_cache(None)
def count(n,h,t):
    if h and t==TAILS:return DEN**n
    if (not h and not t) or n<2:return 0
    w=0
    for winner_head,inside,choices,a,b in (
          (True,h,1,t,TAILS-t),
          (False,True,t,t-1,TAILS-t),
          (False,False,TAILS-t,t,TAILS-t-1)):
        if not choices: continue
        for include_head in range(1 if winner_head else 2):
            for x in range(min(a,n-2-include_head)+1):
                for y in range(min(b,n-2-include_head-x)+1):
                    used=include_head+x+y+2
                    post=(not(include_head and not h),TAILS-y) if inside else (bool(include_head and h),x)
                    ways=choices*comb(a,x)*comb(b,y)*factorial(used-1)*(HEAD**(2*winner_head+include_head))
                    w+=ways*count(n-used,*post)
    return w


if __name__=="__main__":
    B=30
    head=count(B,True,0)
    done=head+TAILS*count(B,False,1)
    delivery=Fraction(done,DEN**B)
    conditional=Fraction(head,done)
    truth=Fraction(HEAD**2,HEAD**2+TAILS)
    tv=abs(truth-conditional)
    assert .28922 < delivery < .28924 and .49893 < conditional < .49895
    for key,x in [('delivery',delivery),('head_given_delivery',conditional),('target_head',truth),('TV',tv)]:
        print(key,x,float(x))
