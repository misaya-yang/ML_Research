"""Monotone stop-event coupling for given standalone exact and approximate services.
Other than the common source, exact private coins are never diverted. Approximate
outputs are independent of the exact count given their stop except when explicitly
coupled (not done in this implementation). Initial output can differ from final.
"""
from joint_runtime import load, J, M, H, early_prefix, pick, root, scalar, A, D, ELL
from runtime import TABLE_SHA

PIN_MAP = {'policy.json': TABLE_SHA}
from fractions import Fraction as F
from random import SystemRandom
class GraftRequest:
    def __init__(self,source,label,pure_policy_path,coins=None,prov=None):
        self.ex,self.Q,self.pol,sha=load(pure_policy_path)
        if sha!=PIN_MAP['policy.json']:raise ValueError('must use the fixed pure comparator')
        self.source,self.label=source,label
        self.coins=SystemRandom() if coins is None else coins
        self.prov=SystemRandom() if prov is None else prov
        self.used=0;self.c=0;self.marks=([],[]);self.first=self.final=None
        self.j=0;self.uex=None;self.fc=None
        while self.first is None:
            n=J[self.j];self.j+=1;self.advance(n)
            present=self.final is None
            b,eta=self._exact_check(n) if present else (None,F(0))
            if b is not None:self.save(b)
            if n==88:continue
            row=self.pol[n][self.c]; aq=1-F(row[-1],self.Q)
            # Their two STOP events are comonotone when both requests still need an
            # answer. No conditioning upon the actual exact word/count privately.
            cal=(min(aq,eta)/eta if b is not None else (aq-min(aq,eta))/(1-eta)) if present else aq
            if not self.flip(cal):continue
            k=pick(enumerate(row[:M+1]),self.Q-row[-1],self.prov)
            assert k is not None
            self.first=self.word(k,self.prov);self.fc=((self.used+63)//64)*64
    def draw(self):
        x=self.source();bit=self.label(x)
        if type(bit)is not int or bit not in (0,1):raise ValueError('expected binary label')
        self.marks[bit].append(x);self.c+=bit;self.used+=1;return bit
    def advance(self,n):
        for _ in range(n-self.used):self.draw()
    def word(self,k,rng):
        a=[1]*k+[0]*(M-k)
        # Ordering must be identical to the reference exact implementation before shuffle.
        a.reverse();rng.shuffle(a); ret=[];i=[0,0]
        for b in a:i[b]+=1;ret.append(self.marks[b][-i[b]])
        return tuple(ret)
    def save(self,b):
        self.final=self.word(b,self.coins);self.uex=self.used
    def flip(self,p):
        if p==0:return False
        if p==1:return True
        return self.prov.randrange(p.denominator)<p.numerator
    def _exact_check(self,n):
        if n==88:
            if self.c==0:return 0,F(1)
            if self.c==88:return M,F(1)
        if n not in (192,256):return None,F(0)
        rem=1-early_prefix(self.c,n) if n==192 else self.ex.late_budget[self.c]
        i=int(n==256);r=self.ex.weights[i][self.c];eta=F(self.ex.sums[i][self.c],H)/rem
        return pick(((b,w*rem.denominator) for b,w in r),H*rem.numerator,self.coins),eta
    def finalize(self):
        if self.final is not None:return self.final
        while self.j<len(J):
            n=J[self.j];self.j+=1;self.advance(n)
            b,_=self._exact_check(n)
            if b is not None:self.save(b);return self.final
        c=self.c
        v=sum(scalar(self.draw,self.coins) for _ in range(M));u=sum(root(self.draw,self.coins) for _ in range(ELL));k=D*c+A*v+u
        vals=[r[k-A*b] if 0<=k-A*b<len(r) else 0 for b,r in enumerate(self.ex.coeff)]
        if not sum(vals):raise ArithmeticError('zero residual')
        self.save(pick(enumerate(vals),sum(vals),self.coins));return self.final
