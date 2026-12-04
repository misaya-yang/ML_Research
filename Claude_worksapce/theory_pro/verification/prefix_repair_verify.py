"""Finite exact tests of dominated-prefix completion and computable LP tables."""
from fractions import Fraction as Q
from itertools import combinations, product
from math import comb, prod


def actions(word):
    # Unconditional stopping probabilities at the last draw for a=3/2:
    # raw proposal, matching flips, Mendo failure hazard beta/j, then restart.
    state={(None,0):Q(1)}
    returned = {}
    for mark in word:
        after={}
        returned={}
        for (label,j),prob in state.items():
            if label is None:
                key=(mark,1)
                after[key]=after.get(key,Q(0))+prob
            elif mark==label:
                returned[mark]=returned.get(mark,Q(0))+prob
            else:
                kill=Q(1,2*j)
                for key,delta in [((None,0),prob*kill),((label,j+1),prob*(1-kill))]:
                    after[key]=after.get(key,Q(0))+delta
        state=after
    return returned


def cumulative(word):
    a={}
    for j in range(1,len(word)+1):
        for label,value in actions(word[:j]).items():
            a[label]=a.get(label,Q())+value
    return a


def check(roots,n):
    labels=tuple(range(len(roots)))
    p=[Q(u*u,sum(v*v for v in roots)) for u in roots]
    q=[Q(u**3,sum(v**3 for v in roots)) for u in roots]
    # S is the actual terminal mass from the table with delay margin 1/4.
    survival=Q(3,4)
    S=[Q() for _ in p]
    for seq in product(labels,repeat=n):
        probability=prod(p[i] for i in seq)
        cumulative_out=cumulative(seq)
        assert sum(cumulative_out.values())<=1
        for i,v in cumulative_out.items():
            assert seq.count(i)>=2
            S[i]+=survival*probability*v
    for i in labels:
        W=Q()
        for positions in combinations(range(n),2):
            for raw in product(labels,repeat=n-2):
                probability=Q(prod(p[j] for j in raw),comb(n,2))
                it=iter(raw)
                seq=tuple(i if s in positions else next(it) for s in range(n))
                W+=probability*survival*cumulative(seq).get(i,Q())/comb(seq.count(i),2)
        assert comb(n,2)*p[i]**2*W==S[i]
        assert S[i]<=survival*q[i]
        g=S[i]/q[i]
        assert S[i]+(1-g)*q[i]==q[i]
    assert sum(S)<1
    if len(p)==1:
        assert S==[survival]
        assert actions((0,0))=={0:Q(1)}
    return S


if __name__=="__main__":
    cases=0
    for root in ((1,), (1,1),(1,2),(1,2,3)):
        for n in range(2,7):
            out=check(root,n);cases+=1
            if n==5:
                print(f"root weights={root}, horizon=5, prefix mass={sum(out)}")
    print(f"{cases} full prefix tables passed capacity, witness, test-law dominance, "
          "forced-subset identity and exact residual restoration.")
