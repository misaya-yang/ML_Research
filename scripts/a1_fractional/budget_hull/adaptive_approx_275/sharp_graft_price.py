"""Exact Bernstein coefficients of optimum coupled physical billing overhead.
No tape lookahead; marginal source-conditional stopping contract is preserved.
Exact quantile coupling may reseed the legacy stop implementation."""
from math import comb
from fractions import Fraction as F
import argparse,hashlib,json,pathlib
from joint_runtime import ThreeCheckpointExact275,hazards
from binary_quantile_approx_control import S,bin_interval,ceil
from scipy.stats import binom
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('--dev48', type=pathlib.Path)
cli.add_argument('--output', type=pathlib.Path,default=HERE)
args=cli.parse_args()
pol=json.loads((HERE/'policy.json').read_text());Q=pol['den'];ex=ThreeCheckpointExact275();X=comb(64,24);A=[comb(64,c) for c in range(65)]
def a(n,c):return pol['rows'][str(n)][min(c,n-c)][-1]
se=[1-sum(hazards(ex,192,c).values(),F(0)) for c in range(193)]
coef=[0]*193; prior=[0]*129
for i in range(65):
    v64=a(64,i)
    for j in range(65):
        u=(comb(64-j,24) if i==0 else comb(j,24) if i==64 else 0)
        xy=i+j;v128=v64*a(128,xy)
        prior[xy]+=A[i]*A[j]*u*v128
        for k in range(65):
            z=xy+k;ap=a(192,z)*v128;sez=se[z]
            lo=max(0,ap*sez.denominator-sez.numerator*Q**3)
            raw=u*ap*sez.denominator+(X-u)*lo
            coef[z]+=A[i]*A[j]*A[k]*raw
# Lift the 128 stage by 64 raw. Exact evaluation at every p is dot(Bin(192,p), V).
V=[]
for z in range(193):
   c=comb(192,z);v1=F(coef[z],Q**3*se[z].denominator*X*c)
   v0=F(sum(prior[g]*A[z-g] for g in range(max(0,z-64),min(128,z)+1)),Q**2*X*c)
   V.append(64*(v1+v0))
assert V==V[::-1] and min(V)>=0 and max(V)<=128
# Rational Bernstein subdivision obtains strong bounds with just 32 cells.
def split(v,t):
    # Use homogenous integer representation with common denominator and exact
    # de Casteljau dyadic midpoints for proof envelope, first restrict in cheaply
    # bounded intervals via rational interval recursion to avoid huge LCMs.
    zk=[[z.numerator*(1<<130)//z.denominator for z in v],[ceil(z.numerator*(1<<130),z.denominator) for z in v]]
    def sub(iv,t):
        left=[r[:1] for r in iv];right=[r[-1:] for r in iv];r=iv
        while len(r[0])>1:
            r=[[ceil((t.denominator-t.numerator)*x+t.numerator*y,t.denominator) if hi else ((t.denominator-t.numerator)*x+t.numerator*y)//t.denominator for x,y in zip(z,z[1:])] for hi,z in enumerate(r)]
            for hi in range(2):left[hi].append(r[hi][0]);right[hi].append(r[hi][-1])
        return left,[z[::-1] for z in right]
    left,_=sub(zk,F(1,2));_,quarter=sub(left,2*t)
    slabs=[quarter]
    for j in range(6):
        slabs=[x for z in slabs for x in sub(z,F(1,2))]
    return [min(min(i[0]) for i in slabs)/2**130,max(max(i[1]) for i in slabs)/2**130]
bounds=split(V,F(33,100))
def cost(p):
    return sum(v*float(w) for v,w in zip(binom.pmf(np.arange(193),192,p),V))
ds=[]
if args.dev48:
    raw_cal=args.dev48.read_bytes()
    assert hashlib.sha256(raw_cal).hexdigest() == '8b80357ed6b8bfd4ded2d218f20c72404e73951886f8499f922ad21f65c538fa'
    ds=[d['count_b']/d['n'] for d in json.loads(raw_cal)['contexts'] if d['interval'][0]>=.33 and d['interval'][1]<=.67]
    assert len(ds)==39
args.output.mkdir(parents=True,exist_ok=True)
raw=json.dumps([[z.numerator,z.denominator] for z in V],separators=(',',':'))+'\n'
(args.output/'SHARP_GRAFT_BERNSTEIN.json').write_text(raw)
R={'scope':'minimum across all couplings preserving both frozen raw-tape-conditional stopping laws. A shared cumulative-quantile uniform attains all checkpoint optima simultaneously. Exact output/cost law, not original RNG path','exact_bernstein_sha256':hashlib.sha256(raw.encode()).hexdigest(),'uniform_minimum_price_bounds':bounds,'extra_paid_at':{str(p):cost(p) for p in [.33,.35,.4,.425,.45,.475,.5]},'mean_price_39_development_point_estimates':sum(cost(p) for p in ds)/len(ds) if ds else None,'witness':{'counts_at_64_128_192':[32,64,85],'prob_extra64_conditioned_on_tape_lower':float(1-se[85]-(1-F(a(64,32)*a(128,64)*a(192,85),Q**3)))}}
(args.output/'SHARP_GRAFT_PRICE.json').write_text(json.dumps(R,indent=2)+'\n');print(json.dumps(R))
