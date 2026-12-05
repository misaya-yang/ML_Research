from pathlib import Path
import subprocess,json,hashlib,time
_workspace=Path(__file__).resolve().parents[3]
_cfg=json.loads((_workspace/'plan/queue.json').read_bytes())
d=_workspace.parents[1]/_cfg['old_g4']['progress'];d.mkdir(parents=True,exist_ok=True)
root='/content/m128-fidelity-holdout-778138f2/'
base=root+'receipts/m128-native-holdout/'
cli=Path.home()/'.local/bin/colab'
def pull(src,filename):
    f=d/filename; t=f.with_suffix('.part')
    try:
        s=subprocess.run([str(cli),'download','-s','a1-calm-g4',src,str(t)],capture_output=True,timeout=22)
        if s.returncode==0 and t.exists() and t.stat().st_size:t.replace(f);return f
    except subprocess.TimeoutExpired:pass
    t.unlink(missing_ok=True);return None
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for ii in range(150):
    log=pull(root+'holdout-retry.log','holdout-retry.log') or pull(root+'holdout.log','holdout.log')
    if log and 'Traceback (most recent call last)' in log.read_text():print('holdout raised exception; inspect log',flush=True);break
    seal=pull(base+'complete.json','complete.json')
    if seal is None:time.sleep(40);continue
    doc=json.loads(seal.read_bytes()); assert len(doc['receipt_shas'])==32
    pr=pull(base+'protocol.json','protocol.json')
    if not pr or sha(pr)!=doc['protocol']:time.sleep(30);continue
    failures=[]
    for k,v in doc['receipt_shas'].items():
        assert Path(k).name==k
        f=d/k
        if f.exists() and sha(f)==v:continue
        f=pull(base+k,k)
        if not f or sha(f)!=v:failures.append(k)
    if failures:print('partial pull',failures,flush=True);time.sleep(30);continue
    print(json.dumps(dict(verified=32,scope=doc['scope'],stats=doc['stats'])),flush=True);break
