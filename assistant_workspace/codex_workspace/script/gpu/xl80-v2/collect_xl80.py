import hashlib,json,subprocess,time
from pathlib import Path
_workspace=Path(__file__).resolve().parents[3]
_cfg=json.loads((_workspace/'plan/queue.json').read_bytes())
cache=_workspace.parents[1]/_cfg['new_g4']['progress'];cache.mkdir(parents=True,exist_ok=True)
cli=Path.home()/'.local/bin/colab'
r='/content/xl80-paper-20261205'
def pull(path,p):
    p.parent.mkdir(exist_ok=True,parents=True);tmp=p.with_suffix('.part')
    try:
        c=subprocess.run([str(cli),'download','-s','a1-calm-g4-3ade0321',f'{r}/{path}',str(tmp)],capture_output=True,timeout=25)
        if c.returncode==0 and tmp.stat().st_size:tmp.replace(p);return p
    except (OSError,subprocess.TimeoutExpired):pass
    tmp.unlink(missing_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
seen=set()
while True:
    f=pull('status.json',cache/'status.json')
    if not f:
        time.sleep(120);continue
    status=json.loads(f.read_bytes())
    key=(status['phase'],status.get('lane'),status.get('attempt'),status.get('p4_stage'))
    if key not in seen:
        print(json.dumps(status),flush=True);seen.add(key)
    if status['phase'].startswith('failed'):
        if status.get('lane'):pull(status['lane']+'.log',cache/(status['lane']+'.log'))
        break
    for lane in ('smoke','dev','confirm','scale'):
        dst=cache/lane
        if (dst/'verified.json').exists():continue
        s=pull(f'receipts/{lane}/complete.json',dst/'complete.json')
        if not s:break
        seal=json.loads(s.read_bytes())
        q=pull(f'receipts/{lane}/protocol.json',dst/'protocol.json')
        if not q or sha(q)!=seal['protocol']:break
        valid=True
        for name,h in seal['receipt_shas'].items():
            assert Path(name).name==name
            p=dst/name
            if not p.exists() or sha(p)!=h:
                p=pull(f'receipts/{lane}/{name}',p)
            if not p or sha(p)!=h:valid=False;break
        if not valid:break
        (dst/'verified.json').write_text(json.dumps(dict(count=len(seal['receipt_shas']),seal=sha(s))))
        print('VERIFIED',lane,len(seal['receipt_shas']),flush=True)
    if status['phase']=='finished' and (cache/'scale/verified.json').exists():break
    time.sleep(120)
