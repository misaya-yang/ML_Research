"""Deterministic CFTP cost on an empirical one/two-frequency-class law."""

from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from math import comb, prod


@lru_cache(maxsize=80000)
def choose(n, k):
    return comb(n,k) if 0 <= k <= n else 0


def add_label(poly, weight, k):
    """Integer coefficient d[r]=r! [t^r] product of positive, sub-k-count factors."""
    out = [0]*(len(poly)+k-1)
    for r, coeff in enumerate(poly):
        if coeff:
            for a in range(1,k):
                out[r+a] += coeff*choose(r+a,a)*weight**a
    return out


def block_law(group_sizes, weights, k):
    """Return integer probabilities by (winner class, loser-class support sizes)."""
    n0,n1=group_sizes
    w0,w1=weights
    population=n0*w0+n1*w1
    max_length=(n0+n1)*(k-1)+1
    denominator=population**max_length
    factors=[choose(r+k-1,k-1)*population**(max_length-r-k)
             for r in range(max_length-k+1)]
    events=[[[0]*(n1+1) for _ in range(n0+1)] for _ in range(2)]
    length_weight=0
    poly0=[1]
    for l0 in range(n0+1):
        poly=poly0
        for l1 in range(n1+1):
            if l0+l1 < n0+n1:
                sequence_sum=0
                length_sum=0
                for r,coeff in enumerate(poly):
                    if coeff:
                        partial=coeff*factors[r]
                        sequence_sum+=partial
                        length_sum+=(r+k)*partial
                for winner in range(2):
                    choices=(group_sizes[winner]*weights[winner]**k
                             *choose(n0-int(winner==0),l0)*choose(n1-int(winner==1),l1))
                    events[winner][l0][l1]=choices*sequence_sum
                    length_weight+=choices*length_sum
            if l1<n1:
                poly=add_label(poly,w1,k)
        if l0<n0:
            poly0=add_label(poly0,w0,k)
    assert sum(sum(map(sum,w)) for w in events)==denominator
    return denominator,events,Fraction(length_weight,denominator)


def hg_counts(N,s,h,l):
    return choose(l,h)*choose(N-l,s-h)


def transition_rows(sizes, denom, events):
    """Preserve label-class counts; numerators are exact, nonnegative integers."""
    n0,n1=sizes
    # Contract the small class once before iterating over the larger one.
    small={}
    for w in range(2 if n1 else 1):
        for s1 in range(n1+1):
            for h1 in range(s1+1):
                factors=[hg_counts(n1,s1,h1,l1) for l1 in range(n1+1)]
                small[w,s1,h1]=[sum(x*f for x,f in zip(row,factors) if f)
                                 for row in events[w]]
    rows={}
    for s0 in range(n0+1):
        factors=[[hg_counts(n0,s0,h0,l0) for l0 in range(n0+1)]
                 for h0 in range(s0+1)]
        for s1 in range(n1+1):
            current=(s0,s1)
            if s0+s1<2:
                continue
            transitions=defaultdict(int)
            for (w,col,h1),vec in small.items():
                if col!=s1:
                    continue
                for h0,f in enumerate(factors):
                    num=sum(x*y for x,y in zip(vec,f) if y)
                    if num:
                        add=(h0+h1 < s0+s1)
                        new=(h0+int(add and w==0),h1+int(add and w==1))
                        transitions[new]+=num
            base=denom*choose(n0,s0)*choose(n1,s1)
            assert sum(transitions.values())==base
            assert all(1<=sum(y)<=sum(current) for y in transitions)
            rows[current]=(base,transitions)
    return rows


def directed_bareiss(matrix, rhs_low, rhs_high):
    """Fraction-free elimination of an M-matrix with two interval endpoints."""
    dim=len(matrix)
    aug=[list(row)+[l,h] for row,l,h in zip(matrix,rhs_low,rhs_high)]
    last=1
    for i in range(dim-1):
        pivot=aug[i][i]
        assert pivot>0
        for j in range(i+1,dim):
            scale=aug[j][i]
            for col in range(i+1,dim+2):
                value=pivot*aug[j][col]-scale*aug[i][col]
                aug[j][col],rem=divmod(value,last)
                assert rem==0
            aug[j][i]=0
        last=pivot
    lower,upper=[0]*dim,[0]*dim
    for i in reversed(range(dim)):
        row=aug[i]
        assert row[i]>0 and all(v<=0 for v in row[i+1:dim])
        lo=row[-2]-sum(row[j]*lower[j] for j in range(i+1,dim))
        hi=row[-1]-sum(row[j]*upper[j] for j in range(i+1,dim))
        lower[i],upper[i]=lo//row[i],-(-hi//row[i])
    return lower,upper


def expected_blocks(rows,sizes,scale):
    """Solve by nonincreasing image size; retain certified integer brackets."""
    lo={(1,0):0,(0,1):0}
    hi=lo.copy()
    n0,n1=sizes
    for total in range(2,n0+n1+1):
        states=[(total-s1,s1) for s1 in range(max(0,total-n0),min(total,n1)+1)]
        a,rl,rh=[],[],[]
        for current in states:
            denom,counts=rows[current]
            a.append([denom*int(current==s) - counts.get(s,0) for s in states])
            rl.append(scale*denom+sum(w*lo[t] for t,w in counts.items() if sum(t)<total))
            rh.append(scale*denom+sum(w*hi[t] for t,w in counts.items() if sum(t)<total))
        lower,upper=directed_bareiss(a,rl,rh)
        lo.update(zip(states,lower));hi.update(zip(states,upper))
    # A second certificate works directly on the unscaled full transition rows.
    # Directed rounding during back substitution need not make every original
    # component a subsolution, so verify bracketing using one global shift below.
    slack=0
    for s,(den,counts) in rows.items():
        neg_lo=(den*lo[s]-sum(n*lo[t] for t,n in counts.items())-scale*den)
        neg_hi=(scale*den-(den*hi[s]-sum(n*hi[t] for t,n in counts.items())))
        slack=max(slack, -(-max(neg_lo,neg_hi,0)//den))
    # The original lower and upper Bellman residuals are bounded by slack/scale.
    # B>=lo/(scale+slack), B<=hi/(scale-slack) follows by the positive inverse.
    assert 0<=slack<scale
    return (Fraction(lo[sizes],scale+slack),Fraction(hi[sizes],scale-slack)),slack


def certified_cost(counts,k=8,scale=10**20):
    groups=sorted(Counter(counts).items(),key=lambda t:-t[1])
    if not 1<=len(groups)<=2:
        raise ValueError("one or two label frequency classes required")
    if len(groups)==1:
        groups.append((1,0))
    weights,sizes=map(tuple,zip(*groups))
    if sum(sizes)==1:
        return Fraction(k), (Fraction(1),Fraction(1)), (Fraction(k),Fraction(k)), 0
    D,maps,mu=block_law(sizes,weights,k)
    rows=transition_rows(sizes,D,maps)
    blocks,residual=expected_blocks(rows,sizes,scale)
    return mu,blocks,tuple(mu*x for x in blocks),residual
