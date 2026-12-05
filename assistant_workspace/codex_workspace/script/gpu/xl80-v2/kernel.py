#!/usr/bin/env python3
"""Native pooled 128-output validation: cost frontier against genuinely cheap approximate and real fallback."""
import hashlib,json,math,os,subprocess,time
from collections import Counter
from itertools import islice
from pathlib import Path
from random import Random
from types import SimpleNamespace
import numpy as np
from patch_wall import bindings,seed
from p4_native_runtime import NativeOracle,Cutoff,provider
M=128
ALPHA='2.75'
BUDGETS=(16384,32768,65536,131072)
ARMS=('image_fallback','prechecked_fallback','factorial','jackknife','factorial_split4')
BASE='/content/g4-p4-m32-778138f2'
RULE='m128-multiband-native-holdout-v1'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    tmp=p.with_suffix('.part');tmp.write_text(json.dumps(d,sort_keys=True,allow_nan=False)+'\n');tmp.replace(p)
class Ledger(NativeOracle):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.hist=Counter();self.last_paid_hist=Counter()
    def refill(self):
        n=len(self.ids)
        try:
            super().refill()
        finally:
            # NativeOracle can append paid valid labels and then raise on the wall cutoff.
            self.last_paid_hist=Counter(islice(self.ids,n,None))
            self.hist.update(self.last_paid_hist)
def weights(c,name):
    x=np.asarray(list(c.values()),float)
    n=x.sum()
    if name=='factorial':
        w=x*np.maximum(x-1,0)*np.maximum(x-.5,0)**.75
    elif name=='jackknife' and n>1:
        a=x/n
        loo=a*np.maximum((x-1)/(n-1),0)**2.75+(1-a)*(x/(n-1))**2.75
        w=np.maximum(n*a**2.75-(n-1)*loo,0)
    elif name=='paid_switch':
        # Bias-variance switch based only on the same paid histogram.
        # Singleton fraction is a predeclared, model-agnostic sparsity statistic.
        return weights(c,'factorial' if np.count_nonzero(x==1)/len(x)>.50 else 'jackknife')
    else:w=x**2.75
    return (w if w.any() else x**2.75).tolist()
def histogram(b,p,n,key):
    b.reset(seed(RULE,key));b.context(p)
    c=Counter()
    for x in range(n//1024):
        c.update(v for v in b.words(b.batch(1024)) if v is not None)
    return c
def run_one(b,p,k,arm,limit,labels,solvers):
    r=Random(seed(RULE,"aux",k,arm))
    start=time.perf_counter();b.reset(seed(RULE,"paired",k));b.context(p)
    # 180ms in the common 8 s SLA is reserved for a bounded fallback and sync.
    o=Ledger(b,limit,start+7.82,k);o.block=1024
    exact=False;z=None;reason=None
    try:
        if arm in solvers:
            z=[solvers[arm](o,r,ALPHA) for _ in range(M)]
            exact=True
        elif arm=='factorial_split4':
            parts=[]; sub=Counter(); quota=limit//4096
            try:
                for block in range(limit//1024):
                    try:o.refill()
                    finally:sub.update(o.last_paid_hist);o.ids.clear()
                    if (block+1)%quota==0 and sub:
                        parts.extend(r.choices(list(sub),weights=weights(sub,'factorial'),k=M//4))
                        sub.clear()
            except Cutoff as e:reason=str(e)
            if len(parts)<M and o.hist:
                reuse=sub or o.hist
                parts.extend(r.choices(list(reuse),weights=weights(reuse,'factorial'),k=M-len(parts)))
            z=parts if len(parts)==M else None
        else:
            for _ in range(limit//1024):
                o.refill();o.ids.clear()
    except Cutoff as e: reason=str(e)
    if z is None and o.hist:
        w=weights(o.hist,arm if arm not in solvers else 'factorial')
        z=r.choices(list(o.hist),weights=w,k=M)
    b.sync();dt=time.perf_counter()-start
    if dt>8: z=None;reason='sla'
    assert z is None or len(z)==M
    counts=None if z is None else np.bincount([labels.get(x,32) for x in z],minlength=33).tolist()
    events=None if z is None else dict(distinct=len(set(z)),duplicates=sum(v*(v-1)//2 for v in Counter(z).values()),tail_distinct=len({w for w in z if w not in labels}))
    return dict(arm=arm,cap=limit,paid=o.paid,wall=dt,delivered=z is not None,
                exact_before_fallback=bool(exact and z is not None),cut=reason,counts=counts,events=events)
def main():
    root=Path('.');out=root/'receipts/m128-native-holdout';out.mkdir(parents=True,exist_ok=True)
    from early_stopped_wald import interleaved_image_wald,prechecked_wald
    solvers={'image_fallback':interleaved_image_wald,'prechecked_fallback':prechecked_wald}
    pan=root/'inputs/tilt_panel.json'; bank=json.loads(pan.read_bytes())['cohorts']['XL']
    seen={x['prompt'] for x in json.loads((root/'inputs/iclr_headtohead.panel.json').read_bytes())['rows']}
    seen|={x['prompt'] for x in json.loads((root/'inputs/dev.json').read_bytes())['contexts']}
    panel=[x for x in bank if x['role']=='validation' and x['prompt'] not in seen][:32]
    assert len(panel)==32
    b,deps,uuid,boot=provider(SimpleNamespace(root=root/'repo',out=out))
    protocol=dict(rule=RULE,model='CALM-L',m=M,alpha=ALPHA,budgets=BUDGETS,arms=ARMS,
                  stage='frozen validation; two independent empirical reference halves, not a population TV certificate',prefetch=1024,sla=8,seed_tape_contract='same within prefix, budget and rep',uuid=uuid,boot=boot,
                  panel_sha=digest(pan),code_sha=digest(Path(__file__)),source=[(d.name,digest(d)) for d in deps],reuse=['XL validation cohort, L model',32,4])
    pp=out/'protocol.json'
    if pp.exists():
        assert json.loads(pp.read_bytes())==json.loads(json.dumps(protocol)), 'resume protocol mismatch'
    else:write(pp,protocol)
    pi=digest(pp)
    rows=[]
    for j,x in enumerate(panel):
        cell=out/f'{j:02d}.json'
        if cell.exists():
            cached=json.loads(cell.read_bytes());assert cached['protocol']==pi and len(cached['rows'])==4*len(BUDGETS)*len(ARMS)
            rows.extend(cached['rows']);continue
        try:
            apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True,timeout=8)
            foreign=[int(q.strip()) for q in apps.splitlines() if q.strip() and int(q.strip())!=os.getpid()]
        except (OSError,subprocess.SubprocessError,ValueError):
            foreign=None
        p=x['prompt']; k=hashlib.sha256(x['id'].encode()).hexdigest()
        h1=histogram(b,p,131072,(k,'h1'));h2=histogram(b,p,262144,(k,'h2'));h3=histogram(b,p,262144,(k,'h3'))
        heads=sorted(h1,key=lambda z:(-h1[z],z))[:32]
        labels={x:j for j,x in enumerate(heads)}
        # Paid reference only for development. Store projected target from full
        # empirical histogram; no reference labels leave the server.
        v=np.zeros(33);t=np.zeros(33)
        for x,c in h2.items():v[labels.get(x,32)]+=c**2.75;t[labels.get(x,32)]+=c
        q3=np.zeros(33)
        for label,c in h3.items():q3[labels.get(label,32)]+=c**2.75
        assert min(v.sum(),q3.sum())>0
        per=[]
        for rep in range(4):
            cases=[(arm,n) for arm in ARMS for n in BUDGETS]
            Random(seed(RULE,k,rep,'order')).shuffle(cases)
            for arm,n in cases:per.append(run_one(b,p,(k,rep,n),arm,n,labels,solvers))
        write(out/f'{j:02d}.json',dict(protocol=pi,prefix_sha=k,target_h2=(v/v.sum()).tolist(),target_h3=(q3/q3.sum()).tolist(),raw_ref=t.tolist(),foreign_cuda_pids=foreign,rows=per))
        rows.extend(per); print('m128-holdout prefixes',j+1,flush=True)
    stats={}
    for n in BUDGETS:
        stats[n]={}
        for ar in ARMS:
            s=[r for r in rows if r['cap']==n and r['arm']==ar]
            stats[n][ar]=dict(n=len(s),complete=sum(r['delivered'] for r in s),exact_completed=sum(r['exact_before_fallback'] for r in s),
                  mean_paid=float(np.mean([r['paid'] for r in s])),mean_wall=float(np.mean([r['wall'] for r in s])))
    write(out/'complete.json',dict(protocol=pi,scope="fresh validation frontier; both empirical reference halves; no true-law TV claim from projections alone",stats=stats,receipt_shas={f.name:digest(f) for f in out.glob('[0-9]*.json')}))
if __name__=='__main__':
    bindings(Path('./repo'))
    main()
