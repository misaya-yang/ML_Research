"""Independent reproducible algebra checks; not inference benchmarks."""
from fractions import Fraction as Q
from itertools import product, combinations
from collections import defaultdict

def norm(w):
    z=sum(w.values())
    return {a:b/z for a,b in w.items()}
def law(p, k, g):
    fine=defaultdict(Q); action=defaultdict(Q)
    for x,m in p.items():
        fine[g[x]]+=m**k
        action[g[x]]+=m
    group=norm({a:m**k for a,m in action.items()})
    marked={x:group[g[x]]*m/action[g[x]] for x,m in p.items()}
    for a in group:
        assert sum(marked[x] for x in p if g[x]==a)==group[a]
    return norm(fine),group,marked
def check_marked_stop(p,g,k):
    """Unconditional law per trial of a k-label collision, selecting first raw mark."""
    a=defaultdict(Q)
    for x,m in p.items():a[g[x]]+=m
    _,_,target=law(p,k,g)
    emitted=defaultdict(Q)
    for path in product(p,repeat=k):
        if len({g[x] for x in path})!=1:continue
        w=Q(1)
        for x in path:w*=p[x]
        emitted[path[0]]+=w
    assert norm(emitted)==target

if __name__=='__main__':
    p={'aa':Q(1,3),'ab':Q(1,6),'ba':Q(1,8),'bb':Q(3,8)}
    passed=0
    for mask in combinations(p,2):
        g={x:int(x not in mask) for x in p}
        for k in (2,3,4):
            check_marked_stop(p,g,k)
            passed+=1
    a,b,k,m=.6,.4,2.75,8
    after=a**k/(a**k+b**k); raw=(a**k*m**(1-k))/(a**k*m**(1-k)+b**k)
    print('marked exact path checks:',passed)
    print(f'eight-refinement worked example: grouped={after:.6f}, raw={raw:.6f}')
