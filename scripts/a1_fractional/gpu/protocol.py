"""Frozen protocol for exact fractional CALM-L; no Torch or network on import."""
from collections import deque
from hashlib import sha256
import json, math, random, time
from statistics import mean
from pathlib import Path
ALPHA='2.75'
TAU=2.0
# Every physical forward has shape (1,128,H); tuning adjusts only synchronization burst.
MICRO=128
PREFETCH=(128,256,512,1024)
ARMS=('cftp_mendo','direct','joint','calibrated')
DEV_SEEDS=2
TEST_SEEDS=8
HERE=Path(__file__).resolve().parent
CTX=json.loads((HERE/'contexts.json').read_text())
def seed(*parts):
    return int.from_bytes(sha256('|'.join(map(str,parts)).encode()).digest()[:8],'big')%(2**63-1)
class Deadline(Exception): pass
class Oracle:
    def __init__(self,batch,prefetch,tau=TAU,clock=time.perf_counter):
        assert prefetch%MICRO==0; self.clock=clock
        self.deadline=clock()+tau; self.q=deque(); self.gen=batch; self.b=prefetch
        self.logical=0; self.physical=0; self.forwards=0; self.bursts=0
    def tick(self):
        if self.clock()>=self.deadline: raise Deadline
    def refill(self):
        self.tick(); xs=self.gen(self.b)
        assert len(xs)==self.b
        self.physical+=len(xs); self.forwards+=len(xs)//MICRO; self.bursts+=1
        self.q.extend(xs); self.tick()
    def draw_one(self):
        self.tick()
        if not self.q: self.refill()
        self.logical+=1; return self.q.popleft()
    def draw_batch(self,n):
        res=[]
        while len(res)<n:
            self.tick()
            if not self.q: self.refill()
            k=min(len(self.q),n-len(res))
            res.extend(self.q.popleft() for _ in range(k)); self.logical+=k
        return res

def plan(stage,choices=None):
    rows=[]; reps={'canary':1,'dev':DEV_SEEDS,'holdout':TEST_SEEDS}[stage]
    for idx,prompt in enumerate(CTX[stage]):
        for rep in range(reps):
            block=[]
            for arm in ARMS:
                for b in (PREFETCH if stage=='dev' else [choices[arm] if choices else 256]):
                    block.append(dict(stage=stage,idx=idx,rep=rep,arm=arm,b=b))
            random.Random(seed('v1-interleave',stage,idx,rep)).shuffle(block);rows.extend(block)
    return rows

def options(rows):
    ret={}
    for arm in ARMS:
        def score(b):
            group=[r for r in rows if r['arm']==arm and r['b']==b]
            assert len(group)==len(CTX['dev'])*DEV_SEEDS
            return (mean(r['rmst_observation_s'] for r in group),-mean(r['done'] for r in group),b)
        ret[arm]=min(PREFETCH,key=score)
    return ret
def atomic(dst,obj):
    dst=Path(dst);dst.parent.mkdir(exist_ok=True,parents=True);tmp=dst.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,sort_keys=True)+'\n');tmp.replace(dst)
def cell_id(c):
    return f"{c['stage']}-{c['idx']:02d}-{c['rep']:02d}-{c['arm']}-{c['b']}"
