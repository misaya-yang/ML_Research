import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rational_275_three_checkpoint import M, ThreeCheckpointExact275, H, early_prefix

J = (64, 88, 128, 192, 256)
from fractions import Fraction

def hazards(ex, n, c):
    if n == 88:
        return {0: Fraction(1)} if c == 0 else ({M: Fraction(1)} if c == 88 else {})
    if n not in (192,256):
        return {}
    rem = 1-early_prefix(c,n) if n==192 else ex.late_budget[c]
    return {b:Fraction(w,H)/rem for b,w in ex.weights[int(n==256)][c]} if rem else {}
from rational_275_escort_32 import scalar,root,pick
from rational_275_three_checkpoint import ELL,A,D
from functools import lru_cache
from fractions import Fraction as F
import json,random,hashlib
@lru_cache(maxsize=8)
def load(path):
    raw=Path(path).read_bytes();pj=json.loads(raw);Q=pj['den'];pol={}
    for n in (64,128,192,256):
        rh=pj['rows'][str(n)];assert len(rh)==n//2+1
        r=rh+[v[:M+1][::-1]+[v[-1]] for v in rh[-2::-1]]
        for c,v in enumerate(r):
            assert len(v)==M+2 and all(type(z)is int and z>=0 for z in v) and sum(v)==Q
            assert not(n==256 and v[-1])
            assert all(not z or c>=b and n-c>=M-b for b,z in enumerate(v[:M+1]))
        assert r[n//2][:M+1]==r[n//2][:M+1][::-1]
        pol[n]=r
    return ThreeCheckpointExact275(),Q,pol,hashlib.sha256(raw).hexdigest()
PRIMARY_PATH = Path(__file__).with_name('joint90.json')
PRIMARY_SHA = 'df55dddd7d22516981aa06ce5a7c3c7d1a399952e4ec5f5476397ddf24e37c23'


class Request:
    def __init__(self,source,label,path=PRIMARY_PATH,coins=None,prov=None):
        self.ex,self.Q,self.pol,self.sha=load(path)
        if Path(path).resolve()==PRIMARY_PATH.resolve() and self.sha!=PRIMARY_SHA:
            raise ValueError('registered joint90 policy SHA-256 differs')
        self.source,self.label=source,label;self.coins=random.SystemRandom() if coins is None else coins
        self.prov=random.SystemRandom() if prov is None else prov
        self.marks=([],[]);self.used=0;self.c=0;self.j=0;self.first=None;self.final=None;self.exhit=False;self.fc=0
        while self.first is None:
            n=J[self.j];self.j+=1;self.advance(n)
            hit=self.check(n)
            if hit is not None:self.first=self.final=self.word(hit,self.coins);self.exhit=True
            elif n!=88:
                b=pick(enumerate(self.pol[n][self.c]),self.Q,self.prov)
                if b is None: raise ValueError('invalid provisional probability row')
                if b<M+1:self.first=self.word(b,self.prov)
        self.fc=((self.used+63)//64)*64
    def draw(self):
        x=self.source();b=self.label(x)
        assert type(b)is int and 0<=b<=1
        self.marks[b].append(x);self.c+=b;self.used+=1;return b
    def advance(self,n):
        for _ in range(n-self.used):self.draw()
    def check(self,n):
        if n==88:
            if self.c==0:return 0
            if self.c==88:return M
        if n not in (192,256):return None
        rem=1-early_prefix(self.c,n) if n==192 else self.ex.late_budget[self.c]
        assert rem>0
        return pick(((b,w*rem.denominator) for b,w in self.ex.weights[int(n==256)][self.c]),H*rem.numerator,self.coins)
    def word(self,b,coins):
        w=[0]*(M-b)+[1]*b;coins.shuffle(w);idx=[0,0]
        ans=[]
        for v in w:idx[v]+=1;ans.append(self.marks[v][-idx[v]])
        return tuple(ans)
    def finalize(self):
        if self.final is not None:return self.final
        b=None
        while self.j<len(J):
            n=J[self.j];self.j+=1;self.advance(n);b=self.check(n)
            if b is not None:break
        if b is None:
            count256=self.c
            v=sum(scalar(self.draw,self.coins) for _ in range(M))
            u=sum(root(self.draw,self.coins) for _ in range(ELL));k=D*count256+A*v+u
            vals=[r[k-A*j] if 0<=k-A*j<len(r) else 0 for j,r in enumerate(self.ex.coeff)]
            b=pick(enumerate(vals),sum(vals),self.coins)
        self.final=self.word(b,self.coins);return self.final
