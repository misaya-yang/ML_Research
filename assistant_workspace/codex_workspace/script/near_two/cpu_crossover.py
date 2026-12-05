"""Paid-oracle near-square crossover; finite-precision cost diagnostic."""
import argparse,concurrent.futures,json,math,os,random,statistics,time
from pathlib import Path
from sentinel_sampler import toss,choose_B
from fractional_power import cftp,sample_old
from fractions import Fraction
class Raw:
    def __init__(self,k,seed):
        self._r=random.Random(seed);self._draw=lambda:self._r.randrange(k);self.calls=0
    def draw_one(self):
        self.calls+=1
        return self._draw()
def atomic(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix('.part');t.write_text(json.dumps(v,sort_keys=True));t.replace(p)
def shard(args):
    out,k,j,rep,n,arm=args
    p=Path(out)/f'{arm}-{k}-{j}-{rep}.json'
    if p.exists():return p.name
    grid=(.0625,.25,1.,4.,16.)
    d=Fraction(str(min(.5,grid[j]/math.sqrt(k)))).limit_denominator(1000000)
    r=random.Random(f'near-two-cost-v1-{arm}-{k}-{j}-{rep}')
    z=Raw(k, f'near-two-oracle-v1-{arm}-{k}-{j}-{rep}')
    vals=[]
    for _ in range(n):
        a=z.calls
        if arm=='birthday':
            cftp(z,2)
        elif arm=='mendo':
            sample_old(z,r,2-d)
        else:
            # Algorithm never receives k; both birthday pilots charged.
            toss(z,float(d),choose_B(z),r)
        vals.append(z.calls-a)
    atomic(p,dict(arm=arm,k=k,d=float(d),grid=grid[j],rep=rep,n=n,mean=statistics.mean(vals),
                  p95=sorted(vals)[math.ceil(.95*n)-1],costs=vals))
    return p.name
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--workers',type=int,default=2)
    ap.add_argument('--quick',action='store_true');a=ap.parse_args()
    ks=(256,4096) if a.quick else (256,4096,65536,262144)
    jobs=[]
    for k in ks:
        for j in range(5):
            arms=('sentinel','birthday')+ (('mendo',) if k<=65536 and (not a.quick or k==256) else ())
            for arm in arms:
                if arm=='birthday' and j!=0:continue
                for i in range(2 if a.quick else 12):
                    jobs.append((str(a.out),k,j,i,8 if a.quick else (128 if k<=4096 else 64),arm))
    s=time.time()
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as p:
        for i,n in enumerate(p.map(shard,jobs,chunksize=1),1):
            if i%12==0 or i==len(jobs): print('CPU_SHARDS',i,len(jobs),flush=True)
    rows={}
    for out,k,j,i,n,arm in jobs:
        v=json.loads((a.out/f'{arm}-{k}-{j}-{i}.json').read_bytes())
        rows.setdefault((arm,k,j),[]).append(v)
    summaries=[]
    for (arm,k,j),z in sorted(rows.items()):
        means=[u['mean'] for u in z]; vals=[v for u in z for v in u['costs']]
        mu=statistics.mean(means); se=statistics.stdev(means)/math.sqrt(len(means))
        summaries.append(dict(arm=arm,k=k,d=z[0]['d'],d_sqrtK=z[0]['d']*math.sqrt(k),mean=mu,
             normal_approx95=[mu-1.96*se,mu+1.96*se],n=len(vals),p95=sorted(vals)[math.ceil(.95*len(vals))-1],
             normalizer=math.sqrt(k)+z[0]['d']*k if arm=='sentinel' else (math.sqrt(k) if arm=='birthday' else k)))
    atomic(a.out/'complete.json',dict(kind='finite-precision simulation, actual oracle calls; not proof',workers=a.workers,nshards=len(jobs),
        seconds=time.time()-s,summaries=summaries))
if __name__=='__main__':main()
