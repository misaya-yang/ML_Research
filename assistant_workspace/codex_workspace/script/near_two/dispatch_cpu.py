from pathlib import Path
import hashlib,json,os,subprocess,time
p=Path('/content')
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
assert boot=='a5923f7b-3fa1-4a96-bb71-59baef11c581'
r=p/'paper-cpu-near-two-20261205';r.mkdir(exist_ok=True)
a=p/'paper-cpu-crossover.tgz'
h=hashlib.sha256(a.read_bytes()).hexdigest()
assert h=='afde21fa730996ce2ea20afae64eb67233e6e9e75b9941980f1cbe8a6abb1a96'
lease=r/'dispatch.json'
if lease.exists():print('CPU_EXISTING',lease.read_text())
else:
 subprocess.run(['tar','-xzf',str(a),'-C',str(r)],check=True)
 n=len(os.sched_getaffinity(0));load=os.getloadavg()[0]
 # Leave eight logical CPUs for model decoding, runtime, and I/O.
 workers=max(1,min(36,n-8,int(n-max(8,load)),n))
 pcode=['nice','-n','10','/usr/bin/python3','-Bu','cpu_crossover.py','--workers',str(workers),'--out',str(r/'receipts')]
 with (r/'cpu.log').open('ab') as log:
  j=subprocess.Popen(pcode,cwd=r,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                     start_new_session=True,env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1'))
 item=dict(pid=j.pid,boot=boot,assigned_workers=workers,logical_cores=n,prior_load=load,bundle=h,started_utc=time.strftime('%FT%TZ',time.gmtime()))
 tmp=lease.with_suffix('.tmp');tmp.write_text(json.dumps(item));tmp.replace(lease)
 print('CPU_DISPATCH',item)
