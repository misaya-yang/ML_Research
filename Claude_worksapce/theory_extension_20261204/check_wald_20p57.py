"""Cover the full two-dimensional parameter square with outward rational inequalities."""
from fractions import Fraction as Q
from functools import lru_cache
from math import factorial
import json

GRID=2**16
TARGET=Q(2057,100)


def root_bounds(value, n, hi=3):
    """Return dyadic lower/upper nth-root bounds using only integer comparisons."""
    if value<=0: return Q(0),Q(0)
    stop=hi*GRID
    if value >= hi**n:
        if value == hi**n: return Q(hi),Q(hi)
        raise ValueError('root range')
    left,right=0,stop
    lhs=value.numerator*GRID**n; den=value.denominator
    while left+1<right:
        mid=(left+right)//2
        if mid**n*den<=lhs: left=mid
        else: right=mid
    return Q(left,GRID),Q(right,GRID)


def m_upper(x):
    return min(Q(2), Q(627,500)*(1+x*x/6)+Q(2,3)*x)


@lru_cache(maxsize=None)
def coefficients(a,m3):
    m=m_upper(m3); av=Q(429,500)*a
    rho=min(Q(71,125),1-(1+av*m)**-2)
    rem=1-Q(147,100)*a*a
    if rem>0:
        r=root_bounds(rem,2,hi=1)[0]
        if r>0:
            v=min(Q(2),2*av*m_upper(min(a/r,m3/r**3))/r)
            if v<2:
                # Choose the outward exponential Taylor bound on each sign.
                n=17 if v<1 else 16
                ex=sum((-v)**j/factorial(j) for j in range(n+1))
                rho=min(rho,(1+(v-1)*ex)/2)
    eta=1-(1+1/(1+2*a*m))/6
    B=2+eta+min(eta+Q(11,7)*rho**2/(1-rho),Q(11,7)*rho/(1-rho))
    return root_bounds(8*m,4)[1]*B


def box(dl,du,hl,hu):
    if hl**8>du: return None
    if hl==0 or du**22>=hl**36:
        a=Q(1)
    else:
        a=root_bounds(du**22/hl**36,63,hi=1)[1]
    m3=a if hl==0 or du>=hl else min(a,root_bounds((du/hl)**4,7,hi=1)[1])
    upper=2+coefficients(a,m3)*hu
    if hl**64>du:
        witness=Q(81,50)
    else:
        witness=Q(81,50)*root_bounds(hl**64/du,21,hi=1)[0]
    lower=max((1+11*dl)/4,witness)
    return upper/lower


def cover():
    stack=[(Q(0),Q(1),Q(0),Q(1),0)]; bins=empty=0; deepest=0; worst=Q(0)
    while stack:
        dl,du,hl,hu,depth=stack.pop()
        value=box(dl,du,hl,hu)
        if value is None:
            empty+=1
        elif value<TARGET:
            bins+=1;worst=max(worst,value);deepest=max(deepest,depth)
        else:
            assert depth<34, (float(dl),float(du),float(hl),float(hu),float(value))
            dm,hm=(dl+du)/2,(hl+hu)/2
            for a,b in ((dl,dm),(dm,du)):
                for e,f in ((hl,hm),(hm,hu)):
                    stack.append((a,b,e,f,depth+1))
    return {'certified_nonempty_or_boundary_boxes':bins,'boxes_discarded_as_empty':empty,
            'max_dyadic_subdivision_depth':deepest,'root_grid':GRID,
            'largest_proved_box_bound_below':str(Q((worst.numerator*10**8+worst.denominator-1)//worst.denominator,10**8)),
            'strict_uniform_constant':str(TARGET)}


if __name__=='__main__':
    # Gamma(4/3) * 6^(1/3) = integral exp(-t^3/6) on the positive half-line.
    assert sum((-1)**j*Q(3**(3*j+1),6**j*(3*j+1)*factorial(j)) for j in range(20))>Q(81,50)
    assert Q(429,500)**9*4>1 and Q(147,100)**9>32
    assert Q(627,500)**2>Q(11,7)
    assert sum(Q(2)**j/factorial(j) for j in range(11))>Q(125,17)
    print(json.dumps(cover(),indent=2))
