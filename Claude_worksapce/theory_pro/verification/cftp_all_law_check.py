"""Exact map, set variance and coalescence checks, plus the scalar rate calculation."""
from collections import defaultdict
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
from itertools import combinations, permutations, product
from math import factorial, prod
import json


def discrete_maps(p, k):
    """Enumerate the prefix preceding a winning last draw, grouped by its histogram."""
    masses = defaultdict(Q)
    n = len(p)
    weights = [[v**j / factorial(j) for j in range(k)] for v in p]
    for counts in product(range(k), repeat=n):
        prefix_mass = factorial(sum(counts)) * prod(w[c] for w, c in zip(weights, counts))
        for winner, count in enumerate(counts):
            if count == k - 1:
                mapping = tuple(i if i != winner and counts[i] > 0 else winner for i in range(n))
                masses[mapping] += prefix_mass * p[winner]
    assert sum(masses.values()) == 1
    return masses


def conditional_maps(p, q, k, time):
    """Generate every conditional map from the winner and independent refresh indicators."""
    r = [1 / sum((v*time)**j / factorial(j) for j in range(k)) for v in p]
    V = sum(a*b for a,b in zip(q,r))
    maps = defaultdict(Q)
    for w, chance in enumerate(q):
        others = [i for i in range(len(p)) if i != w]
        for bits in product((0,1),repeat=len(others)):
            m = list(range(len(p)))
            prob = chance*r[w]/V
            for i, b in zip(others,bits):
                if b:
                    m[i] = w
                    prob *= r[i]
                else:
                    prob *= 1-r[i]
            maps[tuple(m)] += prob
    assert sum(maps.values()) == 1
    return maps, r, V


def split_checks(M, q, r=None, V=None):
    n = len(q)
    pairs = {(i,j):sum(v for m,v in M.items() if m[i]==m[j]) for i,j in permutations(range(n),2)}
    checks = 0
    for size in range(1, n):
        for split in combinations(range(n),size):
            A=set(split); B=set(range(n))-A
            z=sum(q[i] for i in A)
            mass=[(sum(q[i] for i in range(n) if m[i] in A), v) for m,v in M.items()]
            assert sum(u*v for u,v in mass)==z
            variance = sum((u-z)**2*v for u,v in mass)
            assert variance == sum(q[i]*q[j]*pairs[i,j] for i in A for j in B)
            if r is not None:
                VA=sum(q[i]*r[i] for i in A); VB=V-VA
                WA=sum(q[i]**2*r[i]*(1-r[i]) for i in A)
                WB=sum(q[i]**2*r[i]*(1-r[i]) for i in B)
                assert variance == VA*VB+(VA*WB+VB*WA)/V
                assert variance/(z*(1-z)) >= min(WA/z,WB/(1-z))
            checks+=1
    return checks


def image_checks(M,q,k):
    n=len(q); colors=range(n)
    state={frozenset(colors): Q(1)}
    for i in range(k):
        nxt=defaultdict(Q)
        for S,s in state.items():
            for m,b in M.items():
                nxt[frozenset(m[j] for j in S)]+=s*b
        state=nxt
    coeff=k**k+(k-1)*4**k
    for j in colors:
        assert sum(b for S,b in state.items() if j in S)<=coeff*q[j]
    # Verify even with the exact finite occupancy domination coefficient.
    actual_coeff=max(sum(b for S,b in state.items() if j in S)/q[j] for j in colors)
    for mask in range(1,2**n-1):
        g=lambda j:(mask>>j)&1
        q1=sum(q[j]*g(j) for j in colors)
        prob=sum(b for S,b in state.items() if len({g(j) for j in S})>1)
        assert prob<=actual_coeff*min(q1,1-q1)<=actual_coeff*2*q1*(1-q1)
    return 2**n-2


def main():
    num_discrete=num_conditional=num_image=0
    for weights in [(1,1),(1,2),(1,1,1),(1,3,7),(1,2,4,8),(2,3,5,7,11)]:
        p=[Q(v,sum(weights)) for v in weights]
        for k in range(2,6):
            pk=[v**k for v in p]; q=[v/sum(pk) for v in pk]
            M=discrete_maps(p,k)
            num_discrete+=split_checks(M,q)
            num_image+=image_checks(M,q,k)
            for t in [Q(1,4),Q(3),Q(15)]:
                C,r,V=conditional_maps(p,q,k,t)
                num_conditional+=split_checks(C,q,r,V)
    # The decimal endpoints are separated by at least 1e-6 from every
    # inequality being decided. Only the derivative sign algebra uses rationals.
    with localcontext() as ctx:
        ctx.prec=70
        lo,hi=D(1)/3,D(1)/2
        for _ in range(210):
            a=(lo+hi)/2
            if 3*a-2-2*a.ln()-D(3).ln()>0: lo=a
            else: hi=a
        a=(lo+hi)/2; L=(a+D(3).ln())/2
        D98,D102,D35,D40=map(D,['.98','1.02','.35','.40'])
        assert D('1.99')/D(1).exp()<L
        assert D('.35')*D('2.02')<L
        I=lambda x: x-1-x.ln()
        assert D(2).ln()+I(D('.792'))<L
        assert (1+D102)/(2+D102)<D('.67')<L
        assert D(2)/D(1).exp()<(D(2)+D98).ln()
        assert (1+D98)*D35-1-D35.ln()>D('.742')
        assert (D(3).ln()+D35-D98.ln())/2<D('.735')
        assert (1+D102)*D35-1-(D102*D35).ln()>D('.737')
        assert ((2+D102).ln()+D35)/2<D('.728')
        assert 2*D40-1-D40.ln()<D('.717')
        assert ((2+D98).ln()+D40)/2>D('.745')
        assert abs((2*a-1-a.ln())-L)<D('1e-60')
        constants={'a_star':str(a),'log_rate':str(L),'all_law_base':str(L.exp()),'a_star_bisection_width':str(hi-lo)}
    xlo,xhi,alo,ahi=Q(98,100),Q(102,100),Q(35,100),Q(40,100)
    assert 1/alo-1-xlo<Q(88,100)
    assert 1/xlo-alo-Q(1,3)<Q(338,1000)
    assert 1/(2+xlo)+ahi<1
    assert xlo*alo>Q(88,100)*Q(338,1000)
    assert (2+xhi)*ahi+1/alo<2/xhi+3
    return {'unconditional_split_identities':num_discrete,'conditional_split_identities':num_conditional,
            'image_transfer_checks':num_image,'exponents_checked':[2,3,4,5],'constants':constants}


if __name__ == '__main__':
    print(json.dumps(main(),indent=2))
