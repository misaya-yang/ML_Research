"""Replace v1 before launch only. Cannot stop a native GPU experiment."""
from pathlib import Path
import hashlib,json,os,shutil,signal,subprocess,time
C=Path('/content');R=C/'xl80-paper-20261205';P=C/'p4_general'
B=C/'xl80-paper-20261205-v2.tgz'
SHA='2e3e8b41d4742e6b6f4a8864a72d424e9a4b07d9d129f5287d2d2bbdf4a44748'
uuid='GPU-7b9ee600-dc36-e1a6-8918-a87de91050e8'
boot='d5b3c7cb-0b26-4852-9d37-0cf6a5926309'
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot
assert subprocess.check_output(['nvidia-smi','--query-gpu=uuid','--format=csv,noheader'],text=True).strip()==uuid
assert hashlib.sha256(B.read_bytes()).hexdigest()==SHA
py='/content/calm-py312/bin/python'
stage=R/'v2-staging';stage.mkdir(exist_ok=True)
subprocess.run(['tar','-xzf',str(B),'-C',str(stage)],check=True)
subprocess.run([py,'-B','run_xl80.py','--selftest'],cwd=stage,check=True,stdout=None,stderr=None)
subprocess.run([py,'-B','test_cutoff.py'],cwd=stage,check=True,stdout=None,stderr=None)
status=json.loads((R/'status.json').read_bytes()); old=json.loads((R/'dispatch.json').read_bytes())
if old['bundle']==SHA:
 print('ALREADY_REPLACED',old,status)
else:
 assert status['phase']=='queued_after_P4' and status['supervisor_pid']==old['pid']
 assert (P/'STAGE').read_text().strip() in ('T3','wait_gpu_E2','E2')
 assert not any((R/'receipts').glob('*'))
 p=Path('/proc')/str(old['pid'])
 assert p.readlink() if p.is_symlink() else p.is_dir()
 assert b'supervise.py' in (p/'cmdline').read_bytes() and (p/'cwd').resolve()==R
 children=(p/'task'/str(old['pid'])/'children').read_text().strip()
 assert not children,children
 os.kill(old['pid'],signal.SIGTERM)
 for _ in range(40):
  try: alive=bool((p/'cmdline').read_bytes())
  except FileNotFoundError:alive=False
  if not alive:break
  time.sleep(.1)
 else:raise RuntimeError('waiting supervisor did not exit')
 back=R/'queued-v1-archive';back.mkdir(exist_ok=True)
 for f in ('dispatch.json','status.json','supervisor.log','kernel.py','run_xl80.py','supervise.py'):
  if (R/f).exists():shutil.copy2(R/f,back/f)
 for f in ('kernel.py','run_xl80.py','supervise.py','test_cutoff.py'):shutil.copy2(stage/f,R/f)
 env=dict(os.environ,CUDA_VISIBLE_DEVICES='0',A1_NEW_CARD_UUID=uuid,A1_NEW_CARD_BOOT=boot,
          A2_CALM_SOURCE_CACHE='/content/a2-pinned-calm',HF_HUB_CACHE='/content/hf-cache',
          HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',
          TOKENIZERS_PARALLELISM='false')
 with (R/'supervisor.log').open('ab') as log:
  j=subprocess.Popen(['/usr/bin/python3','-Bu','supervise.py'],cwd=R,env=env,stdout=log,stderr=subprocess.STDOUT,
                     stdin=subprocess.DEVNULL,start_new_session=True)
 data=dict(old,pid=j.pid,bundle=SHA,revision='v2',replaced_queued_pid=old['pid'])
 tmp=R/'dispatch.tmp';tmp.write_text(json.dumps(data));tmp.replace(R/'dispatch.json')
 time.sleep(.7)
 if j.poll() is not None:raise RuntimeError((R/'supervisor.log').read_text()[-1600:])
 print('REPLACED',data,'STATUS',json.loads((R/'status.json').read_text()))
