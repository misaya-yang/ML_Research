#!/usr/bin/env python3
"""Floating-point-free dual upper bound for opaque binary power deadlines."""
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from math import comb
from pathlib import Path

DEN=10**16
FILE=Path(__file__).with_name("RATIONAL_275_192_TRANSPORT_DUAL.json")
PIN="aed70e1fb883417f0b1f15d02f799e8b6868d1f978a57f9c0eee2a0f3fc5e3f6"

def rational_upper(power_num,power_den,m,n,rows):
    A,d=power_num,power_den
    D=1<<max(512,n)
    by_output=defaultdict(list)
    unique=set()
    for a,z,b,v in rows:
        if not (a>0 and z>0 and 0<=b<=m and v>0 and (a,z,b) not in unique):
            raise ValueError("invalid finite dual measure")
        unique.add((a,z,b))
        # For p=a**d/(a**d+z**d), q=a**A/(a**A+z**A).
        num=v*D*(a**A+z**A)**m
        den=DEN*(a**d+z**d)**n*comb(m,b)
        by_output[b].append((a,z,num,den))
    slack=0
    checked=0
    for c in range(n+1):
        raw=comb(n,c)
        lo=max(0,m-(d*(n-c)//A))
        hi=min(m,d*c//A)
        if lo>hi:
            continue
        # Any valid row's profit is at most its fair input mass minus
        # the smallest sum of covered column prices. Integer floors
        # underestimate each covered price, ensuring an upper bound.
        cost=[]
        for b in range(lo,hi+1):
            s=sum(raw*num*a**(d*c-A*b)*z**(d*(n-c)-A*(m-b))//den
                  for a,z,num,den in by_output[b])
            cost.append(s)
            checked+=1
        slack+=max(0,raw*(D>>n)-min(cost))
    return Fraction(sum(r[3] for r in rows),DEN)+Fraction(slack,D),checked


if __name__=="__main__":
    raw=FILE.read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("transport witnesses changed")
    rows=json.loads(raw)
    v,checked=rational_upper(11,4,32,192,rows)
    if not v<Fraction(230066,1000000):
        raise AssertionError("requested quantitative bound was not certified")
    print(json.dumps({"source":"fair binary p=.5, target alpha=2.75 m=32, raw deadline=192",
                      "integer_certificate_edges":checked,"dual_positive_terms":len(rows),
                      "rigorous_upper_rounded_up":.230066,
                      "checked_bound_float_for_display":float(v),"dual_sha256":PIN},
                     indent=2,sort_keys=True))
