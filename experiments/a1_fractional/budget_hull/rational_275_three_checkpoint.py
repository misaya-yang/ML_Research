#!/usr/bin/env python3
"""Three-checkpoint exact binary factory for alpha=11/4 and 32 marked outputs."""
from collections import defaultdict
from fractions import Fraction as F
from hashlib import sha256
import json
from math import comb
from pathlib import Path
from random import Random,SystemRandom

from binary_residual_runtime import product_coeff
from rational_275_escort_32 import bit,pick,root,root_hi2,scalar,serial_fair_early_upper

A,D,M,H,MIN,N0,N1,ELL=11,4,32,1<<40,88,192,256,48
E=N1-N0
P=Path(__file__).with_name("RATIONAL_275_THREE_CHECKPOINT_TABLE.json")
PIN="736d15dc479e73d12f43151ff66e75a55747a603988237951503ec87c631d7de"

def early_prefix(c,n):
    return F(comb(c,MIN)+comb(n-c,MIN),comb(n,MIN))


class ThreeCheckpointExact275:
    def __init__(self):
        raw=P.read_bytes()
        if sha256(raw).hexdigest()!=PIN:
            raise ValueError("unrecognized exact three-stage fixture")
        obj=json.loads(raw)
        if obj["ell"]!=ELL:
            raise ValueError("root smoothing different from audited budget")
        self.rows=[tuple(tuple(z) for z in obj[k]) for k in ("early","late")]
        self.weights=[defaultdict(list),defaultdict(list)]
        for i,(n,t) in enumerate(zip((N0,N1),self.rows)):
            for c,b,w in t:
                if not (0<=c<=n and 0<=b<=M and 0<w<=H and
                        D*c>=A*b and D*(n-c)>=A*(M-b)):
                    raise ValueError("unsafe or impossible supported count")
                if any(old==b for old,_ in self.weights[i][c]):
                    raise ValueError("duplicate kernel entry")
                self.weights[i][c].append((b,w))
        self.sums=[tuple(sum(w for _,w in self.weights[i][c]) for c in range(n+1))
                   for i,n in enumerate((N0,N1))]
        self.late_budget=[]
        for c in range(N0+1):
            if F(self.sums[0][c],H)+early_prefix(c,N0)>1:
                raise ValueError("first large stage exceeds remaining raw count row")
        for c in range(N1+1):
            lift=F(sum(comb(N0,a)*comb(E,c-a)*self.sums[0][a]
                       for a in range(max(0,c-E),min(c,N0)+1)),H*comb(N1,c))
            r=1-early_prefix(c,N1)-lift
            if r<F(self.sums[1][c],H):
                raise ValueError("second large stage exceeds remaining lifted count row")
            self.late_budget.append(r)
        self.coeff=self.verify_coefficients()

    def verify_coefficients(self):
        X=product_coeff([(1,ELL),(D,N1)])
        aux=[product_coeff([(1,ELL),(A,M),(D,N1-n)]) for n in (MIN,N0,N1)]
        cols=[[H*comb(M,b)*a for a in X] for b in range(M+1)]
        for b in (0,M):
            # D*MIN == A*M; relative shift is zero for either anchor.
            for j,v in enumerate(aux[0]):
                cols[b][j]-=H*v
        for i,(n,entries) in enumerate(zip((N0,N1),self.rows)):
            for c,b,w in entries:
                off=D*c-A*b
                value=comb(n,c)*w
                for j,v in enumerate(aux[i+1]):
                    cols[b][off+j]-=value*v
        if not all(min(row)>=0 for row in cols):
            raise ArithmeticError("negative exact polynomial certificate")
        # Independently audit the cancellation needed by actual failed raw c:
        # sum_b t^(A*b)*E_b(t) = (1+t)^ELL (1+t^A)^M
        #                          * sum_c H*C(N1,c)*Pr(fail|c)*t^(D*c).
        combined=[0]*(len(X)+A*M)
        for b,v in enumerate(cols):
            for j,z in enumerate(v):
                combined[A*b+j]+=z
        wanted=[0]*len(combined)
        for c,r in enumerate(self.late_budget):
            left=comb(N1,c)*(H*r-self.sums[1][c])
            if left.denominator!=1 or left<0:
                raise ArithmeticError("miss-count mass is not a nonnegative integer")
            for j,z in enumerate(aux[-1]):
                wanted[D*c+j]+=int(left)*z
        if combined!=wanted:
            raise ArithmeticError("proposed residual and stopped-input law do not match")
        return cols

    def run(self,source,coins=None,stats=None):
        coins=SystemRandom() if coins is None else coins
        used=0
        def draw():
            nonlocal used
            x=bit(source)
            used+=1
            return x
        def conditional(count,stage,remaining):
            if remaining<=0:
                raise RuntimeError("zero-probability surviving state")
            den=remaining.numerator*H
            row=((b,w*remaining.denominator) for b,w in self.weights[stage][count])
            return pick(row,den,coins)
        c=sum(draw() for _ in range(MIN))
        if c in (0,MIN):
            b=M if c else 0
            route="certain-unanimous-prefix"
        else:
            c+=sum(draw() for _ in range(N0-MIN))
            b=conditional(c,0,1-early_prefix(c,N0))
            route="checkpoint-192"
            if b is None:
                c+=sum(draw() for _ in range(N1-N0))
                b=conditional(c,1,self.late_budget[c])
                route="checkpoint-256"
            if b is None:
                v=sum(scalar(draw,coins) for _ in range(M))
                u=sum(root(draw,coins) for _ in range(ELL))
                k=D*c+A*v+u
                vals=[a[k-A*b] if 0<=k-A*b<len(a) else 0
                      for b,a in enumerate(self.coeff)]
                if not sum(vals):
                    raise ArithmeticError("zero residual support on an actual event")
                b=pick(enumerate(vals),sum(vals),coins)
                route="exact-repair"
        w=[0]*(M-b)+[1]*b
        coins.shuffle(w)
        if stats is not None:
            stats.update(logical=used,route=route)
        return tuple(w)

    def run_marked(self,source,label,coins=None,stats=None):
        tape=([],[])
        def draw():
            x=source()
            b=label(x)
            if type(b) is not int or b not in (0,1):
                raise ValueError("expected opaque binary labels")
            tape[b].append(x)
            return b
        return tuple(tape[b].pop() for b in self.run(draw,coins,stats))

    def probability(self,p,stage):
        q=1-p
        out=p**MIN+q**MIN
        for i,t in enumerate((N0,N1)):
            if i>stage:
                break
            out+=sum(F(w,H)*comb(t,c)*p**c*q**(t-c)
                     for c,w in enumerate(self.sums[i]))
        return out


def audit():
    x=ThreeCheckpointExact275()
    z=root_hi2()[1]
    fair=F(1,2)
    p0=x.probability(fair,-1)
    p1=x.probability(fair,0)
    p2=x.probability(fair,1)
    raw=M*(2+4*z**3)+2*ELL+63
    mu=256-128*p0-64*(p1-p0)+(1-p2)*raw
    serial=serial_fair_early_upper()
    base=64*(1+sum(1-h for h in serial.values()))
    assert p1>F(1632,10000) and p2>F(9848,10000) and mu<F(25221,100)
    branches=defaultdict(int)
    for i in range(384):
        a,r=Random(61781+i*31),Random(1523+i*19)
        j=iter(range(1<<20))
        p=(i%33)/32
        stats={}
        w=x.run_marked(lambda:(next(j),int(a.random()<p)),lambda z:z[1],r,stats)
        assert len(w)==len({k for k,_ in w})==M
        assert all(0<=k<stats["logical"] for k,_ in w)
        if p in (0,1):
            assert stats["logical"]==MIN and all(b==p for _,b in w)
        branches[stats["route"]]+=1
    assert set(branches)=={"certain-unanimous-prefix","checkpoint-192","checkpoint-256","exact-repair"}
    return {"table_sha256":PIN,"p_fair_at_192":float(p1),"p_fair_at_256":float(p2),
            "fair_paid_upper":float(mu),"fair_direct_serial_paid_lower":float(base),
            "deterministic_raw_optimum":MIN,
            "nonnegative_coefficients":sum(map(len,x.coeff)),
            "path_smoke":dict(branches)}

if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True))
