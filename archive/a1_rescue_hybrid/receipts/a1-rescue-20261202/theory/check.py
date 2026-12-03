"""Small rational audits under the preregistered two-oracle contract; no model calls."""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations, permutations
import json


def hidden_worlds(d,n,h):
    subsets=[sum(1<<i for i in group) for group in combinations(range(d),n)]
    return [(p,q) for p in subsets for q in subsets if (p&q).bit_count()==h]


def capped_certification(d,n,h,price,max_budget):
    """Known-promise Bayes game, including inference and arbitrary named score points."""
    worlds=hidden_worlds(d,n,h)
    full=(1<<len(worlds))-1
    tests=[[sum(1<<s for s,world in enumerate(worlds) if world[src]&(1<<i))
            for i in range(d)] for src in (0,1)]
    @lru_cache(None)
    def solve(w,b):
        if any(w & ~(tests[0][i]&tests[1][i])==0 for i in range(d)):
            return F(1)
        best=F(0)
        total=w.bit_count()
        if b>=1:
            for side in tests:
                val=sum((w&t).bit_count()*solve(w&t,b-1) for t in side if w&t)
                best=max(best,val/(total*n))
        if b>=price:
            for side in tests:
                for t in side:
                    yes,no=w&t,w&~t
                    if not yes or not no:
                        continue  # includes repeated cached queries
                    val=(yes.bit_count()*solve(yes,b-price)+no.bit_count()*solve(no,b-price))/total
                    best=max(best,val)
        return best
    return [str(solve(full,b)) for b in range(max_budget+1)]


def enumeration():
    p={0,1,2};q={1,2,3};d=6;h=len(p&q)
    np=nq=0;hits=Counter();cnt=0
    for order in permutations(range(d)):
        cnt+=1
        for i in order:
            np+=1
            if i in p:
                nq+=1
                if i in q:
                    hits[i]+=1
                    break
    assert F(np,cnt)==F(d+1,h+1) and F(nq,cnt)==F(len(p)+1,h+1)
    assert all(F(hits[i],cnt)==F(1,h) for i in p&q)
    return {"D":d,"N":len(p),"h":h,"mean_P_scores":str(F(np,cnt)),"mean_Q_scores":str(F(nq,cnt))}


def exact_anchor(n,h,theta):
    """First cross collision, alternating one draw at a time. Combinatorial recursion, not replay."""
    k=(theta.numerator+theta.denominator-1)//theta.denominator
    p=tuple(range(n))+tuple(range(2*n,2*n+k))
    q=tuple(range(n-h,2*n-h))+tuple(range(2*n,2*n+k))
    common=sorted(set(p)&set(q))
    dep=F(1,len(p))
    dq_cost=1+theta/(n*n)
    @lru_cache(None)
    def recurse(a,b):
        # columns: outcome probabilities, raw P and Q calls
        ans=[F(0)]*(len(common)+2)
        stay=F(0)
        for x in p:
            ans[-2]+=dep*(2 if x<2*n else 0)
            if (1<<x)&b:
                ans[common.index(x)]+=dep
                continue
            aa=a|(1<<x)
            for y in q:
                mass=dep*dep
                ans[-1]+=mass*(dq_cost if y<2*n else 0)
                if (1<<y)&aa:
                    ans[common.index(y)]+=mass
                else:
                    bb=b|(1<<y)
                    if (aa,bb)==(a,b):
                        stay+=mass
                    else:
                        child=recurse(aa,bb)
                        for j,v in enumerate(child):
                            ans[j]+=mass*v
        return tuple(v/(1-stay) for v in ans)
    sample=recurse(0,0)
    assert all(v==F(1,h+k) for v in sample[:-2])
    success=(h+theta)/(h+k)
    target=[v/success for x,v in zip(common,sample[:-2]) if x<2*n]
    anchor=sum(v*theta/k for x,v in zip(common,sample[:-2]) if x>=2*n)/success
    assert target==[1/(h+theta)]*h and anchor==theta/(h+theta)
    # Exact sample bills include rejected virtual-rounds and initial background reference.
    for scale in (F(7,3),F(11)):
        assert n*(scale*theta/n)/scale==theta
    return {"N":n,"h":h,"theta":str(theta),"K":k,"augmented_each_common":str(sample[0]),
            "attempt_acceptance":str(success),"final_anchor":str(anchor),
            "final_each_background":str(target[0]),"mean_p_raw":str(sample[-2]/success),
            "mean_q_raw_with_reference":str(dq_cost+sample[-1]/success),
            "paid_distinct_scores":2,"memo_states":recurse.cache_info().currsize}


def main():
    a=exact_anchor(3,1,F(3,2));b=exact_anchor(3,2,F(5,2))
    scores=enumeration()
    excludes=[(p,q) for p,q in hidden_worlds(3,2,1) if not p&1 and not q&2]
    assert excludes and all((p&q)==4 for p,q in excludes)
    c=[{"D":d,"N":n,"h":h,"score_price":lam,
        "max_certified_return_by_integer_budget":capped_certification(d,n,h,lam,4)}
       for d,n,h,lam in ((3,2,1,1),(5,2,1,1),(5,2,1,2),(6,3,2,2))]
    print(json.dumps({"hidden_support_dp":c,"elimination_3point_example":"two negative queries force third label",
                      "enumeration":scores,"anchor_checks":[a,b]},indent=2))


if __name__=="__main__":
    main()
