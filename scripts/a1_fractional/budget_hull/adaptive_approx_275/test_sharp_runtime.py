# Independent calculation of exact finite stopping laws on each actual tape;
# compare paired common-quantile stopping decisions by exact fractions.
from pathlib import Path
import sys,random,hashlib,json
POLICY=str(Path(__file__).with_name('policy.json'))
from sharp_graft_runtime import SharpGraftRequest,load,J,H,F,early_prefix
x,Q,pol,sha=load(POLICY);roundup=lambda n: ((n+63)//64)*64
outside=0; extra=0
for i in range(768):
   p=[.33,.4,.45,.5][i%4];seed=1278+49*i;q=911+37*i;t=134+73*i
   rng=random.Random(seed);it=iter(range(1000000)); data=[(n,int(rng.random()<p)) for n in range(256)]
   def srcfn():
       gen=random.Random(seed);ids=iter(range(1000000));return lambda:(next(ids),int(gen.random()<p))
   o=SharpGraftRequest(srcfn(),lambda x:x[1],POLICY,coins=random.Random(q),prov=random.Random(79+i),timing=random.Random(t))
   assert len(set(o.first))==32 and o.fc<=256
   returned=o.finalize();assert returned==o.finalize() and len(set(returned))==32
   g=random.Random(t);u=F(sum(g.getrandbits(32)<<(32*k) for k in (3,2,1,0)),2**128)
   sa=se=F(1);ae=ee=None
   for n in J:
       c=sum(b for j,b in data[:n])
       if n!=88 and ae is None:
           sa*=F(pol[n][c][-1],Q)
           if u>=sa:ae=n
       if ee is None and n==88 and c in (0,88):se=F(0);ee=n
       if ee is None and n in (192,256):
           rem=1-early_prefix(c,n) if n==192 else x.late_budget[c]
           se*=1-F(x.sums[int(n==256)][c],H)/rem
           if u>=se:ee=n
   assert o.fc==roundup(ae)
   assert (ee is None and o.uex>256) or ee==o.uex
   assert roundup(o.used)==max(o.fc,roundup(o.uex))
   extra+=roundup(o.used)-roundup(o.uex);outside+=ee is None
print('768 matched raw-tape quantile & total bills; post-256 repairs',outside,'extra',extra)
