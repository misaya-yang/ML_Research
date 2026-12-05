#!/usr/bin/env python3
"""Exact group compiler at the original CALM exponent 11/4 (32 outputs)."""
import argparse
from collections import defaultdict
from fractions import Fraction as F
import hashlib
import json
from math import comb,ceil,erf,sqrt,isqrt
from pathlib import Path
from random import SystemRandom,Random

A,B,N,M,ELL,H=11,4,248,32,40,1<<40
TABLE=Path(__file__).with_name("RATIONAL_275_32_EXACT_TABLE.json")
# Only this positive-coefficient fixture runs.
PIN="dec49e3757e59fa33bb57f422797b7d525f3f7ed5ac2c44fbee38283271c46b5"


def poly(s,n,ell):
    a=[0]*(s*n+ell+1)
    ec=[comb(ell,j) for j in range(ell+1)]
    for i in range(n+1):
        d=comb(n,i)
        for j,e in enumerate(ec):
            a[s*i+j]+=d*e
    return a


def build(n=N, ell=ELL):
    N, ELL = n, ell
    X=poly(B,N,ELL); Y=poly(A,M,ELL)
    Yp=[(i,v) for i,v in enumerate(Y) if v]
    s=A/B
    sd=sqrt(max(.2,N-s*s*M))/2
    h=defaultdict(dict)
    for j in range(M+1):
        mu=N/2+s*(j-M/2)
        for c in range(max(ceil(A*j/B),int(mu-8*sd)),
                       min(N-ceil(A*(M-j)/B),int(mu+8*sd))+1):
            v=(erf((c-mu+.5)/(sd*sqrt(2)))-erf((c-mu-.5)/(sd*sqrt(2))))/2
            w=v*comb(M,j)*2**(N-M)/comb(N,c)
            if w>1e-30:
                h[c][j]=w
    Q=defaultdict(list)
    for c,r in h.items():
        d=max(1,sum(r.values()))
        f=comb(N,c)
        for j,v in r.items():
            w=int(v*H/d)
            if w:
                Q[j].append((c,w,w*f))
    out=[]
    for j,r in Q.items():
        sub=defaultdict(int)
        for c,w,x in r:
            k=B*c-A*j
            for v,vv in Yp:
                sub[k+v]+=vv*x
        scale=(1,1)
        a0=H*comb(M,j)
        for k,v in sub.items():
            p=a0*X[k]
            if scale[0]*v>p*scale[1]:
                scale=(p,v)
        for c,w,_ in r:
            t=w*scale[0]//scale[1]
            if t:
                out.append([c,j,t])
    return sorted(out)


def bit(f):
    x=f()
    if type(x) is not int or x not in (0,1):
        raise ValueError("opaque binary input required")
    return x


def fractional_match(label,draw,r,frac):
    j=1
    while True:
        if draw()==label:
            return True
        if r.randrange(B*j)<frac:
            return False
        j+=1


def root(draw,r):
    while True:
        a=r.randrange(2)
        if fractional_match(a,draw,r,1):
            return a


def scalar(draw,r):
    while True:
        a=draw()
        # one initial p-input proposal plus one integer match, then power .75
        if draw()==a and fractional_match(a,draw,r,3):
            return a


def pick(row,total,r):
    q=r.randrange(total)
    for k,w in row:
        if q<w:
            return k
        q-=w
    return None


class Exact275:
    def __init__(self):
        raw=TABLE.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=PIN:
            raise ValueError("wrong ternary-free rational-power fixture")
        self.X=poly(B,N,ELL); self.Y=poly(A,M,ELL)
        self.by_c=defaultdict(list); self.by_y=defaultdict(list)
        for c,b,w in json.loads(raw):
            assert B*c>=A*b and B*(N-c)>=A*(M-b)
            self.by_c[c].append((b,w))
            self.by_y[b].append((B*c,w*comb(N,c)))
        assert all(sum(w for b,w in a)<=H for a in self.by_c.values())

    def weight(self,k,b):
        z=k-A*b
        q=H*comb(M,b)*self.X[z] if 0<=z<len(self.X) else 0
        for shift,w in self.by_y[b]:
            j=k-shift
            if 0<=j<len(self.Y):
                q-=w*self.Y[j]
        return q

    def run(self,source,rng=None,stats=None):
        rng=SystemRandom() if rng is None else rng
        used=0
        def draw():
            nonlocal used
            v=bit(source);used+=1;return v
        seen=set()
        for _ in range(8):
            seen.add(draw())
            if len(seen)==2:
                break
        if len(seen)<2:
            w=tuple(scalar(draw,rng) for _ in range(M));route="support-safe-serial"
        else:
            c=sum(draw() for _ in range(N))
            b=pick(self.by_c[c],H,rng)
            route="fast"
            if b is None:
                v=sum(scalar(draw,rng) for _ in range(M))
                u=sum(root(draw,rng) for _ in range(ELL))
                k=B*c+A*v+u
                vals=[self.weight(k,j) for j in range(M+1)]
                if min(vals)<0 or not sum(vals):
                    raise AssertionError("uncertified signed coefficient fixture")
                b=pick(list(enumerate(vals)),sum(vals),rng)
                route="exact-residual"
            w=[0]*(M-b)+[1]*b;rng.shuffle(w);w=tuple(w)
        if stats is not None:
            stats.update(logical=used,route=route)
        return w

    def run_marked(self,source,label,rng=None,stats=None):
        got=([],[])
        def draw():
            q=source(); b=label(q)
            if type(b) is not int or b not in (0,1):
                raise ValueError("bad marked label")
            got[b].append(q)
            return b
        return tuple(got[b].pop() for b in self.run(draw,rng,stats))


def root_hi2():
    # upper and lower directed 2^(1/4) via repeated integer square-root.
    s=10**12
    a=isqrt(isqrt(2*s**4))
    return F(a,s),F(a+1,s)


def fourth_bounds(x):
    s=10**12
    a=isqrt(isqrt(x.numerator*s**4//x.denominator))
    return F(a,s),F(a+1,s)


def near_certificate(solver):
    from binary_alt_independent_audit import bound_interval
    weights=[sum(w for b,w in solver.by_c[k]) for k in range(N+1)]
    lo,hi=F(9,20),F(11,20)
    t0=F(1,2)
    a,b=fourth_bounds(lo); c,d=fourth_bounds(hi); e,f=fourth_bounds(t0)
    # numerator and denominator are both symmetric convex power sums.
    num_hi=2+lo*b**3+hi*d**3; num_lo=2+e**3
    den_hi=lo*lo*b**3+hi*hi*d**3; den_lo=fourth_bounds(t0)[0]**3/2
    direct_lo=M*num_lo/den_hi; direct_hi=M*num_hi/den_lo
    fast,_=bound_interval(weights,H,9,11,20)
    fallback=1-lo**8-hi**8
    joint=256+(1-fast)*(direct_hi+ELL/lo+63)
    paid=fallback*joint+(1-fallback)*(8+direct_hi+63)
    assert joint<8+direct_hi+63 and paid<direct_lo
    return direct_lo,paid,fallback*fast


def serial_fair_early_upper(cap=256):
    """Outward 320-bit convolution gives a certified best-case cap count."""
    D=1<<320
    upper=lambda x:(x.numerator*D+x.denominator-1)//x.denominator
    up=lambda x:(x+D-1)//D
    hit=[0]*(cap+1); fail=hit.copy(); keep=F(1)
    fail[2]=D//2
    for j in range(1,cap-1):
        # After the paid two-draw matching proposal, powers of two
        # account for the matching event and the entire root prefix.
        hit[j+2]=upper(keep*F(1,2**(j+1)))
        fail[j+2]=upper(keep*F(3,4*j*2**(j+1)))
        keep*=1-F(3,4*j)
    full=hit.copy()
    for j in range(1,cap+1):
        full[j]+=up(sum(full[j-k]*fail[k] for k in range(1,j+1)))
    r=[D]+[0]*cap
    for _ in range(M):
        r=[up(sum(r[j-k]*full[k] for k in range(j+1))) for j in range(cap+1)]
    return {q:F(sum(r[:q+1]),D) for q in range(64,cap+1,64)}


def audit():
    solver=Exact275()
    t=(json.dumps(build(),separators=(",",":"))+"\n").encode()
    assert t==TABLE.read_bytes()
    checked=0
    for b in range(M+1):
        for k in range(B*N+A*M+ELL+1):
            assert solver.weight(k,b)>=0
            checked+=1
    f=F(sum(sum(w for b,w in r)*comb(N,c) for c,r in solver.by_c.items()),H*2**N)
    a,b=root_hi2()
    # Direct conditional fair scalar expected raw = 2 + 4*2^(.75).
    lower=M*(2+4*a**3)
    upper=M*(2+4*b**3)
    guard=1-F(2,2**8)
    paid=guard*(256+(1-f)*(upper+2*ELL+63))+(1-guard)*(8+upper+63)
    assert paid<F(266,1) and lower>279
    near_lo,near_paid,near_early=near_certificate(solver)
    serial_CDF=serial_fair_early_upper()
    serial_first=serial_CDF[256]
    old_paid=320-64*sum(serial_CDF.values())
    assert serial_first<F(50,100) and old_paid>300
    r=Random(27548)
    test={}
    for p,q,reps in ((0,1,3),(1,1,3),(1,2,64),(3,10,12)):
        for j in range(reps):
            c=0
            def src():
                nonlocal c
                c+=1
                return (c,int(r.randrange(q)<p))
            d={}
            y=solver.run_marked(src,lambda a:a[1],r,d)
            assert len(y)==len(set(y))==M and c==d["logical"]
            if p in (0,q):
                assert all(k==bool(p) for i,k in y)
            test[d["route"]]=test.get(d["route"],0)+1
    assert test["exact-residual"]>1
    return {"table_sha256":PIN,"coefficient_tests":checked,"certified_all_labels_marked":True,
        "raw_fast":N,"outputs":M,"alpha":"11/4","paid_support_pilot_at_most":8,
        "fair_first256_delivery_lower":float(guard*f),"fair_complete_joint_paid_mean_upper":float(paid),
        "fair_direct_exact_logical_mean_lower":float(lower),
        "fair_direct_serial_first256_delivery_upper":float(serial_first),
        "fair_direct_serial_paid_mean_lower":float(old_paid),
        "fair_joint_over_direct_paid_ratio_upper":float(paid/old_paid),
        "uniformly_finite_global_expectation":True,
        "near_interval":[.45,.55],"near_joint_paid_mean_upper":float(near_paid),
        "near_direct_logical_lower":float(near_lo),
        "near_joint_four_burst_delivery_lower":float(near_early),
        "runtime_routes":test}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--emit-fixture",action="store_true")
    a=ap.parse_args()
    if a.emit_fixture:
        raw=(json.dumps(build(),separators=(",",":"))+"\n").encode()
        TABLE.write_bytes(raw)
        print(hashlib.sha256(raw).hexdigest())
    else:
        print(json.dumps(audit(),sort_keys=True,indent=2))
