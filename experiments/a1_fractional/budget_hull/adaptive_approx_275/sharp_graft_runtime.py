"""Optimal shared-quantile graft. Gives the same raw-tape-conditional
observable laws, not the same bit-for-bit run as the old exact RNG."""
from monotone_graft_runtime import GraftRequest,J,M,H,pick,early_prefix,A,D,ELL,scalar,root,load,PIN_MAP
from fractions import Fraction as F
from random import SystemRandom
class LazyU:
    def __init__(self,coins):self.coins=coins;self.n=0;self.v=0
    def lt(self,z):
        if z<=0:return False
        if z>=1:return True
        while True:
            num=z.numerator<<self.n;den=z.denominator
            if (self.v+1)*den<=num:return True
            if self.v*den>=num:return False
            self.v=(self.v<<32)|self.coins.getrandbits(32);self.n+=32
class SharpGraftRequest(GraftRequest):
    def __init__(self,source,label,path,coins=None,prov=None,timing=None):
        self.ex,self.Q,self.pol,sha=load(path)
        if sha!=PIN_MAP['policy.json']:raise ValueError('requires pure comparator fingerprint')
        self.source,self.label=source,label;self.coins=coins or SystemRandom();self.prov=prov or SystemRandom()
        self.u=LazyU(timing or SystemRandom());self.used=0;self.c=0;self.marks=([],[])
        self.first=self.final=None;self.j=0;self.uex=None;self.fc=None
        self.asurv=F(1);self.esurv=F(1)
        while self.first is None:
            n=J[self.j];self.j+=1;self.advance(n)
            if self.final is None:
                b=self.test_exact(n)
                if b is not None:self.save(b)
            if n==88:continue
            row=self.pol[n][self.c];self.asurv*=F(row[-1],self.Q)
            if self.u.lt(self.asurv):continue
            k=pick(enumerate(row[:M+1]),self.Q-row[-1],self.prov)
            self.first=self.word(k,self.prov);self.fc=((self.used+63)//64)*64
    def test_exact(self,n):
        if n==88:
            if self.c in (0,88):
                self.esurv=F(0);return M if self.c else 0
            return None
        if n not in (192,256):return None
        idx=int(n==256);rem=1-early_prefix(self.c,n) if n==192 else self.ex.late_budget[self.c]
        w=self.ex.weights[idx][self.c];total=self.ex.sums[idx][self.c]
        self.esurv*=1-F(total,H)/rem
        if self.u.lt(self.esurv):return None
        return pick(w,total,self.coins)
    def finalize(self):
        if self.final is not None:return self.final
        while self.j<len(J):
            n=J[self.j];self.j+=1;self.advance(n);b=self.test_exact(n)
            if b is not None:self.save(b);return self.final
        c=self.c
        v=sum(scalar(self.draw,self.coins) for _ in range(M));u=sum(root(self.draw,self.coins) for _ in range(ELL))
        k=D*c+A*v+u
        vals=[r[k-A*b] if 0<=k-A*b<len(r) else 0 for b,r in enumerate(self.ex.coeff)]
        if not sum(vals):raise ArithmeticError('zero residual')
        self.save(pick(enumerate(vals),sum(vals),self.coins));return self.final
