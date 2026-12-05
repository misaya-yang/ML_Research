from pathlib import Path
import hashlib,json,os,shutil,subprocess
from datetime import datetime,timezone
p=Path('/content')
dev=p/'m128-fidelity-dev-778138f2'
out=p/'m128-fidelity-holdout-778138f2'
uuid='GPU-778138f2-a081-b357-e466-003c5496cab7';boot='a5923f7b-3fa1-4a96-bb71-59baef11c581'
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot
assert subprocess.check_output(['nvidia-smi','--query-gpu=uuid','--format=csv,noheader'],text=True).strip()==uuid
if (out/'dispatch.json').exists():
 print((out/'dispatch.json').read_text())
else:
 assert json.loads((dev/'status.json').read_bytes())['phase']=='finished'
 refs=dev/'receipts/m128-native-dev'; s=refs/'complete.json'
 assert digest(s)=='a875954b2ce0bf58a79a84c9e6400e8f05bfc3e9d54fa6fabcd47cf285c9a68d'
 se=json.loads(s.read_bytes())
 assert digest(refs/'protocol.json')==se['protocol'] and len(se['receipt_shas'])==12
 assert all(Path(k).name==k and digest(refs/k)==v for k,v in se['receipt_shas'].items())
 source=p/'native_m128_holdout.py'
 assert digest(source)=='6fef3b1070a8573feb4cb010d9b1718a0808c7c4da128c5a03ea37e6ac7531af'
 out.mkdir()
 for name in ['repo','inputs','patch_wall.py','p4_native_runtime.py']:
  f=dev/name
  if f.is_dir():shutil.copytree(f,out/name)
  else:shutil.copyfile(f,out/name)
 shutil.copyfile(source,out/source.name)
 env=dict(os.environ,CUDA_VISIBLE_DEVICES="0",A1_NEW_CARD_UUID=uuid,A1_NEW_CARD_BOOT=boot,A2_CALM_SOURCE_CACHE='/content/a2-pinned-calm',
          HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
 py='/content/a1-calm-auto-df4936c8c18617f6/calm-py312/bin/python'
 with (out/'holdout.log').open('xb') as log:
  job=subprocess.Popen([py,'-Bu',source.name],env=env,cwd=out,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True)
 data=dict(pid=job.pid,code_sha=digest(source),dev_sha=digest(s),root=str(out),utc=datetime.now(timezone.utc).isoformat())
 (out/'dispatch.json').write_text(json.dumps(data));print(json.dumps(data))
