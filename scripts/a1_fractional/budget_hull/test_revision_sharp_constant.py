"""Exact, no-dependency tests of universal honest correction and cohort rematching.

Run: python3 revision_enumerate.py
No floating-point computations are used for the checks.
"""
from fractions import Fraction as F
from math import prod
from itertools import permutations, product
from collections import defaultdict
import json

def ruin_exact(h, k, cap):
    """Transient gambler's ruin from k on 0..cap, solve finite differences independently."""
    Q = 1-h
    if k == cap: return F(1), F(0)
    M = [[F(i==j) - (h if j==i+1 else 0) - (Q if j==i-1 else 0)
          for j in range(cap-1)] + [h if i==cap-2 else F(0), F(1)]
         for i in range(cap-1)]
    for j in range(cap-1):
        fac=M[j][j]; M[j]=[v/fac for v in M[j]]
        for i in range(cap-1):
            if i==j: continue
            fac=M[i][j];M[i]=[a-fac*b for a,b in zip(M[i],M[j])]
    return tuple(M[k-1][-2:])

def product_law(p, b):
    return {w:prod((p if z else (1-p) for z in w), start=F(1)) for w in product((0,1),repeat=b)}

def base_pair(p):
    # Raw provisional Y=X_1. Final: accept unanimous pair immediately;
    # on the two other pair orders, take an independent exact pair-rejection result.
    q=p*p/(p*p+(1-p)**2)
    return [((1,b,b),p*p if b else (1-p)**2) for b in (0,1)]+[
        ((0,y,z),p*(1-p)*(q if z else (1-q))) for y,z in product((0,1),repeat=2)]

def cohort_check(p,B):
    q=p*p/(p*p+(1-p)**2)
    marg=defaultdict(F); conditional=defaultdict(lambda:defaultdict(F))
    oldcond=defaultdict(lambda:defaultdict(F)); revision=F(0)
    for atoms in product(base_pair(p),repeat=B):
        F0,Y,Z=zip(*(a[0] for a in atoms)); mass=prod((a[1] for a in atoms),start=F(1))
        oldcond[F0][Z]+=mass
        L=[j for j in range(B) if not F0[j]]
        possible=set(permutations(Z[j] for j in L))
        rev=min(sum(Y[j]!=z for j,z in zip(L,W)) for W in possible)
        assert rev==abs(sum(Y)-sum(Z))
        best=[W for W in possible if sum(Y[j]!=z for j,z in zip(L,W))==rev]
        for W in best:
            out=list(Z)
            for j,z in zip(L,W): out[j]=z
            assert all((not F0[j]) or out[j]==Y[j] for j in range(B))
            out=tuple(out); m=mass/len(best)
            marg[out]+=m;conditional[F0][out]+=m
        revision+=mass*rev/B
    assert marg==product_law(q,B)
    assert conditional==oldcond
    assert revision>=abs(p-q)
    return str(revision)

def raw_rational_sim(t,c,d,L):
    # p/(1-p)=t**d; alpha=1+c/d. All exact arithmetic even for a fractional escort.
    p=t**d/(1+t**d); v=t**(d+c)/(1+t**(d+c)); theta=t/(1+t)
    K=(c+d-1)//d
    neg0, pos0 = p*(1-v), (1-p)*v
    H0,U0=ruin_exact(theta,c,K*d); H1,V0=ruin_exact(1-theta,c,K*d)
    pos,neg=pos0*H0,neg0*H1
    Hp,Ep=ruin_exact(p,K,L);Hm,Em=ruin_exact(1-p,K,L)
    zplus,zminus=pos*Hp,neg*Hm
    assert abs(pos-neg-(v-p))==0 and p+zplus-zminus==v
    rev=zplus+zminus
    g=(v-p)/(2*p-1) if p!=F(1,2) else F(c,2*d)
    if t==1:
        assert rev==F(c,2*d*L)
    else:
        D=abs(2*p-1); R=(1-D)/(1+D)
        assert rev==g*D*(1+R**L)/(1-R**L)
    assert g<=F(c,2*d)
    assert rev-abs(v-p)<=F(c,2*d*L)
    assert pos*Ep+neg*Em==(L-K)*g
    return dict(alpha=str(1+F(c,d)),t=str(t),L=L,p=str(p),q=str(v),rev=str(rev),
                tv=str(abs(v-p)),long_walk_mean=str(pos*Ep+neg*Em),bridge_coin_mean=str(pos0*U0+neg0*V0))

def main():
    rows=[]
    for c,d in ((1,2),(1,1),(7,4),(3,1)):
        for t in (F(1,3),F(2,3),F(1),F(3,2),F(3)):
            for L in (4,6,10): rows.append(raw_rational_sim(t,c,d,L))
    print(json.dumps({"rational_ruin_cases":len(rows),"examples":[r for r in rows
                       if r["t"] in ("1","3/2") and r["alpha"] in ("11/4","2") and r["L"]==6],
                      "empirical_rematching_exact_enumeration":{str(p):{B:cohort_check(p,B) for B in (1,2,3,4)}
                                        for p in (F(1,3),F(1,2))}},indent=2))
if __name__=="__main__": main()
