"""Standalone exact sign and microbatch cost receipt for the thinned table."""
import json
from fractions import Fraction as F
from math import comb, sqrt
from random import Random
from binary_alt_independent_runtime import ColumnThinnedExact, PaidRows64, ROW_SHA, construct
from binary_exact_fast_runtime import TABLE_SHA256


def coefficient_scan(f,a,bcoef):
    n,m,h=f.n,f.m,f.den
    cols=[[] for _ in range(m+1)]
    for c,row in f.rows.items():
        for b,w in row:
            cols[b].append((2*c,w*comb(n,c)))
    checked=zeros=0
    for b,terms in enumerate(cols):
        for k in range(2*n+3*m+17):
            j=k-3*b
            target=h*comb(m,b)*a[j] if 0<=j<len(a) else 0
            sub=sum(w*bcoef[k-i] for i,w in terms if 0<=k-i<len(bcoef))
            if sub>target:raise AssertionError((b,k,"negative residual"))
            checked+=1; zeros+=sub==target
    return {"all_integer_coefficients":checked,"zero_coefficients":zeros}


def bound_interval(weights,h,lo,hi,den):
    # Express the success polynomial in Bernstein form on [lo/den,hi/den].
    # Its jth coefficient is the average row-success for a Poisson binomial
    # with j upper-endpoint trials, n-j lower-endpoint trials.
    n=len(weights)-1
    Q=[comb(n,k)*lo**k*(den-lo)**(n-k) for k in range(n+1)]
    values=[]
    for j in range(n+1):
        assert sum(Q)==den**n
        values.append(sum(w*q for w,q in zip(weights,Q)))
        if j==n:break
        cut=[];v=0
        for k in range(n):
            v,rem=divmod(Q[k]-lo*v,den-lo); assert rem==0
            cut.append(v)
        Q=[(den-hi)*(cut[k] if k<n else 0)+hi*(cut[k-1] if k else 0) for k in range(n+1)]
    return F(min(values),h*den**n),values.index(min(values))


def serial_physical(p,m=128):
    # Exact lower bound on 64*ceil(T/64) when T>=2m+Bin(m, theta).
    theta=2*p*(1-p)
    return sum(64*((2*m+k+63)//64)*comb(m,k)*theta**k*(1-theta)**(m-k) for k in range(m+1))


def max_serial_five_packs(p,m=128):
    theta=2*p*(1-p)
    return sum(comb(m,k)*theta**k*(1-theta)**(m-k) for k in range(320-2*m+1))


def report():
    f,a,bcoef,scales=construct()
    x=ColumnThinnedExact()
    n,m,h=f.n,f.m,f.den
    sign=coefficient_scan(f,a,bcoef)
    assert sign=={"all_integer_coefficients":127581,"zero_coefficients":49536}
    for u,v in ((1,1),(3,4),(4,3)):
        # Independent pointwise homogeneous identity for count repair given fail.
        t=F(u,v); left=(1+t)**16*(1+t**2)**n; right=(1+t)**16*(1+t**3)**m
        fail=sum(F(h-sum(w for b,w in f.rows.get(c,[])),h)*comb(n,c)*t**(2*c) for c in range(n+1))
        summed=F(0)
        for b in range(m+1):
            target=comb(m,b)*t**(3*b)*left
            rem=target-right*sum(F(w,h)*comb(n,c)*t**(2*c) for c,row in f.rows.items() for bb,w in row if b==bb)
            assert rem>=0
            summed+=rem
        assert summed==right*fail
    weights=[sum(w for b,w in f.rows.get(c,[])) for c in range(n+1)]
    intervals=[]
    for lo,hi,den,inv in ((9,11,20,2010076),(2,3,5,2041242)):
        gate_at,j=bound_interval(weights,h,lo,hi,den)
        p=F(lo,den)
        ell_cost=F(inv,10**6)
        assert ell_cost**2*p*(1-p)>1
        scalar_upper=F(3414214,10**6)
        assert (scalar_upper-2)**2>2
        slow=m*scalar_upper+16*ell_cost
        raw=n+(1-gate_at)*slow
        # Exact buffer charges per request. Fast T=n always, slow padding<=63.
        physical=320*gate_at+(1-gate_at)*(n+slow+63)
        serial=serial_physical(p)
        # Simple rigorous Z bound from endpoint square roots, pi<22/7.
        sx,sy=((670821,741620) if den==20 else (632456,774597))
        l,r=F(sx,10**6),F(sy,10**6)
        assert l*l>p and r*r>(1-p)
        rootpi=F(1773,1000);assert rootpi**2>F(22,7)
        weighted=4*m/(rootpi*(p*l+(1-p)*r))
        # Convert exact rational to a *directed* 10^-6 decimal endpoint.
        up=lambda z:(z.numerator*10**6+z.denominator-1)//z.denominator/10**6
        dn=lambda z:(z.numerator*10**6//z.denominator)/10**6
        intervals.append(dict(range=[str(p),str(1-p)],all_p_fast_lower=dn(gate_at),
            worst_Bernstein_index=j,paid_logical_upper=up(raw),micro64_physical_upper=up(physical),
            any_separate_scalar_micro64_lower=dn(serial),disjoint_Weighted_prep_lower=dn(weighted),
            five_packs_any_separate_scalar_delivery_upper=up(max_serial_five_packs(p))))
    exact=[]
    for p in [F(1,4),F(2,5),F(9,20),F(1,2),F(11,20),F(3,5),F(3,4)]:
        xx,yy=p.numerator,p.denominator-p.numerator
        fast=sum(w*comb(n,c)*xx**c*yy**(n-c) for c,w in enumerate(weights))/F(h*p.denominator**n)
        z=float(p); direct=m*(1+sqrt(z)+sqrt(1-z))/(z**1.5+(1-z)**1.5)
        s=direct+16/sqrt(z*(1-z));r=1-float(fast)
        exact.append(dict(p=str(p),fast=float(fast),complete_raw_mean=n+r*s,
            micro64_physical_upper_diagnostic=(1-r)*320+r*(n+s+63),
            any_fresh_scalar_micro64_lower=float(serial_physical(p)),direct_CalmMendo_raw=direct,
            five_packs_any_separate_scalar_delivery_upper=float(max_serial_five_packs(p))))
    rng=Random(2026120524);routes={}; paid=True
    for p in [F(1,4),F(1,2),F(3,4)]:
        for rep in range(8):
            idx=[0]
            def rows():
                out=[]
                for _ in range(64):
                    idx[0]+=1; out.append((int(rng.randrange(p.denominator)<p.numerator),idx[0]))
                return out
            supplier=PaidRows64(rows)
            stats={}
            result=x.run_marked(supplier,lambda a:a[0],rng,stats)
            assert len({r[1] for r in result})==len(result)==m
            assert all(1<=r[1]<=stats['raw'] for r in result)
            assert supplier.logical==stats['raw'] and supplier.physical==((stats['raw']+63)//64)*64==idx[0]
            routes[stats['route']]=routes.get(stats['route'],0)+1
    assert set(routes)=={'residual','fast'}
    return dict(original_width6=TABLE_SHA256,alternative_canonical_integer_table=ROW_SHA,
        multiplier=dict(ordinary_rows=0,root_odds_coins=16,target_scalar_coins=128),sign_certificate=sign,
        exact_mass_identities=["1","3/4","4/3"],uniform_rational_envelopes=intervals,pointwise=exact,
        marked_paths=routes,physical_mock_checked=paid)

if __name__=='__main__':print(json.dumps(report(),indent=2,sort_keys=True))
