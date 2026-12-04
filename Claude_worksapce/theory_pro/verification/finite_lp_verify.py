"""Finite stopping-history LPs with a rational dual certificate for alpha=3/2."""
from fractions import Fraction as Q
from itertools import permutations
from math import prod
from scipy.optimize import linprog
from scipy.sparse import coo_matrix


def histories(limit):
    level = [(0,)]
    for depth in range(1, limit + 1):
        yield level
        level = [w+(bit,) for w in level for bit in (0,1)]


def assignments(word, law):
    for injection in permutations(range(len(law)), 1+max(word)):
        yield injection, prod(law[injection[x]] for x in word)


def make_lp(n, weights, test_sets, true_support):
    # Only these histories can contribute to the objective. Giving every other
    # history zero new terminal probability preserves dominance.
    levels = list(histories(n-1))
    columns = [(w,j) for level in levels for w in level if len(set(w))<=true_support
               for j in set(w) if w.count(j)>=2]
    weights = tuple(Q(x*x, sum(v*v for v in weights)) for x in weights)
    objective = [(n-len(w))*sum(prob for _,prob in assignments(w,weights))
                 for w,_ in columns]
    rows = []
    for w in levels[-1]:
        coeff = {c:Q(1) for c,(u,_) in enumerate(columns) if w[:len(u)]==u}
        if coeff:
            rows.append((coeff,Q(1)))
    for root in test_sets:
        law = tuple(Q(x*x,sum(t*t for t in root)) for x in root)
        target = [Q(x**3,sum(t**3 for t in root)) for x in root]
        rset = [{} for _ in root]
        for col,(w,j) in enumerate(columns):
            for perm,prob in assignments(w,law):
                i=perm[j]
                rset[i][col]=rset[i].get(col,Q(0))+prob
        rows.extend(zip(rset,target))
    return objective,rows


def certify(n, weights, test_sets):
    obj,rows=make_lp(n,weights,test_sets,len(weights))
    if not obj:
        return Q(n),Q(n)
    row_ix=[]; col_ix=[]; values=[]
    for i,(row,_) in enumerate(rows):
        for j,v in row.items():
            row_ix.append(i); col_ix.append(j); values.append(float(v))
    mat=coo_matrix((values,(row_ix,col_ix)),shape=(len(rows),len(obj))).tocsr()
    result=linprog([-float(x) for x in obj],A_ub=mat,
                   b_ub=[float(b) for _,b in rows],bounds=(0,None))
    assert result.success
    # Lower bound on the LP minimum: round duals and pay each positive
    # shortfall separately using x_j<=1. All arithmetic after rounding is exact.
    dual=[max(Q(),Q(-float(y)).limit_denominator(10**5))
          for y in result.ineqlin.marginals]
    covered=[Q() for _ in obj]
    dual_cost=Q()
    for y,(row,b) in zip(dual,rows):
        if y:
            dual_cost+=y*b
            for j,v in row.items():
                covered[j]+=y*v
    credit_upper=dual_cost+sum(max(Q(),c-v) for c,v in zip(obj,covered))
    # Upper bound on this FINITE LP using a rationalized and rescaled primal.
    x=[max(Q(),Q(float(v)).limit_denominator(10**5)) for v in result.x]
    factor=Q(1)
    for row,b in rows:
        used=sum(v*x[j] for j,v in row.items())
        if used>b:
            factor=min(factor,b/used)
    credit_lower=factor*sum(c*z for c,z in zip(obj,x))
    assert credit_lower<=credit_upper
    return n-credit_upper,n-credit_lower


def main():
    # These tests form an initial portion of an enumeration that can be
    # continued with every rational finite law. The evaluation is always binary.
    tests=[(1,),(1,1),(2,1),(3,1),(1,1,1),(3,2),(2,1,1),(4,1),(3,2,1)]
    for w in [(1,), (1,1), (2,1)]:
        prev=Q(0)
        for n in range(2,10):
            lo,hi=certify(n,w,tests[:n])
            assert hi-lo<Q(1,10**6)
            assert hi>=prev
            if len(w)==1:
                assert lo==hi==2
            if n in (2,4,6,9):
                print(f"weights sqrt(p) proportional to {w}, depth={n}, "
                      f"certified LP in [{float(lo):.8f}, {float(hi):.8f}]")
            prev=lo
    print("24 primal/dual brackets verified with exact rational arithmetic.")


if __name__=="__main__":
    main()
