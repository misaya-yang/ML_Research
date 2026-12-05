"""Directed integer enclosures for 48 old CALM calibration intervals. No native claims."""
from bisect import bisect
from fractions import Fraction
from functools import reduce
from math import comb,gcd
from pathlib import Path
import argparse,hashlib,json

from rational_275_first_then_final import components
from rational_275_three_checkpoint import A,D,M,ELL,N1,H

NAMES=('independent_change','opt_change','change_reduction',
       'independent_hamming','opt_hamming','hamming_reduction','repair',
       'shared_ranks_change','shared_ranks_hamming','shared_ranks_hamming_reduction',
       'monotone_change','monotone_change_reduction','diagonal_independent_residual_hamming',
       'diagonal_independent_residual_hamming_reduction')
TICK=10**12
S=10**22
def ceil(a,b):return -((-a)//b)
def lcm(a,b):return a//gcd(a,b)*b

def coefficient_arrays():
    sol,F,_=components()
    degree=D*N1+A*M+ELL
    ax=[0]*(A*M+ELL+1)
    for v in range(M+1):
        for u in range(ELL+1):
            ax[A*v+u]+=comb(M,v)*comb(ELL,u)
    den=[0]*(degree+1); num=[[0]*(degree+1) for _ in NAMES]
    mcom=[comb(M,i) for i in range(M+1)]
    common=reduce(lcm,mcom); qcom=[common//v for v in mcom]
    G=[];Gsum=[];Gsum1=[]
    for k in range(degree+1):
        row=[r[k-A*j] if 0<=k-A*j<len(r) else 0 for j,r in enumerate(sol.coeff)]
        G.append(row);Gsum.append(sum(row));Gsum1.append(sum(j*v for j,v in enumerate(row)))
    for c in range(N1+1):
        f=F[c]; fs=sum(f);af=sum(j*v for j,v in enumerate(f));cb=comb(N1,c)
        miss=(sol.late_budget[c]*H-sol.sums[1][c])*cb
        assert miss.denominator==1 and 0<=miss<=cb*H
        for l,w in enumerate(ax):
            k=c*D+l
            den[k]+=cb*w
            if not w or not miss:continue
            g=G[k];gs=Gsum[k];ag=Gsum1[k]
            assert gs>0
            z=fs*gs
            e=sum((a*b)*m for a,b,m in zip(f,g,qcom))
            noldc=z*common-e;doldc=z*common
            noldh=(af*gs+ag*fs)*M-2*af*ag;doldh=M*z
            sf=sg=sc=sh=mon=shmean=pa=pb=sp=sq=spq=0
            for a,b in zip(f,g):
                aa=a*gs;bb=b*fs; d=aa-bb
                op=min(sf+aa,sg+bb)-max(sf,sg)
                mon+=max(0,op)
                sc+=abs(d);sf+=aa;sg+=bb;sh+=abs(sf-sg)
                shmean+=sf*(z-sg)+sg*(z-sf)
                pa+=max(0,d);pb+=max(0,-d);sp+=pa;sq+=pb;spq+=pa*pb
            assert sf==sg==z and sc%2==0 and pa==pb==sc//2
            nnewc=sc//2;nnewh=sh
            nrank=z-sum(a*b for a,b in zip(f,g))
            nmon=z-mon
            nres=((sp+sq)*pa-2*spq) if pa else 0
            dres=(pa*z) if pa else 1
            nums=(noldc,doldc,nnewc,z,noldc*z-nnewc*doldc,doldc*z,
                  noldh,doldh,nnewh,z,noldh*z-nnewh*doldh,doldh*z,1,1,
                  nrank,z,shmean,z*z,shmean-sh*z,z*z,
                  nmon,z,nmon-nnewc,z,nres,dres,nres*z-sh*dres,dres*z)
            ratio=int(miss)*w
            for j,(a,b) in enumerate(zip(nums[::2],nums[1::2])):
                assert 0<=a<=M*b
                num[j][k]+=ratio*(a*S//b)
    assert all(v>0 for v in den)
    return den,num


def poly_bounds(coef,j,res):
    """Directed Horner: both results are in raw coefficient units, not divided by denominator."""
    a=b=coef[-1]
    for v in reversed(coef[:-1]):
        a=(a*j)//res+v;b=ceil(b*j,res)+v
    return a,b


def tbin(p,res):
    # Largest j for which (j/res)^4/(1+(j/res)^4) <= p, including equality.
    a,b=0,res
    u,v=p.numerator,p.denominator-p.numerator
    while b**4*v<=u*res**4:b*=2
    while b-a>1:
        m=(a+b)//2
        if m**4*v<=u*res**4:a=m
        else:b=m
    return a


def sample_grid(den,num,bins,res):
    vals={}
    for j in sorted(set(bins)|{i+1 for i in bins}):
        vals[j]=(poly_bounds(den,j,res),[poly_bounds(n,j,res) for n in num])
    ret={}
    for j in bins:
        (dlo,_),left=vals[j]; (_,dhi),right=vals[j+1]
        # positive coefficient polynomials are monotone in t; floor quantization <
        # 1/S in expectation because coefficients normalized by H*D(t) count a sublaw.
        ret[j]=[(TICK*a[0]//(H*S*dhi),ceil(TICK*b[1],H*S*dlo)+ceil(TICK,S))
                 for a,b in zip(left,right)]
    return ret


def mixture(src,den,num,res,cover):
    radius=Fraction(152,10000) if cover else 0
    which=[];ids=set()
    for c,n in src:
        p=Fraction(c,n);i0=tbin(max(0,p-radius),res);i1=tbin(min(1,p+radius),res)
        which.append(range(i0,i1+1));ids.update(which[-1])
    val=sample_grid(den,num,ids,res)
    out={}
    for h,k in enumerate(NAMES):
        l=sum(min(val[j][h][0] for j in x) for x in which)
        u=sum(max(val[j][h][1] for j in x) for x in which)
        out[k]=[l//len(src)/TICK,ceil(u,len(src))/TICK]
    return out

def main():
    a=argparse.ArgumentParser();a.add_argument('--dev48',type=Path,required=True);a.add_argument('--out',type=Path);a.add_argument('--grid',type=int,default=10000);args=a.parse_args()
    s=args.dev48.read_bytes();sha=hashlib.sha256(s).hexdigest()
    assert sha=='8b80357ed6b8bfd4ded2d218f20c72404e73951886f8499f922ad21f65c538fa'
    rows=json.loads(s)['contexts']
    src=[(r['count_b'],r['n']) for r in rows]
    assert len(src)==48 and set(n for c,n in src)=={16384} and len({r['id'] for r in rows})==48
    for r in rows:
        p=r['count_b']/r['n']
        assert r['interval'][0]>=p-.0152 and r['interval'][1]<=p+.0152
    d,nu=coefficient_arrays()
    plug=mixture(src,d,nu,10**11,False)
    band=mixture(src,d,nu,args.grid,True)
    out={'source':sha,'fixed_equal_weight_dev_contexts':len(src),'calibration_radius':'0.0152 per independently estimated p; inherited simultaneous 95% source confidence',
         'scope':'population expectations within this fixed panel; no new GPU, no latency or 6j path claim',
         'couplings':'independent=count/order original; opt=online common diagonal/monotone-residual counts, common rank order; no change in marginal marked laws',
         'numeric':'directed-integer polynomial Horner intervals at rational fourth-root odds; all digits outward to 1e-12, floating JSON display only',
         'certifying_grid_denominator':args.grid,'fixed_p_hat_certified':plug,'simultaneous_source_95pct_enclosure':band}
    print(json.dumps(out,indent=2))
    if args.out:args.out.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
