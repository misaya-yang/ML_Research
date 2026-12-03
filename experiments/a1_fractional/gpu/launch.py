"""Attach ONLY to already dedicated idle A100 session; terminate owned session in launcher finally."""
import argparse, contextlib, hashlib, io, os, re, subprocess, sys, tempfile, zipfile
from pathlib import Path
pkg=Path(__file__).resolve().parent
def run(args,**kwargs):return subprocess.run(args,check=True,**kwargs)
def code(session,tmp,source):
    p=tmp/'cmd.py';p.write_text(source)
    run(['colab','exec','-s',session,'-f',str(p),'--timeout','0'])
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--session',default='a1-fractional-confirm-20261203')
    ap.add_argument('--through',choices=['canary','dev','holdout'],default='holdout')
    ap.add_argument('--release',action='store_true',help='release this explicitly-owned dedicated session when finished')
    a=ap.parse_args()
    if not re.fullmatch(r'a1-fractional-confirm-[A-Za-z0-9_-]+',a.session):sys.exit('Refuse unowned session (particularly a1-math)')
    # A failed status must not accidentally allocate a runtime or stop another one.
    run(['colab','status','-s',a.session])
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);zf=t/'a1-frac-calm.zip'
        with zipfile.ZipFile(zf,'w',zipfile.ZIP_DEFLATED) as z:
            for f in ['fractional_power.py','calibrated_power.py']:z.write(pkg.parent/f,f)
            for f in ['protocol.py','contexts.json','runner.py','analysis.py']:z.write(pkg/f,'gpu/'+f)
        sig=hashlib.sha256(zf.read_bytes()).hexdigest()
        try:
            code(a.session,t,"import subprocess\nprint(subprocess.check_output(['nvidia-smi','--query-gpu=name,uuid','--format=csv,noheader']).decode())\ns=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader']).decode().strip()\nassert not s, 'GPU already has a compute process; refusing co-tenancy'\n")
            # Drive write availability must be established before doing any model work.
            run(['colab','drivemount','-s',a.session,'/content/drive'])
            run(['colab','upload','-s',a.session,str(zf),'a1-frac-calm.zip'])
            code(a.session,t,"""
import os, sys, zipfile, hashlib, subprocess
from pathlib import Path
assert os.path.ismount('/content/drive') and Path('/content/drive/MyDrive').is_dir()
src=next(p for p in [Path('/content/a1-frac-calm.zip'),Path('/a1-frac-calm.zip'),Path('a1-frac-calm.zip')] if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==SIG)
root=Path('/content/a1-frac-confirm')/SIG[:16];root.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(src) as z:z.extractall(root)
py=Path('/content/a1-frac-confirm-env/bin/python')
if not py.exists():subprocess.run([sys.executable,'-m','venv','--system-site-packages',str(py.parent.parent)],check=True)
cmd=[str(py),'-m','pip','install','-q','transformers==4.43.0','tokenizers==0.19.1','huggingface-hub==0.35.3','sentencepiece','accelerate']
subprocess.run(cmd,check=True)
out='/content/drive/MyDrive/ICML_A1_fractional_20261203/CALM_L_confirm_v1'
subprocess.run([str(py),'-u',str(root/'gpu/runner.py'),'--out',out,'--through',THROUGH],check=True)
subprocess.run([str(py),'-u',str(root/'gpu/analysis.py'),out],check=True)
""".replace('SIG',repr(sig)).replace('THROUGH',repr(a.through)))
        finally:
            if a.release:run(['colab','stop','-s',a.session])
