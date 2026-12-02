"""Multiple frequency classes: deterministic transients with an integer Bellman certificate."""

from collections import Counter
from fractions import Fraction
from math import prod

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, eye
from scipy.sparse.linalg import spsolve

from cftp_cost import add_label, choose

PROBABILITY_BITS=40
PROBABILITY_SCALE=2**PROBABILITY_BITS
HYPERGEOM_BITS=34


def block_coefficients(sizes,weights,k):
    """Lower dyadic probabilities for the winner class and the loser-count profile."""
    groups=len(sizes)
    population=sum(n*w for n,w in zip(sizes,weights))
    maximum=(k-1)*sum(sizes)+1
    denominator=population**maximum
    choose_positions=[choose(s+k-1,k-1)*population**(maximum-k-s)
                      for s in range(maximum-k+1)]
    shape=tuple(n+1 for n in sizes)
    matrices=[np.zeros(shape,dtype=np.int64) for _ in sizes]
    totals=[0,0]
    def visit(depth,pattern,poly,choices):
        if depth==groups:
            if sum(pattern)>=sum(sizes):
                return
            nt=length=0
            for j,n in enumerate(poly):
                if n:
                    term=n*choose_positions[j]
                    nt+=term
                    length+=term*(j+k)
            ix=tuple(pattern)
            weights_for_winner=[(n-l)*w**k for n,l,w in zip(sizes,pattern,weights)]
            for j,w in enumerate(weights_for_winner):
                matrices[j][ix]=(nt*w*choices*PROBABILITY_SCALE)//denominator
            common=choices*sum(weights_for_winner)
            totals[0]+=common*nt
            totals[1]+=common*length
            return
        n,w=sizes[depth],weights[depth]
        for s in range(n+1):
            visit(depth+1,pattern+[s],poly,choices*choose(n,s))
            if s<n:
                poly=add_label(poly,w,k)
    visit(0,[],[1],1)
    assert totals[0]==denominator
    return matrices,Fraction(totals[1],denominator)


def transition_matrix(sizes,coefficients):
    """Downward-rounded integer intersections. Each entry is a proved lower mass."""
    group_count=len(sizes)
    shape=tuple(n+1 for n in sizes)
    num_states=prod(shape)
    strides=[prod(shape[i+1:]) for i in range(group_count)]
    pairs=[[(s,h) for s in range(n+1) for h in range(s+1)] for n in sizes]
    pair_shape=tuple(map(len,pairs))
    si=np.zeros(pair_shape,dtype=np.int32)
    hi=np.zeros(pair_shape,dtype=np.int32)
    operators=[]
    for i,(n,pr,stride) in enumerate(zip(sizes,pairs,strides)):
        single=[1]*group_count
        single[i]=len(pr)
        si+=np.array([s*stride for s,h in pr],dtype=np.int32).reshape(single)
        hi+=np.array([h*stride for s,h in pr],dtype=np.int32).reshape(single)
        denominators=[choose(n,s) for s,h in pr]
        numerators=[[choose(l,h)*choose(n-l,s-h) for l in range(n+1)] for s,h in pr]
        if max(denominators).bit_length()+PROBABILITY_BITS <= 61:
            op=np.array(numerators,dtype=np.int64)
            operators.append((op,np.asarray(denominators,dtype=np.int64)[:,None]))
        else:
            op=np.array([[(v<<HYPERGEOM_BITS)//d for v in row] for row,d in zip(numerators,denominators)],
                        dtype=np.int64)
            operators.append((op,None))
    si=si.ravel()
    hi=hi.ravel()
    not_all=hi!=si
    matrix=csr_matrix((num_states,num_states),dtype=np.int64)
    for winner,arr in enumerate(coefficients):
        for axis,(operator,den) in enumerate(operators):
            moved=np.moveaxis(arr,axis,0)
            values=np.ascontiguousarray(moved.reshape((shape[axis],-1)))
            if den is not None:
                # The entries being summed correspond to disjoint block profiles,
                # so their sum never exceeds PROBABILITY_SCALE.
                contracted=(operator@values)//den
            else:
                # Split 40-bit inputs into 20-bit limbs so every dot product and
                # reconstruction fits signed int64, even for 65 summands.
                limb=2**20
                high=operator@(values>>20)
                low=operator@(values&(limb-1))
                shift=HYPERGEOM_BITS-20
                contracted=(high>>shift)+((((high & (2**shift-1))<<20)+low)>>HYPERGEOM_BITS)
            arr=np.moveaxis(contracted.reshape((operator.shape[0],)+moved.shape[1:]),0,axis)
        vals=arr.ravel()
        active=vals>0
        dest=hi[active]+strides[winner]*not_all[active].astype(np.int32)
        layer=coo_matrix((vals[active],(si[active],dest)),shape=matrix.shape).tocsr()
        matrix+=layer
    row_sums=np.asarray(matrix.sum(axis=1)).ravel()
    assert matrix.data.min()>0 and np.all(row_sums<=PROBABILITY_SCALE)
    return matrix


def certified_general(counts,k=8):
    if not counts or len(counts)>64 or any(c<=0 for c in counts):
        raise ValueError("This bounded-integer implementation supports up to 64 positive-mass labels.")
    groups=sorted(Counter(counts).items(),key=lambda t:-t[1])
    weights,sizes=map(tuple,zip(*groups))
    if sum(sizes)==1:
        return Fraction(k),(Fraction(1),Fraction(1)),(Fraction(k),Fraction(k)),{}
    mats,mu=block_coefficients(sizes,weights,k)
    q=transition_matrix(sizes,mats)
    trans=q.astype(float)/PROBABILITY_SCALE
    shape=tuple(n+1 for n in sizes)
    state_sizes=np.sum(np.indices(shape),axis=0).ravel()
    x=np.zeros(prod(shape))
    for t in range(2,sum(sizes)+1):
        ids=np.flatnonzero(state_sizes==t)
        level=trans[ids]
        rhs=1+level@x
        x[ids]=spsolve((eye(len(ids))-level[:,ids]).tocsc(),rhs)
    assert np.isfinite(x).all() and np.min(x)>=0

    # Only the trial vector x uses a floating-point solver. The lower matrix
    # and the entire acceptance proof use exact integer arithmetic.
    prob_scale=PROBABILITY_SCALE
    row_tot=np.asarray(q.sum(axis=1)).ravel()
    assert np.min(row_tot)>=0 and np.max(row_tot)<=prob_scale
    x_scale=2**max(0,int(np.floor(np.log2((2**60)/prob_scale/max(x)))))
    x_int=np.rint(x*x_scale).astype(np.int64)
    xmax=int(max(x_int))
    assert prob_scale*xmax<2**61 and xmax>0
    deficit=prob_scale-row_tot
    qx=q@x_int
    hi=prob_scale*x_int-qx
    lo=hi-deficit*xmax
    active=state_sizes>=2
    min_res=int(np.min(lo[active]));max_res=int(np.max(hi[active]))
    assert 0<min_res<=max_res and qx.dtype==np.int64
    xfull=int(x_int[-1])
    b=(Fraction(xfull*prob_scale,max_res),Fraction(xfull*prob_scale,min_res))
    cert={"states":len(x),"nonzeros":trans.nnz,"probability_scale":prob_scale,
          "time_scale":x_scale,"time_at_full_support":xfull,"residual_numerators":[min_res,max_res],
          "max_row_deficit_numerator":int(max(deficit)),"largest_time_numerator":xmax,
          "proof":"integer downward-rounded class intersections and full row deficit"}
    return mu,b,tuple(mu*t for t in b),cert
