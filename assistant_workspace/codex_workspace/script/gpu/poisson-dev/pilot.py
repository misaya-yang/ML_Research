"""Development gate for true shared proposals on a paid native word-label stream."""
import argparse, collections, gzip, hashlib, json, math, os, random, sys, time
from pathlib import Path
from statistics import mean
from types import SimpleNamespace
from packets import sample

D = Path(__file__).resolve().parent
RULE = "poisson-dev-fixed-a275-v1"
A = 2.75
GRID = ((16, 1/32), (64, 1/32))    # fixed before new data, from old pooled DEV
SIZES = (32, 128)
CAP, BLOCK, SLA, TUNE, VALIDATE = 65536, 1024, 8., 4, 8

def enc(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
def sha(x):
    return hashlib.sha256(x).hexdigest()
def seed(*x):
    return int(sha(enc(x))[:14], 16)
def write(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp=p.with_name(p.name+f'.{os.getpid()}.part')
    with tmp.open('wb') as f:
        f.write(enc(d)+b'\n');f.flush();os.fsync(f.fileno())
    tmp.replace(p)
def freeze(p,d):
    if p.exists():
        assert json.loads(p.read_bytes())==json.loads(enc(d)), f'protocol changed: use new receipt path: {p}'
    else:write(p,d)

class Fingerprint:
    """Save only the first eight physical rows for a matched-source audit; never give them to the policy."""
    def __init__(self,inner):self.inner=inner;self.first=None
    def batch(self,n):
        q=self.inner.batch(n)
        if self.first is None:
            self.first=q[:8].tolist() if hasattr(q,'tolist') else list(q[:8])
        return q
    def __getattr__(self,name):return getattr(self.inner,name)

class Archive:
    """Independent draws from one empirical count half with an invalid category. Oracle only."""
    def __init__(self, counts,total):
        import numpy as np
        self.np=np
        self.ps=np.array(list(counts)+[total-sum(counts)],dtype=float)/total
        self.invalid=len(counts)
    def reset(self,s):self.rng=self.np.random.default_rng(s)
    def context(self,prompt):pass
    def sync(self):pass
    def batch(self,n):return self.rng.choice(len(self.ps),p=self.ps,size=n)
    def words(self,rows):return [None if x==self.invalid else int(x) for x in rows]

def load_runtime(runtime,native):
    runtime=runtime.resolve()
    for d in (runtime, runtime/'repo'/'Claude_worksapce'/'A_STAR_Long'/'calm_quality',
              runtime/'repo'/'experiments'/'a1_fractional'/'budget_hull'):
        assert d.is_dir(),d
        sys.path.insert(0,str(d))
    from p4_native_runtime import NativeOracle, Cutoff, provider
    from early_stopped_wald import interleaved_image_wald
    import early_stopped_wald, fractional_power, p4_native_runtime
    files=[Path(f.__file__) for f in (early_stopped_wald,fractional_power,p4_native_runtime)]
    files += [runtime/'patch_wall.py',D/'pilot.py',D/'packets.py']
    stamps={q.name:sha(q.read_bytes()) for q in files}
    # Native provider additionally verifies GPU/boot, and hashes the exact backend and dataset.
    return (NativeOracle,Cutoff,provider,interleaved_image_wald,stamps)

def attempt(b,prompt,pid,rep,m,arm,shape,native,mod):
    Oracle,cut,_,image,_=mod
    key=(RULE,pid,rep,m)
    # Proposed shared/serial algorithms get identical auxiliary seed; their
    # consumption may diverge after scheduling. All three get identical physical tape.
    aux=random.Random(seed(*key,'aux-image' if arm=='image' else ('aux',shape)))
    t=time.monotonic()
    b.reset(seed(*key,'physical')); b.context(prompt); marked=Fingerprint(b)
    o=Oracle(marked,CAP,t+SLA if native else float('inf'),key)
    o.block=BLOCK; z=None; reason=None
    try:
        if arm=='image':z=[image(o,aux,'2.75') for _ in range(m)]
        else:z=sample(o,aux,m,shape[0],shape[1],A,arm=='shared')
    except cut as e:reason=str(e)
    b.sync(); dt=time.monotonic()-t
    if native and dt>SLA:z=None;reason='wall'
    assert 0<=o.logical<=o.valid<=o.paid<=CAP
    assert z is None or len(z)==m
    return dict(id=pid,rep=rep,m=m,arm=arm,shape=shape,paid=o.paid,logical=o.logical,
                valid=o.valid,delivered=z is not None,cut=reason,wall=dt,
                clock="native" if native else "cpu_replay_not_gpu",
                first=sha(enc(marked.first)) if marked.first is not None else None,
                duplicates=(sum(v*(v-1)//2 for v in collections.Counter(z).values()) if z is not None else None))

def summary(rows,native):
    return dict(n=len(rows),complete=sum(r['delivered'] for r in rows),
                delivery=mean(r['delivered'] for r in rows),actual_rows=mean(r['paid'] for r in rows),
                penalized_rows=mean(r['paid'] if r['delivered'] else CAP for r in rows),
                rmst_s=mean(r['wall'] if r['delivered'] else SLA for r in rows) if native else None)
def ratios_and_decision(cells,native):
    result={}
    for m in SIZES:
        arms={a:summary([r for rs in cells for r in rs if r['m']==m and r['arm']==a],native)
              for a in ('shared','serial','image')}
        comparisons={}
        for a in ('serial','image'):
            s,b=arms['shared'],arms[a]
            dr=s['delivery']-b['delivery']; rr=s['penalized_rows']/b['penalized_rows']
            wr=s['rmst_s']/b['rmst_s'] if native else None
            # Clear delivery gain, or cost + wall win at nearly equal delivery.
            comparisons[a]=dict(delivery_delta=dr,penalized_row_ratio=rr,rmst_ratio=wr,
              dev_edge=(dr>=.10 or (dr>=-.05 and rr<=.90 and (not native or wr<=.90))))
        result[m]=dict(arms=arms,vs=comparisons,qualifies=(arms['shared']['delivery']>=.50
                            and all(x['dev_edge'] for x in comparisons.values())))
    return result
def main(a):
    native=a.mode=='native'
    if native:
        assert not a.archive,'native mode cannot use an empirical pool'
        if not os.environ.get('A1_NEW_CARD_UUID') or not os.environ.get('A1_NEW_CARD_BOOT'):
            raise SystemExit('run under the already verified G4 owner; A1_NEW_CARD_UUID/BOOT absent')
    runtime=a.runtime.resolve(); out=a.out.resolve()
    mod=load_runtime(runtime,native); _,_,provider,_,stamps=mod; dev=[]
    if native:
        raw=a.panel.read_bytes() if a.panel else (runtime/'panel.json').read_bytes()
        panel=json.loads(raw)['dev']
        assert len(panel)>=TUNE+VALIDATE and all(len(z)==3 for z in panel)
        dev=[(k,p,None) for _,k,p in panel[:TUNE+VALIDATE]]
        b,deps,uuid,boot=provider(SimpleNamespace(root=runtime/'repo',out=out,model='XL'))
        stamps.update({p.name:sha(p.read_bytes()) for p in deps})
        identity=[uuid,boot]
    else:
        if not a.archive:raise SystemExit('CPU mode needs a CALM_WORD16_DEV_PAIRED_COUNTS archive')
        raw=a.archive.read_bytes(); ar=json.loads(gzip.decompress(raw))
        assert ar['stage']=='dev' and len(ar['contexts'])>=TUNE+VALIDATE
        dev=[(x['id'],'',Archive(x['counts_h2'],ar['raw_draws_each_half'])) for x in ar['contexts'][:TUNE+VALIDATE]]
        identity=None
    assert len(set(x[0] for x in dev))==len(dev)
    protocol=dict(rule=RULE,mode=a.mode,source_hash=sha(raw),runtime=identity,
       stages=dict(shape_tune=TUNE,screen=VALIDATE),grid=GRID,alpha=A,ms=SIZES,
       reps=dict(tune=2,screen=4),cap=CAP,block=BLOCK,sla=SLA,
       ids=[x[0] for x in dev],source=stamps,scope='DEV only; ordered labels from one prefix. Physical rows include invalid labels. No correctness inference from deadline survivors; floating marked prototype has no certified roundoff TV bound.')
    freeze(out/'protocol.json',protocol); seal=sha((out/'protocol.json').read_bytes())
    allcells={}
    for stage,subset,reps in (('tune',dev[:TUNE],2),('screen',dev[TUNE:],4)):
        collected=[]; expected=(len(GRID)+0)*2*len(SIZES)*reps if stage=='tune' else 3*len(SIZES)*reps
        for j,(pid,prompt,archive_backend) in enumerate(subset):
            file=out/stage/f'{j:02d}.json'
            if file.exists():
                d=json.loads(file.read_bytes())
                assert (d['protocol'],d['id'],len(d['rows']))==(seal,pid,expected)
                collected.append(d['rows']);continue
            rows=[]
            for rep in range(reps):
                jobs=[(m,arm,g) for m in SIZES for g in (GRID if stage=='tune' else [picks[m]])
                      for arm in (('serial','shared') if stage=='tune' else ('serial','shared','image'))]
                random.Random(seed(RULE,stage,pid,rep,'order')).shuffle(jobs)
                for m,arm,g in jobs:
                    rows.append(attempt(b if native else archive_backend,prompt,pid,rep,m,arm,g,native,mod))
                # Misses before first physical batch are reported, not silently declared paired.
                for m in SIZES:
                    sent={r['first'] for r in rows if r['rep']==rep and r['m']==m and r['first'] is not None}
                    assert len(sent)<=1,'source reset did not replay identical physical sample prefix'
            assert len(rows)==expected
            write(file,dict(protocol=seal,id=pid,rows=rows));collected.append(rows)
            print(stage,j+1,'/',len(subset),flush=True)
        allcells[stage]=collected
        if stage=='tune':
            rr=[r for c in collected for r in c if r['arm']=='shared']
            def rank(m,g):
                x=summary([r for r in rr if r['m']==m and tuple(r['shape'])==g],native)
                return (-x['complete'],x['penalized_rows'],g)
            picks={m:min(GRID,key=lambda g:rank(m,g)) for m in SIZES}
            freeze(out/'picks.json',dict(protocol=seal,picks=picks))
    screen=ratios_and_decision(allcells['screen'],native)
    action=('ELIGIBLE_FOR_INDEPENDENT_NATIVE_HOLDOUT' if native else 'ELIGIBLE_FOR_SMALL_NATIVE_DEV') if any(x['qualifies'] for x in screen.values()) else 'STOP_DO_NOT_SCALE'
    receipts={str(f.relative_to(out)):sha(f.read_bytes()) for stage in ('tune','screen') for f in sorted((out/stage).glob('*.json'))}
    result=dict(protocol=seal,picks=picks,screen=screen,decision=action,scope='Eight disjoint DEV prefixes; directional allocation rule, not confirmatory evidence. Approximate source CPU results cannot establish native TV or wall.',receipts=receipts)
    write(out/'complete.json',result);print(json.dumps({'decision':action,'screen':screen},indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('mode',choices=['native','archive'])
    ap.add_argument('--runtime',type=Path,required=True,help='deployed XL runtime containing repo/ and p4_native_runtime.py')
    ap.add_argument('--out',type=Path,required=True);ap.add_argument('--panel',type=Path);ap.add_argument('--archive',type=Path)
    main(ap.parse_args())
