"""Integer-arithmetic certificate: same support and Z2, different cheapest arm."""
from fractions import Fraction as F
from math import factorial, prod
from collections import Counter

GRID = 10**12

def root(z):
    """Positive fourth-root enclosure, compared by exact integer powers."""
    lo, hi = 0, GRID
    while F(hi,GRID)**4 <= z:
        hi *= 2
    while hi-lo > 1:
        m = (hi+lo)//2
        if F(m,GRID)**4 <= z:
            lo = m
        else:
            hi = m
    return F(lo,GRID), F(hi,GRID)

def certify(weights, last=29):
    n, K = len(weights), sum(weights)
    x = F(sum(w*w for w in weights), K*K)
    assert weights and all(w > 0 for w in weights)
    denom, full = K**(n+1), (1<<n)-1
    groups = [[i for i,u in enumerate(weights) if u==w] for w in sorted(set(weights))]
    canon = [sum(sum(1<<i for i in g[:sum(bool(s & (1<<j)) for j in g)]) for g in groups)
             for s in range(full+1)]
    maps, J = [], F(1)
    for d in range(1,full+1):
        ids = [i for i in range(n) if d & (1<<i)]
        m = factorial(len(ids))*prod(weights[i] for i in ids)
        J += F(m,K**len(ids))
        for i in ids:
            maps.append((d^(1<<i),1<<i,m*weights[i]*K**(n-len(ids))))
    assert sum(m for _,_,m in maps)==denom
    mass, transitions, mean, power = {full:1}, {}, F(1), 1
    for _ in range(last):
        fresh = Counter()
        for s,a in mass.items():
            if s not in transitions:
                row = Counter()
                for e,w,m in maps:
                    t = (s & e) | (w if s & ~e else 0)
                    if t.bit_count()>1:
                        row[canon[t]] += m
                transitions[s] = row
            for t,m in transitions[s].items():
                fresh[t] += a*m
        mass, power = fresh, power*denom
        survival = F(sum(mass.values()),power)
        mean += survival
    e_lo,e_hi = mean, mean+survival*(1-x)/x
    j_lo,j_hi = root(8*J)
    z_lo,z_hi = map(sum,zip(*(root(F(w,K)**7) for w in weights)))
    N_lo,N_hi = x*j_lo*e_lo+2*z_lo,x*j_hi*e_hi+2*z_hi
    return N_lo/(2+z_hi),N_hi/(2+z_lo),x*J*e_lo

if __name__=='__main__':
    pairs = [
        ([1564,1145,1144]+[1]*7, [28]+[4]*3+[2]*4+[1]*2, F(17,50), 25, True),
        ([428,242,216,57,57], [428,242,163,163,4], F(147451,500000), 29, False),
    ]
    for a,b,x,last,a_direct_wins in pairs:
        assert len(a)==len(b)
        if len(a)==5:
            assert a[:2]==b[:2]
        for weights, direct_wins in [(a,a_direct_wins),(b,not a_direct_wins)]:
            assert F(sum(w*w for w in weights),sum(weights)**2)==x
            lo,hi,cftp_min = certify(weights,last)
            assert cftp_min>2 and (lo>1 if direct_wins else hi<1)
            print('Wald/direct:',float(lo),float(hi),'Z2*CFTP proposal lower bound:',float(cftp_min))
