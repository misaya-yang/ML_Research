"""Exact finite sanity checks of the prefilter-before-calibration coin.
No packages required. Enumeration is not the asymptotic proof.
"""
from fractions import Fraction as F
from itertools import product
from collections import Counter
from math import comb, prod

def outcomes(probs,n):
    for seq in product(range(len(probs)),repeat=n):
        yield seq, prod((probs[i] for i in seq),start=F(1))

def exact_case(probs,n,b):
    ell=sum((b*w/(1+F(b,n)*(1+max(Counter(seq).values(),default=0))) for seq,w in outcomes(probs,n-1)),start=F(0))
    obs=[F(0)]*len(probs)
    work=[F(0)]*len(probs)
    checks=0
    for seq,w in outcomes(probs,n):
        full=Counter(seq)
        for x in range(len(probs)):
            match=x in seq[:b]
            work[x]+=(n if match else b)*w
            if not match: continue
            r=full[x]
            after=dict(full)
            after[x]-=1
            D=1+F(b,n)*(1+max(after.values(),default=0))
            H=1-F(comb(n-r,b),comb(n,b))
            accept=F(b*r,n)/D/H
            assert 0<=accept<=1,(probs,n,b,seq,x,accept)
            checks+=1
            obs[x]+=w*accept
    assert obs==[ell*v for v in probs]
    for p,expected in zip(probs,work):
        assert expected==b+(n-b)*(1-(1-p)**b)
    return ell,tuple(obs),checks

def main():
    pats=[(F(1,2),F(1,3),F(1,6)),(F(1,3),)*3,(F(7,8),F(1,8)),(F(1),),(F(1,2),F(1,2),F(0))]
    nc=cnt=0
    for p in pats:
        for n in range(1,8):
            for b in range(1,n+1):
                ell,obs,number=exact_case(p,n,b)
                nc+=1
                cnt+=number
                if p==pats[0] and n==5 and b==2:
                    print("example: p=",p,"n=5 b=2; scale=",ell,"; heads=",obs)
    print("PASS",nc,"parameter cases;",cnt,"passed-prefilter probabilities checked as exact fractions.")
if __name__=='__main__': main()
