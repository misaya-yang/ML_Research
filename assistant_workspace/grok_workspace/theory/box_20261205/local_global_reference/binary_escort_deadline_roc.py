"""Binomial ROC for exact escort completion, no external dependencies."""
from decimal import Decimal as D, localcontext
from math import comb


def binomial(n, p):
    return [D(comb(n,j))*p**j*(1-p)**(n-j) for j in range(n+1)]


def escort(p, alpha):
    return p**alpha/(p**alpha+(1-p)**alpha)


def roc(p_mass, r_mass, size):
    value = D(0)
    for pp, rr in sorted(zip(p_mass,r_mass),key=lambda x:x[0]/x[1],reverse=True):
        used = min(size,rr)
        value += pp*used/rr
        size -= used
        if not size:
            break
    return value


if __name__=="__main__":
    with localcontext() as ctx:
        ctx.prec=70
        p,r,a=D(".5"),D(".75"),D("2.75")
        n,m,k=64,32,19
        u=sum(binomial(m,escort(p,a))[:k+1])
        v=sum(binomial(m,escort(r,a))[:k+1])
        w=roc(binomial(n,p),binomial(n,r),v)
        cap=1-u+w
        print(f"target={u:.10f} alt={v:.10g} raw_roc={w:.10f} delivery_upper={cap:.10f}")
        assert D(".14750") < cap < D(".14751")
