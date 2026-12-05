from pathlib import Path
import hashlib,json,os,subprocess,time,sys
p=Path('/content')
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
assert boot=='a5923f7b-3fa1-4a96-bb71-59baef11c581'
r=p/'paper-cpu-known-tail-20261205';r.mkdir(exist_ok=True)
a=p/'paper-cpu-joint-tail.tgz'
h=hashlib.sha256(a.read_bytes()).hexdigest()
assert h=='6bfc686a54e33660e0c48e02c54dd88294b5cdab69a9ac70cc4df5d0cd3dfe7d'
lease=r/'dispatch.json'
if lease.exists():print('CPU_EXISTING',lease.read_text())
else:
 subprocess.run(['tar','-xzf',str(a),'-C',str(r)],check=True)
 for py in (sys.executable,'/usr/local/bin/python','/usr/bin/python3','/content/a1-calm-auto-df4936c8c18617f6/calm-py312/bin/python'):
  if Path(py).is_file() and subprocess.run([py,'-c','import scipy,numpy'],capture_output=True).returncode==0:
   break
 else:raise RuntimeError('No existing NumPy + SciPy environment')
 env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
 chk=subprocess.run([py,'-B','-m','unittest','-q','test_joint_tail.py'],cwd=r,env=env,capture_output=True,text=True)
 assert chk.returncode==0,chk.stderr
 n=len(os.sched_getaffinity(0));load=os.getloadavg()[0]
 workers=max(1,min(36,n-8,int(n-max(8,load)),n))
 pcode=['nice','-n','10',py,'-Bu','joint_tail.py','--workers',str(workers),'--reps','32768','--seed','725119','--out',str(r/'complete.json')]
 with (r/'cpu.log').open('ab') as log:
  j=subprocess.Popen(pcode,cwd=r,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True,env=env)
 item=dict(pid=j.pid,boot=boot,assigned_workers=workers,logical_cores=n,prior_load=load,bundle=h,
           reps=32768,started_utc=time.strftime('%FT%TZ',time.gmtime()))
 tmp=lease.with_suffix('.tmp');tmp.write_text(json.dumps(item));tmp.replace(lease)
 print('CPU_TAIL_DISPATCH',item)
