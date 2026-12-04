"""All-law exact competitive certificate at alpha=11/4, using size-biased third moments.
Run: python verify_p4_moments.py b181f44-theory_pro/verification/fixed_ratio_check.py [target]
"""
from fractions import Fraction as Q
from functools import lru_cache
from math import factorial
import argparse, hashlib, runpy,json
from pathlib import Path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('baseline');ap.add_argument('target',default='21')
    args=ap.parse_args(); path=Path(args.baseline);source=path.read_bytes()
    assert hashlib.sha1(b'blob '+str(len(source)).encode()+b'\0'+source).hexdigest()=='9ddf4c40bb143a7b2a6c4d284a63450482ccc323'
    G=runpy.run_path(str(path),run_name='p4_original')['box'].__globals__;T=Q(args.target)
    root_bounds,m_upper=G['root_bounds'],G['m_upper']
    @lru_cache(None)
    def B_coef(a,m1,avg,twosq):
        # a=max z, m1=sum z^3, avg bounds the mean of two distinct z-s, twosq bounds their squared sum
        m=m_upper(m1)
        rho=min(Q(71,125),1-(1+avg*m)**-2)
        if twosq<1:
            r=root_bounds(1-twosq,2,hi=1)[0]
            if r>0:
                v=min(Q(2),2*avg*m_upper(min(a/r,m1/r**3))/r)
                if v<2:
                    n=17 if v<1 else 16
                    ex=sum((-v)**j/factorial(j) for j in range(n+1))
                    rho=min(rho,(1+(v-1)*ex)/2)
        eta=(1+1/(1+2*a*m))/6
        # H3 = upper bound for E[(lambda V)^3]; Rayleigh moment recursion.
        ray=[Q(1),Q(627,500)]
        for j in range(2,10):ray.append(j*ray[j-2])
        # Identity for Rayleigh: E[Y^j]=j E[Y^(j-2)].
        cf=[Q(1),m1/3,m1*m1/18]
        hv3=sum(cf[i]*cf[j]*cf[k]*ray[3+i+j+k] for i in range(3) for j in range(3) for k in range(3))
        T3=m**3*m1+m*m*m1*hv3/3
        B=3-eta+min(1-eta+Q(11,7)*rho**2/(1-rho),Q(11,7)*rho/(1-rho),T3/(1-rho))
        return root_bounds(8*m,4)[1]*B
    def cap(D,H,power):
        if H<=0 or D>=H: return Q(1)
        return root_bounds((D/H)**power,7,hi=1)[1]
    def box(dl,du,hl,hu):
        if hl**8>du:return None
        w0=Q(81,50) if hl**64>du else Q(81,50)*root_bounds(hl**64/du,21,hi=1)[0]
        lb=max((1+11*dl)/4,w0)
        a=Q(1) if hl==0 or du**22>=hl**36 else root_bounds(du**22/hl**36,63,hi=1)[1]
        if hl and du<hl:
            # M4 <= M1 D^(3/7), from M4 <= M1^(7/10) M11^(3/10).
            # A'=||z||_{9/2} <= (D/H)^(20/63)
            a=min(a,root_bounds((du/hl)**20,63,hi=1)[1])
        m1=min(a,cap(du,hl,4)); avg=Q(429,500)*a; twosq=Q(147,100)*a*a
        u=2+B_coef(a,m1,avg,twosq)*hu
        if u<T*lb:return u/lb
        # If U/OPT >=target, then OPT/R <=u/target. Under this hypothesis score gives
        # w_(1)<=D+(u/target)/alpha^2 and w_(2)<=(u/target)/alpha^2.
        # Refine caps and iterate. Otherwise the original claim is already established.
        for _ in range(3):
            top=du+Q(16,121)*u/T;second=Q(16,121)*u/T
            aa=min(a,cap(top,hl,4)); bb=min(aa,cap(second,hl,4))
            av=min(avg,(aa+bb)/2,cap((top+second)/2,hl,4))
            sq=min(twosq,aa*aa+bb*bb)
            unew=2+B_coef(aa,min(m1,aa),av,sq)*hu
            if unew==u: break
            u=min(u,unew)
            if u<T*lb: return u/lb
        return u/lb
    G['box']=box;G['TARGET']=T
    print(json.dumps(G['cover'](),indent=2))
if __name__=='__main__': main()
