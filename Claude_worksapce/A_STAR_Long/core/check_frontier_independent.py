"""Independent rational enumeration of hidden orientation decision bound."""
from fractions import Fraction as F
from itertools import product
from math import prod

def exact(M,n,rho):
    orient=list(product((0,1),repeat=M))
    labels=list(range(2*M))
    high=lambda x,o: x%2==o[x//2]
    def law(o): return [F(rho if high(x,o) else 1,M*(rho+1)) for x in labels]
    pmf={o:law(o) for o in orient}; totals={o:F(0) for o in orient}; mean_post=F(0)
    for pth in product(labels,repeat=n):
        cnt=[pth.count(x) for x in labels]
        odds=[cnt[x]-cnt[x^1] for x in labels]; maxd=max(odds)
        weights={o:prod(pmf[o][x] for x in pth) for o in orient}
        prob=sum(weights.values())/len(orient)
        posts=[sum(weights[o] for o in orient if high(x,o))/sum(weights.values()) for x in labels]
        best=[x for x in labels if odds[x]==maxd]
        val=F(rho**maxd,1+rho**maxd)
        assert val==max(posts) and all(posts[x]==val for x in best)
        for o in orient:
            totals[o]+=weights[o]*F(sum(high(x,o) for x in best),len(best))
        mean_post+=prob*val
    assert all(q==mean_post for q in totals.values())
    return mean_post

if __name__=='__main__':
    tests=0
    for M,nmax in ((1,8),(2,6),(3,4)):
        for rho in (2,3):
            for n in range(nmax+1):
                q=exact(M,n,rho)
                tests+=1
                if M==2 and rho==2: print('M=2 rho=2 n=',n,'Q-high=',str(q))
    a=2.75;rho=2
    h=lambda j:rho**j/(1+rho**j)
    print('cells checked',tests)
    print('alpha=2.75 rho=2; E(q_alpha high)=',h(a),'critical TV tolerance',h(a)-h(2))
