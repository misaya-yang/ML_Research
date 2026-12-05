#!/usr/bin/env python3
"""Execute existing A1 stages on an already authorized host; never provisions runtimes."""
from argparse import ArgumentParser
from datetime import datetime, timezone
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
from time import monotonic, sleep
from zipfile import ZipFile
BASE=Path(__file__).resolve().parents[1]
REPO=BASE.parents[2]
sys.path.insert(0,str(BASE))
def utc():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def sha(p):return sha256(p.read_bytes()).hexdigest()
def atomic(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+'.part')
    with t.open('w') as f:
        json.dump(obj,f,indent=2); f.flush(); os.fsync(f.fileno())
    t.replace(p)
def emit(out,event,**kw):
    row=dict(event=event,utc=utc(),**kw)
    with (out/'pipeline.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
    print(json.dumps(row),flush=True)
def command(out,name,path,*arg):
    cmd=[sys.executable,'-Bu',str(path),*map(str,arg)]
    emit(out,'stage_started',name=name,command=cmd)
    with (out/(name+'.log')).open('ab',buffering=0) as f:
        subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
def artifact(out,name,files):
    hashes={str(p.resolve().relative_to(out.resolve())):sha(p) for p in files}
    atomic(out/'receipts'/(name+'.json'),dict(name=name,utc=utc(),files=hashes))
    emit(out,'stage_verified',name=name,artifacts=len(files))
def complete(out,name):
    p=out/'receipts'/(name+'.json')
    if not p.exists():return False
    fs=json.loads(p.read_text())['files']
    if not fs or not all((out/x).is_file() and sha(out/x)==h for x,h in fs.items()):
        raise ValueError(f'Corrupt completed step: {name}; preserve files, investigate before resuming')
    return True
def gpu(role):
    p=subprocess.run(['nvidia-smi','--query-gpu=name,memory.free','--format=csv,noheader,nounits'],text=True,capture_output=True,check=True)
    apps=subprocess.run(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],text=True,capture_output=True,check=True)
    if role=='g4' and apps.stdout.strip():
        raise RuntimeError('G4 is already occupied. Do not launch alongside the existing allocation.')
    if role=='a100' and min(int(x.rsplit(',',1)[-1]) for x in p.stdout.splitlines() if x.strip())<6144:
        raise RuntimeError('A100 does not have the agreed 6144 MiB free.')
    return {'device':p.stdout.strip(),'existing_compute_pids':apps.stdout.strip()}
def wait_g4_release(seconds=30):
    # A clean child exit can precede CUDA context/NVML teardown by a few seconds.
    # Wait only after one of our own stages exits, never for an unrelated live job.
    stop=monotonic()+seconds
    while True:
        try:return gpu('g4')
        except RuntimeError:
            if monotonic()>=stop:raise
            sleep(2)
def verify_zip(path):
    with ZipFile(path) as z:
        if z.testzip():raise ValueError('bad zip CRC')
        table=json.loads(z.read('manifest.json'))
        if not table or any(sha256(z.read(n)).hexdigest()!=h for n,h in table.items()):
            raise ValueError('bad content digest')
def g4(args):
    from calm_pro_handoff import freeze,word_holdout
    a=SimpleNamespace(source=REPO,out=args.out/'calm',panel=args.panel,history=args.history)
    a.out.mkdir(exist_ok=True)
    if not complete(args.out,'g4_exact_patch'):
        command(args.out,'g4_patch1024',Path(__file__).resolve(),'g4-patch-child',
                '--panel',args.panel,'--history',args.history,'--out',args.out)
        wait_g4_release()
        blocks=list((args.out/'readback').glob('patch1024-holdout.*.zip'))
        final=args.out/'readback'/'patch1024-holdout.zip'
        if len(blocks)!=6:raise ValueError('need all six independent exact holdout blocks')
        for x in [*blocks,final]:verify_zip(x)
        artifact(args.out,'g4_exact_patch',[*blocks,final])
    if args.exact_only:return
    extra=['--source',a.source,'--out',a.out,'--panel',a.panel,'--history',a.history]
    if not complete(args.out,'g4_word_dev'):
        for stage in ('smoke','dev'):
            command(args.out,'g4_word_'+stage,BASE/'calm_pro_deadline_base.py',*extra,'--stage',stage)
            wait_g4_release()
        decision=freeze(a)
        artifact(args.out,'g4_word_dev',[a.out/'postdev_decision.json',a.out/'dev_short'/'summary.json'])
    else: decision=json.loads((a.out/'postdev_decision.json').read_text())
    if not decision['word_secondary']:emit(args.out,'word_holdout_not_run',reasons=decision['reasons']);return
    if not complete(args.out,'g4_word_holdout'):
        word_holdout(a,decision)
        f=args.out/'readback'/'word-first48-final.zip'
        verify_zip(f);artifact(args.out,'g4_word_holdout',[f])
def a100(args):
    import numpy as np
    parts=[json.loads(l) for l in args.panel.read_text().splitlines() if l.strip()]
    ids=[str(x['id']) for x in parts]
    if len(set(ids))!=288 or len(parts)!=288:raise ValueError('need 288 distinct frozen IDs')
    outputs=args.out/'npz'
    for split,n in (('dev',32),('holdout',256)):
        stage='a100_static_'+split
        if complete(args.out,stage):continue
        part=[x for x in parts if x['split']==split]
        if len(part)!=n:raise ValueError('split size mismatch')
        command(args.out,stage,BASE/'qwen_hidden_logit_collect.py','--panel',args.panel,'--out',outputs,'--split',split,'--micro',args.micro)
        m=outputs/'manifest.json'
        M=json.loads(m.read_text())
        if M['panel_sha256']!=sha(args.panel):raise ValueError('collector used a different panel')
        checked=[m]
        for x in part:
            f=outputs/(sha256(str(x['id']).encode()).hexdigest()[:24]+'.npz')
            with np.load(f,allow_pickle=False) as z:
                lp=z['logp'];raw=z['sample']
                if str(z['context_id'])!=str(x['id']) or str(z['split'])!=split or lp.ndim!=1 or raw.shape!=(32768,) or not np.isclose(np.exp(lp).sum(),1,atol=1e-5):
                    raise ValueError(f'content/probability mismatch: {f.name}')
            checked.append(f)
        artifact(args.out,stage,checked)
def cpu(args):
    if not args.npz or not args.npz.is_dir():raise ValueError('--npz must point to the A100 archived output')
    inputs=sorted(args.npz.glob('*.npz'))
    if not inputs:raise ValueError('missing panel files')
    true_laws=args.out/'exact_cost.json'; cross=args.out/'crossover.json'
    for name,path,cmd in [
        ('cpu_exact_cost',true_laws,[BASE/'exact_cost_fingerprint.py',args.npz,true_laws,'--reps',args.reps]),
        ('cpu_crossover',cross,[BASE/'exact_gate_crossover.py',args.npz,true_laws,cross])]:
        if complete(args.out,name):continue
        command(args.out,name,*cmd);artifact(args.out,name,[path])
def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('role',choices=['g4','a100','cpu','g4-patch-child'])
    ap.add_argument('--panel',type=Path); ap.add_argument('--history',type=Path); ap.add_argument('--npz',type=Path)
    ap.add_argument('--out',type=Path,required=True);ap.add_argument('--micro',type=int,default=4);ap.add_argument('--reps',type=int,default=128)
    ap.add_argument('--exact-only',action='store_true');ap.add_argument('--plan',action='store_true')
    a=ap.parse_args()
    required={'g4':['panel','history'],'a100':['panel'],'cpu':['npz'],'g4-patch-child':['panel','history']}
    if any(not getattr(a,k) for k in required[a.role]):ap.error('needs '+','.join(required[a.role]))
    if a.plan:
        print(json.dumps({'role':a.role,'required':required[a.role],'output':str(a.out),'runs_cuda':a.role!='cpu'}));return
    for k in ('out','npz','panel','history'):
        p=getattr(a,k)
        if p is not None:setattr(a,k,p.resolve())
    a.out.mkdir(parents=True,exist_ok=True)
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
    if a.role=='g4-patch-child':
        # Only the locked parent calls this private phase. A separate process
        # lets its native CUDA state go before subsequent word profiling.
        from calm_pro_handoff import package
        from calm_strict_patch import strict_patch
        from calm_confirmation import canonical
        x=SimpleNamespace(source=REPO,out=a.out/'calm',panel=a.panel,history=a.history)
        strict_patch(x,lambda event,**kw:emit(a.out,event,**kw),
            lambda n,files:package(x,n,{k:canonical(v) for k,v in files.items()}))
        return
    with (a.out/'owner.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fp={'role':a.role,'panel_sha256':sha(a.panel) if a.panel else None,'history_sha256':sha(a.history) if a.history else None,
            'npz_inputs':{p.name:sha(p) for p in sorted(a.npz.glob('*.npz'))} if a.npz else None,
            'launcher_sha256':sha(Path(__file__)),
            'code_sha256':{n:sha(BASE/n) for n in ({
                'g4':('calm_confirmation.py','calm_strict_patch.py','calm_pro_handoff.py','calm_pro_deadline_base.py','deadline_empirical_bound.py'),
                'a100':('qwen_hidden_logit_collect.py',),
                'cpu':('exact_cost_fingerprint.py','exact_gate_crossover.py','pro_bounded_replay.py','head_budget_replay.py','deadline_empirical_bound.py')}[a.role])}}
        fp.update({'reps':a.reps} if a.role=='cpu' else {'micro':a.micro} if a.role=='a100' else {})
        manifest=a.out/'frozen_inputs.json'
        if manifest.exists() and json.loads(manifest.read_text())!=fp:raise ValueError('frozen inputs changed; use new run directory')
        if not manifest.exists():atomic(manifest,fp)
        if a.role!='cpu':emit(a.out,'cuda_preflight',**gpu(a.role))
        try:{'g4':g4,'a100':a100,'cpu':cpu}[a.role](a)
        except Exception as e:emit(a.out,'pipeline_failed',detail=str(e));raise
        emit(a.out,'pipeline_complete',role=a.role)
if __name__=='__main__':main()
