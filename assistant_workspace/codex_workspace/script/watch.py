"""Read the registered Colab stages and published receipts. No execute, stop, or restart."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import argparse, hashlib, json, os, re, shutil, subprocess, tempfile

WORKSPACE = Path(__file__).resolve().parents[1]
REPO = WORKSPACE.parents[1]
PLAN, STATE = WORKSPACE / 'plan', WORKSPACE / 'plan/.state'
# Existing Air monitor cache is a read-only, transitional artifact, never a queue or write target.
OLD_CACHE = REPO / 'experiments/paper_pipeline/state'

def utc(path):
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat() if path else None

def load(path):
    if path is None: return None
    try: return json.loads(path.read_bytes())
    except (OSError, ValueError): return None

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def latest(paths, want_json=False):
    choices=[p for p in paths if p.is_file() and (not want_json or load(p) is not None)]
    return max(choices,key=lambda p:p.stat().st_mtime_ns,default=None)

def read_text(path):
    return path.read_text(errors='replace') if path else ''

def count(text, pattern):
    return max((int(x) for x in re.findall(pattern,text,re.M)),default=0)

def download(session, remote, key):
    target=STATE/key
    target.parent.mkdir(parents=True,exist_ok=True)
    cli=os.environ.get('COLAB_BIN') or shutil.which('colab') or str(Path.home()/'.local/bin/colab')
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staging=Path(tmp)/'download'
        try:
            run=subprocess.run([cli,'download','-s',session,remote,str(staging)],capture_output=True,timeout=25)
            if run.returncode or not staging.is_file() or not staging.stat().st_size:
                return 'unavailable_or_not_written'
            if key.endswith('.json') and load(staging) is None:
                return 'invalid_json_kept_previous'
            staging.replace(target)
            return 'fresh'
        except (OSError,subprocess.TimeoutExpired):
            return 'connection_unconfirmed'

def local_result(spec):
    if not spec or not spec.get('seal_local'): return {}
    path=WORKSPACE/spec['seal_local']
    actual=sha(path) if path.is_file() else None
    expected=spec.get('seal_sha256')
    ok=bool(actual and expected and actual==expected)
    obj=load(path) if ok else {}
    out={'path':spec['seal_local'],'sha256':actual,'matches_frozen_sha256':ok}
    out.update({k:obj[k] for k in ('decision','reps','workers','nshards','seconds') if k in obj})
    if 'rows' in obj: out['cells']=len(obj['rows'])
    if spec.get('mixture_local'):
        mix=WORKSPACE/spec['mixture_local']
        mo=load(mix)
        out['mixture_valid']=bool(mo and sha(mix)==spec.get('mixture_sha256') and mo.get('input_sha256')==actual)
    return out

def sealed(path, expected):
    seal=load(path/'complete.json')
    if not isinstance(seal,dict): return None
    members=seal.get('receipt_shas',{})
    ok=isinstance(members,dict) and len(members)==expected and (path/'protocol.json').is_file() and sha(path/'protocol.json')==seal.get('protocol')
    ok=ok and all(Path(n).name==n and (path/n).is_file() and sha(path/n)==h for n,h in members.items())
    return {'listed':len(members) if isinstance(members,dict) else 0,'expected':expected,'verified':bool(ok),'seal_sha256':sha(path/'complete.json')}

def show(cfg, remote=False):
    a,b=cfg['new_g4'],cfg['old_g4']; x,y=REPO/a['progress'],REPO/b['progress']
    cpu=cfg.get('cpu',{})
    tasks={'xl/status.json':(a['session'],a['root']+'/status.json'),
           'xl/p4_stage.txt':(a['session'],a['p4_stage']),
           'l/holdout-retry.log':(b['session'],b['root']+'/holdout-retry.log')}
    keys={'near_two':'near-two','known_tail':'known-tail'}
    for name,stem in keys.items():
        if name in cpu:
            for source,ext in [('dispatch.json','json'),('cpu.log','log')]:
                tasks[f'cpu/{stem}.{ext}']=(cpu[name]['session'],cpu[name]['root']+'/'+source)
    flags={}
    if remote:
        with ThreadPoolExecutor(max_workers=3) as ex:
            futures={k:ex.submit(download,s,p,k) for k,(s,p) in tasks.items()}
            flags={k:fu.result() for k,fu in futures.items()}
    def cache(key,*more):
        if flags.get(key)=='fresh': return STATE/key
        return latest([STATE/key,OLD_CACHE/key,*more],key.endswith('.json'))
    status=cache('xl/status.json',x/'status.json')
    p4=cache('xl/p4_stage.txt')
    log_old=cache('l/holdout-retry.log',y/'holdout-retry.log',y/'holdout.log')
    old=read_text(log_old); js=load(status) or {}
    lane=js.get('lane'); detail={}
    if lane in a['stages']:
        key=f'xl/{lane}.log'
        if remote: flags[key]=download(a['session'],a['root']+'/'+lane+'.log',key)
        ll=cache(key,x/(lane+'.log')); txt=read_text(ll)
        detail={'lane':lane,'completed_prefixes':count(txt,r'^CELL \w+ (\d+) '),'log_observed_utc':utc(ll),'last_lines':txt.splitlines()[-3:]}
    old_seal=sealed(y,b['stages']['confirm'])
    new_seals={}
    for stage,n in a['stages'].items():
        seen=sealed(x/stage,n)
        if seen and seen['verified']: new_seals[stage]={'count':n,'seal':seen['seal_sha256']}
    out={'utc':datetime.now(timezone.utc).isoformat(),'mode':'remote_read_only' if remote else 'local_receipts_and_last_observations',
         'fresh_reads':flags,
         'new_g4':{'status':js,'status_observed_utc':utc(status),'p4_stage':read_text(p4).strip() or js.get('p4_stage'),
                   'progress':detail,'verified':new_seals,'expected':a['stages']},
         'old_g4':{'observed_prefixes':count(old,r'^m128-holdout prefixes (\d+)$'),'log_observed_utc':utc(log_old),
                   'last_lines':old.splitlines()[-3:],'local_seal_sha_count':old_seal['listed'] if old_seal else 0,
                   'local_seal':old_seal,'expected':b['stages']}}
    for name,stem in keys.items():
        if name not in cpu: continue
        k=f'cpu/{stem}.json'; log=cache(f'cpu/{stem}.log')
        out['cpu_'+name]={'boot_read':flags.get(k),'dispatch':load(cache(k)),'log_observed_utc':utc(log),
                          'last_lines':read_text(log).splitlines()[-3:],'sealed_result':local_result(cpu[name])}
    if 'poisson_dev' in cpu: out['cpu_poisson_dev']=local_result(cpu['poisson_dev'])
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--remote',action='store_true',help='download status/logs only; without this, all data are local and may be stale')
    args=parser.parse_args()
    print(json.dumps(show(json.loads((PLAN/'queue.json').read_text()),args.remote),indent=2,ensure_ascii=False))
