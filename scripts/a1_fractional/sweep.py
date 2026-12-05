import argparse, json, random, os, hashlib
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean
from fractional_power import cftp, sample_new, sample_reject
class Dust:
    def __init__(self,m,seed):
        self.m,self.n,self.rng,self.calls=m,m**6,random.Random(seed),0
    def draw_one(self):
        self.calls+=1
        j=self.rng.randrange(self.m)
        return 0 if j<2 else 1 if j==2 else 2+self.rng.randrange(self.n)
    def draw_batch(self,n): return [self.draw_one() for _ in range(n)]

MS=[128,256,512,1024,2048,4096]
ALPHAS=['2.25','2.5','2.75']
REPS=128
def moment(m,s): return (2/m)**s+(1/m)**s+(1-3/m)**s*m**(6*(1-s))
def cell(job):
    family,m,alpha,arm,counts,reps,path=job
    path=Path(path)
    if path.exists():
        q=json.loads(path.read_text()); assert q['reps']==reps
        return q
    seed=int.from_bytes(hashlib.sha256(f'{family}|{m}|{alpha}|{arm}|a2-v1'.encode()).digest()[:8],'big')
    if counts is None: oracle=Dust(m,seed)
    else:
        from validate_and_bench import Oracle
        oracle=Oracle(counts,seed)
    rng=random.Random(seed^0x2361737)
    if arm=='cftp': f=lambda:cftp(oracle,2)
    elif arm=='joint': f=lambda:sample_new(oracle,rng,alpha)
    elif arm=='reject': f=lambda:sample_reject(oracle,rng,alpha)
    elif arm=='pilot':
        def f():
            c=Counter()
            for _ in range(12):
                x=oracle.draw_one(); c[x]+=1
                if c[x]==3:
                    from fractional_power import sample_old
                    return sample_old(oracle,rng,alpha)
            from calibrated_power import sample_calibrated
            return sample_calibrated(oracle,rng,alpha)
    elif arm=='calibrated':
        from calibrated_power import sample_calibrated
        f=lambda:sample_calibrated(oracle,rng,alpha)
    elif arm=='mix':
        from portfolio import sample_mix
        f=lambda:sample_mix(oracle,rng,alpha)
    elif arm=='old':
        from fractional_power import sample_old
        f=lambda:sample_old(oracle,rng,alpha)
    else: raise ValueError(arm)
    costs=[]; labels=Counter()
    for _ in range(reps):
        used=oracle.calls
        x=f()
        labels[x if x<2 else 'tail']+=1
        costs.append(oracle.calls-used)
    q=dict(family=family,m=m,alpha=alpha,arm=arm,reps=reps,costs=costs,labels=dict(labels),seed=seed)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(q)+'\n'); os.replace(tmp,path)
    return q

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--arm',required=True,choices=['cftp','joint','calibrated','replay','mix']);ap.add_argument('--jobs',type=int,default=4)
    a=ap.parse_args()
    if a.arm in ('replay','mix'):
        rows=[json.loads(x) for x in Path('evidence/screen_rows.jsonl').read_text().splitlines()]
        selected=[q for q in rows if q['gate']]
        for name in ('AIME60','MATH500'):
            controls=sorted((q for q in rows if q['dataset']==name and q['top1']>=.60),key=lambda q:q['pid'])
            selected+=controls[:5]
        jobs=[(r['dataset'],r['pid'],'2.75',arm,r['counts'],256,
              f'evidence/replay/{i:02d}-{arm}.json') for i,r in enumerate(selected)
              for arm in (('mix',) if a.arm=='mix' else ('old','reject','joint','calibrated','pilot'))]
    else:
        jobs=[('dust',m,s,a.arm,None,REPS,f'evidence/slope/{m}-{s}-{a.arm}.json')
            for m in MS for s in (['2'] if a.arm=='cftp' else ALPHAS)]
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        for row in pool.map(cell,jobs):
            print(row['m'],row['alpha'],row['arm'],round(mean(row['costs']),2),flush=True)
