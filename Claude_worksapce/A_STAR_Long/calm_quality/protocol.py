"""Frozen experiment constants and checksummed durable receipts."""
from pathlib import Path
from statistics import mean
import hashlib
import json
import os
import random

HERE=Path(__file__).resolve().parent
RULE='calm-cloze-alpha275-v1'
ALPHA='2.75'
MICRO=64
CAP=8192
STOP=1.0
DEADLINES=(0.25,0.75,1.0)
PRIMARY=0.75
SIZES={'canary':4,'dev':24,'holdout':160}
REPS={'canary':1,'dev':3,'holdout':6}
MOCK_REPS={'canary':1,'dev':2,'holdout':3}
DIAG_N=2048
EXACT_KINDS=('direct','classic','calibrated','joint','stopped')
PREFETCH=(64,256)
NSET=(64,256,1024,4096)
SCORED={
    'raw':[('word','iid',64,None)],
    'chunk_stopped':[('chunk','stopped',b,None) for b in PREFETCH],
    'word_stopped':[('word','stopped',b,None) for b in PREFETCH],
    'chunk_reference':[('chunk',f,b,None) for f in EXACT_KINDS[:-1] for b in PREFETCH],
    'word_reference':[('word',f,b,None) for f in EXACT_KINDS[:-1] for b in PREFETCH],
    'chunk_approx':[('chunk','official',b,float(k)) for b in (64,200,1024,4096) for k in (2,3,4)]+
        [('chunk','empirical',b,2.75) for b in NSET],
    'word_approx':[('word','empirical',b,e) for b in NSET for e in (2.75,5.5)],
    'word_mode':[('word','mode',b,None) for b in NSET],
}
CANARY={a:cfg[0] for a,cfg in SCORED.items()}
CANARY['chunk_approx']=('chunk','official',200,3.)
VERSIONED=('run.py','analyze.py','dataset.py','backend.py','protocol.py',
           'samplers.py','calibrated_power.py','collision_power.py','fractional_power.py')
def sha(data):
    return hashlib.sha256(data).hexdigest()
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def seed(*parts):
    return int(sha(canonical(parts))[:16],16)%(2**63-1)
def atomic_bytes(path,data):
    path=Path(path);path.parent.mkdir(exist_ok=True,parents=True)
    temp=path.with_name(path.name+'.'+str(os.getpid())+'.tmp')
    with temp.open('wb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    temp.replace(path)
def store(path,obj):
    if '_sha' in obj:raise ValueError('reserved _sha')
    atomic_bytes(path,canonical(dict(obj,_sha=sha(canonical(obj))))+b'\n')
def load(path):
    x=json.loads(Path(path).read_text())
    if x.pop('_sha',None)!=sha(canonical(x)):raise ValueError(f'corrupt receipt: {path}')
    return x
def configs(stage,options=None):
    if stage=='canary':return {a:[v] for a,v in CANARY.items()}
    if stage=='dev':return SCORED
    if stage!='holdout' or set(options or {})!=set(SCORED):raise ValueError('complete dev tuning required before holdout')
    options={a:tuple(v) for a,v in options.items()}
    if any(v not in SCORED[a] for a,v in options.items()):raise ValueError('unexpected option')
    return {a:[v] for a,v in options.items()}
def block(stage,item,trial,options=None):
    items=[dict(stage=stage,item=item,trial=trial,arm=a,cfg=list(v))
           for a,vs in configs(stage,options).items() for v in vs]
    random.Random(seed(RULE,'order',stage,item,trial)).shuffle(items)
    return items
def rid(c):
    arm, cfg=c['arm'],c['cfg']
    return f"{c['stage']}-{c['item']}-{c['trial']:02d}-{arm}-{sha(canonical(cfg))[:10]}"
def in_time(r,t):
    return r['delivered'] and r['elapsed_s']<=t
def select_dev(rows,expected):
    if len(rows)!=len(expected) or {r['id'] for r in rows}!={rid(c) for c in expected}:
        raise ValueError('incomplete or duplicate dev')
    choices={};scores={}
    for a,candidates in SCORED.items():
        ranked=[]
        for v in candidates:
            g=[r for r in rows if r['arm']==a and tuple(r['cfg'])==v]
            hit=mean(in_time(r,PRIMARY) and r['gold_hit'] for r in g)
            delivery=mean(in_time(r,PRIMARY) for r in g)
            restricted=mean(r['elapsed_s'] if in_time(r,PRIMARY) else PRIMARY for r in g)
            phys=mean(r['physical_draws'] for r in g)
            if a in ('word_stopped','chunk_stopped','word_reference','chunk_reference'):
                # Same-law exact arms must not be chosen by label correctness.
                key=(-delivery,restricted,phys,list(v)[:3])
            else:
                key=(-hit,restricted,phys,list(v)[:3])
            ranked.append((key,list(v),hit,delivery,restricted,phys))
        ranked.sort(key=lambda r:r[0]);choices[a]=ranked[0][1]
        scores[a]=[dict(cfg=v,hit=h,delivery=d,restricted=rm,physical=p)
                   for _,v,h,d,rm,p in ranked]
    return choices,scores
def durable(out):
    root=Path('/content/drive/MyDrive')
    if root not in Path(out).resolve().parents or not os.path.ismount('/content/drive'):
        raise RuntimeError('Real run requires mounted private /content/drive/MyDrive/<project> output.')
