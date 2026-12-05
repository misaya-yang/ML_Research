"""Check same-first-law graft, with frozen tables and exact integer arithmetic.
No solver, no SciPy, no network. Invoke with PYTHONPATH containing the original
budget_hull source, and from this directory. Verifies equality, not timing."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from math import comb
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from rational_275_three_checkpoint import ThreeCheckpointExact275,H,early_prefix
def pinned(path,digest):
 r=(HERE/path).read_bytes();assert hashlib.sha256(r).hexdigest()==digest
 return json.loads(r)
M=32;N=256;K=192
p=pinned('policy.json','1f03b2e64a3c0ce432ce8c28d77f3bb89cdfe4c77a64b162ea2995ae4b3b92dd')
d=pinned('GRAFT_SAME_FIRST_LAW_TABLE.json','e97421fcb75870caa04a9526a6309087424e6f428a310be6b910b924b69ad227')
from functools import lru_cache

@lru_cache(maxsize=1)
def certificate():
 ex=ThreeCheckpointExact275();q=p['den'];tot=[[0]*33 for _ in range(257)];s=[1]
 for j,n in enumerate((64,128,192,256),1):
  s0=[0]*(n+1)
  for c,z in enumerate(s):
   for k in range(65):s0[c+k]+=comb(64,k)*z
  rh=p['rows'][str(n)];rows=rh+[r[:33][::-1]+[r[-1]] for r in rh[-2::-1]]
  assert all(len(r)==34 and sum(r)==q and min(r)>=0 for r in rows)
  s=[z*r[-1] for z,r in zip(s0,rows)]
  for c,(z,row) in enumerate(zip(s0,rows)):
   for b,w in enumerate(row[:33]):
    if z*w:
     for k in range(257-n):tot[c+k][b]+=comb(256-n,k)*q**(4-j)*z*w
 assert not any(s)
 ww=d['w']+[r[::-1] for r in d['w'][-2::-1]]
 assert all(sum(r)==comb(256,z)*q**4 for z,r in enumerate(tot))
 for a,row in enumerate(ww):
  g=F(ex.sums[0][a],H);desired=min(F(*d['scale'])*g,1-early_prefix(a,192));sr=sum(row)
  if not sr:assert not desired
  ww[a]=[F(w,sr)*desired if sr else F(0) for w in row]
  assert min(ww[a])>=0 and sum(ww[a])==desired and desired>=g
  assert all(not w or b<=a and 32-b<=192-a for b,w in enumerate(ww[a]))
 late=[]
 for z in range(257):
  den=comb(256,z);cd=comb(256,88)
  rb=[F(v,den*q**4) for v in tot[z]]
  rb[0]-=F(comb(256-z,88),cd); rb[32]-=F(comb(z,88),cd)
  for a in range(max(0,z-64),min(192,z)+1):
   hf=F(comb(192,a)*comb(64,z-a),den)
   for b,k in enumerate(ww[a]):rb[b]-=hf*k
  assert min(rb)>=0 and all(not k or b<=z and 32-b<=256-z for b,k in enumerate(rb))
  left=1-early_prefix(z,256)-sum(F(comb(192,a)*comb(64,z-a),den)*sum(ww[a]) for a in range(max(0,z-64),min(192,z)+1))
  assert sum(rb)==left
  late.append(rb)
 return ex, ww, late


if __name__=='__main__':
 ex, early, late = certificate()
 assert len(early)==193 and sum(map(len,late))==8481
 print('Verified exact Bernstein equality at all 8481 terminal entries.')
