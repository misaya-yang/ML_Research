"""A* durable staged runner. New card only. Never allocates or keeps a card alive."""
import argparse, fcntl, hashlib, json, math, os, platform, signal
import subprocess, sys, tempfile, time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
LANES={'calm_quality': {'max_hours': {'canary':.6,'dev':1.4,'holdout':4.1,'expand':3}},
       'decisions': {'max_hours': {'canary':.6,'dev':1.8,'holdout':4.1,'expand':3}},
       'calm_quality_xl': {'max_hours': {'canary':.40,'dev':1.30,'holdout':3.0}}}
STAGES=('canary','dev','holdout')

def save(dst,obj):
    dst.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=dst.parent,delete=False) as f:
        json.dump(obj,f,sort_keys=True,indent=2,allow_nan=False); f.write('\n')
        f.flush();os.fsync(f.fileno())
    os.replace(f.name,dst)

def load(path):return json.loads(path.read_text())
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fingerprint(lane):
    d=ROOT/lane
    return {str(p.relative_to(ROOT)):hashfile(p) for p in sorted(d.rglob('*'))
            if p.is_file() and p.suffix in ('.py','.json','.jsonl','.txt','.csv','.tsv')
            and not any(z.startswith('.') or z=='__pycache__' for z in p.relative_to(d).parts)}
def name():
    p=subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,driver_version','--format=csv,noheader,nounits'],text=True)
    r=[z.strip() for z in p.splitlines() if z.strip()]
    if len(r)!=1 or not any(x in r[0].upper() for x in ('A100','RTX PRO 6000','G4','BLACKWELL')):
        raise RuntimeError('Need one dedicated A100 or G4; no substitute or co-tenancy')
    n,m,v=[z.strip() for z in r[0].split(',')]
    return {'gpu':n,'memory_mib':int(m),'driver':v}

def run(argv,limit,exp_stop=None,extra_env=None):
    print('ASTAR_STAGE_START',*(str(x) for x in argv),flush=True)
    ec={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONUNBUFFERED':'1',**(extra_env or {})}
    if exp_stop is not None:ec['ASTAR_STOP_EPOCH']=str(exp_stop);ec['A2_STOP_EPOCH']=str(exp_stop)
    p=subprocess.Popen([str(x) for x in argv],cwd=ROOT,env=ec,start_new_session=True)
    try:return p.wait(timeout=limit)
    except (subprocess.TimeoutExpired,KeyboardInterrupt) as bad:
        if p.poll() is None:
            try:os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError:pass
        try:p.wait(timeout=8)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGKILL);p.wait()
        if isinstance(bad,KeyboardInterrupt):raise
        return 124

def find_receipt(path,stage,mock=False):
    # Worker files are sufficient only with explicit stage and positive observed count.
    poss=[path/(stage+'-complete.json'),path/stage/'stage_done.json',path/(stage+'_complete.json')]
    poss += list(path.glob('*/'+stage+'/stage_done.json'))+list(path.glob('*/*/'+stage+'/stage_done.json'))
    branch='mock' if mock else 'real'
    poss += list((path/'decisions'/branch).glob('*/'+stage+'/stage_done.json'))
    matches=[]
    for p in poss:
        if not p.is_file():continue
        obj=load(p)
        count=next((obj[k] for k in ('n','expected','completed','rows','num_cells') if type(obj.get(k)) is int),0)
        if obj.get('stage')==stage and count>0:return p
    return None

def lane_env(python,out,lane,deadline,mock):
    req=ROOT/lane/"requirements.txt"
    if mock or not req.is_file():return {}
    deps=Path("/content/astar-decision-deps")/hashfile(req)[:16]
    mark=deps/"_astar_dependencies_complete.json"
    if not mark.exists():
        deps.mkdir(parents=True,exist_ok=True)
        seconds=min(1200,deadline-time.time()-.1)
        if seconds<30:raise RuntimeError('Too little time for the distinct evaluation dependencies')
        rc=run([python,"-m","pip","--disable-pip-version-check","install","--retries","2",
                "--target",deps,"-r",req],seconds)
        if rc:raise RuntimeError(f"Distinct lane environment unavailable ({rc})")
        save(mark,{"sha256":hashfile(req),"python":platform.python_version()})
    return {"PYTHONPATH":str(deps)+(os.pathsep+os.environ["PYTHONPATH"] if "PYTHONPATH" in os.environ else "")}

def phase(python,out,lane,stage,deadline,mock):
    path=out/lane; wrapper=out/'queue'/f'{lane}-{stage}.json'
    current=find_receipt(path,stage,mock)
    if current and wrapper.is_file() and load(wrapper).get('state')=='complete':
        print('ASTAR_STAGE_SKIP',lane,stage,flush=True);return True
    left=min(deadline-time.time(),LANES[lane]['max_hours'][stage]*3600)
    if left < (1 if mock else 60):return False
    source='calm_quality' if lane=='calm_quality_xl' else lane
    argv=[python,ROOT/source/'run.py','--out',path,'--stage',stage]
    if lane=='calm_quality_xl':argv.extend(['--model','XL'])
    if mock:argv.append('--mock')
    started=time.time()
    save(wrapper,{'state':'running','started':started})
    try:
        e=lane_env(python,out,lane,deadline,mock)
    except RuntimeError as bad:
        save(wrapper,{'state':'incomplete','reason':str(bad),'started':started})
        return False
    actual=min(left,deadline-time.time())
    if actual <=0:return False
    rc=run(argv,actual,time.time()+actual-20 if not mock else None,e)
    ready=find_receipt(path,stage,mock)
    ok=rc==0 and ready is not None
    save(wrapper,{'state':'complete' if ok else 'incomplete','returncode':rc,
                  'child_receipt':str(ready.relative_to(out)) if ready else None,
                  'started':started,'elapsed_s':time.time()-started})
    print('ASTAR_STAGE_END',lane,stage,ok,flush=True);return ok

def evaluator(out,lane,deadline):
    source='calm_quality' if lane=='calm_quality_xl' else lane
    choice=next((ROOT/source/p for p in ('analyze.py','report.py') if (ROOT/source/p).exists()),None)
    if not choice or deadline-time.time()<20:return
    rc=run([sys.executable,choice,'--out',out/lane],min(deadline-time.time(),240))
    save(out/'queue'/(lane+'-report.json'),{'returncode':rc,'time':time.time()})

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--hours',type=float,default=11.75)
    cli.add_argument('--deadline-epoch',type=float)
    cli.add_argument('--lanes',nargs='+',choices=('calm_quality','decisions'),default=['calm_quality','decisions'])
    cli.add_argument('--through',choices=STAGES,default='holdout')
    cli.add_argument('--mock',action='store_true');a=cli.parse_args()
    if not 0<a.hours<=12:cli.error('hours must be in (0,12]')
    if not a.mock and (not os.path.ismount('/content/drive') or
            not a.out.resolve().is_relative_to(Path('/content/drive/MyDrive'))):
        cli.error('Mount private Drive; real run cannot use transient storage')
    hw={'gpu':'cpu-mock'} if a.mock else name()
    leaf=''.join(c if c.isalnum() or c in '-_' else '_' for c in hw['gpu'])
    if not a.mock:leaf+=f"-{hw['memory_mib']}MiB"
    out=a.out.resolve()/leaf
    with (Path(tempfile.gettempdir())/('astar-'+('cuda' if not a.mock else hashlib.sha256(str(out).encode()).hexdigest()[:16])+'.lock')).open('a+') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        out.mkdir(exist_ok=True,parents=True)
        probe=out/'checkpoint_probe.json';v={'ns':time.time_ns()}
        save(probe,v)
        if load(probe)!=v:raise RuntimeError('Drive persistence read-back mismatch')
        probe.unlink()
        for lane in dict.fromkeys(a.lanes):
            if not (ROOT/lane/'run.py').is_file():cli.error(f'package missing {lane}/run.py')
            contract=out/'queue'/f'{lane}-contract.json'
            v={'schema':1,'mode':'mock' if a.mock else 'actual','hardware':hw,'python':platform.python_version(),
               'worker_files':fingerprint(lane)}
            if contract.exists() and load(contract)!=v:raise RuntimeError('Software or accelerator changed, use fresh run id')
            save(contract,v)
        seq=STAGES[:STAGES.index(a.through)+1]
        cutoff=min([time.time()+3600*a.hours]+([a.deadline_epoch] if a.deadline_epoch else []))
        cutoff-=60 if not a.mock else 0
        bad=[];scientific_stop=[];available=list(dict.fromkeys(a.lanes))
        # Prove both lanes can do useful work before one lane consumes all the time.
        for stage in seq:
            for lane in available[:]:
                if not a.mock and stage=='holdout' and lane=='decisions':
                    gate=find_receipt(out/lane,'dev',False)
                    if gate and load(gate).get('run_holdout') is False:
                        scientific_stop.append('decisions/holdout: DEV_GATE_NO_GO')
                        available.remove(lane)
                        print('ASTAR_DEV_GATE_NO_GO',lane,flush=True)
                        continue
                if not phase(sys.executable,out,lane,stage,cutoff,a.mock):
                    bad.append(f'{lane}/{stage}');available.remove(lane)
        if a.through=='holdout':
            for lane in available:evaluator(out,lane,cutoff)
        extended=False
        d=out/'calm_quality'/'decision.json'
        if (not a.mock and a.through=='holdout' and 'calm_quality' in available
            and d.is_file() and load(d).get('expand_xl') is True and cutoff-time.time()>=2.5*3600):
            extended=True
            contract=out/'queue'/'calm_quality_xl-contract.json'
            v={'schema':1,'hardware':hw,'python':platform.python_version(),'worker_files':fingerprint('calm_quality'),'variant':'XL'}
            if contract.exists() and load(contract)!=v:raise RuntimeError('XL extension contract changed')
            save(contract,v)
            for stage in STAGES:
                if not phase(sys.executable,out,'calm_quality_xl',stage,cutoff,a.mock):
                    bad.append('calm_quality_xl/'+stage);break
            else:evaluator(out,'calm_quality_xl',cutoff)
        save(out/'queue_summary.json',{'time':time.time(),'mode':'mock' if a.mock else 'actual','extended_xl':extended,
                                      'lanes':a.lanes,'through':a.through,'incomplete':bad,'scientific_stop':scientific_stop})
        print('ASTAR_QUEUE_FINISHED',out,bad,flush=True)
        return int(bool(bad))

if __name__=='__main__':sys.exit(main())
