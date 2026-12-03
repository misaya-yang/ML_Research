"""Package and upload to an already-created, dedicated astar-newcard-* session."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
ROOT_FILES = ("launch_colab.py", "bootstrap.py", "long_run.py", "requirements.txt", "README.md", "PAPER_DECISION.md", "test_long.py")
DIRS = ("calm_quality","decisions","benchmark","core","receipts")
SUFFIXES = {".py",".md",".json",".jsonl",".txt",".yaml",".yml",".csv",".tsv"}

def release_zip(dest):
    files=[ROOT/f for f in ROOT_FILES if (ROOT/f).is_file()]
    for d in DIRS:
        directory=ROOT/d
        if not directory.is_dir():
            raise FileNotFoundError(directory)
        for p in directory.rglob("*"):
            rel=p.relative_to(ROOT)
            if p.is_symlink() or not p.is_file() or p.suffix.lower() not in SUFFIXES:
                continue
            if any(part.startswith(".") or part in {"results","evidence","__pycache__","secrets","logs"} for part in rel.parts):
                continue
            if p.stat().st_size > 4_000_000:
                raise ValueError(f"Only portable assets belong in package: {rel}")
            files.append(p)
    for required in ("calm_quality/run.py","decisions/run.py","PAPER_DECISION.md"):
        if ROOT/required not in files:
            raise FileNotFoundError(required)
    with ZipFile(dest,"w",ZIP_DEFLATED) as z:
        for p in sorted(files):
            z.write(p,p.relative_to(ROOT))
        if z.testzip() is not None:
            raise RuntimeError("bad archive bytes")
    return hashlib.sha256(Path(dest).read_bytes()).hexdigest(), len(files)

def cli(args):
    subprocess.run(["colab",*args],check=True)

def remote(session, tmp, source):
    p=tmp/"remote.py"
    p.write_text(source)
    cli(["exec","-s",session,"-f",str(p),"--timeout","0"])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--package", type=Path, help="Only create and verify a ZIP, without contacting Colab")
    p.add_argument("--session")
    p.add_argument("--run-id")
    p.add_argument("--hours", type=float, default=11.75)
    p.add_argument("--through", choices=["canary","dev","holdout"], default="holdout")
    p.add_argument("--lanes", nargs="+", choices=["calm_quality","decisions"], default=["calm_quality","decisions"])
    p.add_argument("--release-on-success", action="store_true")
    p.add_argument("--release-on-terminal", action="store_true", help="Release only when a durable terminal summary was verified, including orderly unfinished stages")
    a=p.parse_args()
    if a.package:
        if a.session or a.release_on_success or a.release_on_terminal:
            p.error("--package is offline and cannot be combined with session operations")
        sig,n=release_zip(a.package)
        print(f"PACKAGE_READY {a.package} files={n} sha256={sig}")
        return
    if not a.session or not re.fullmatch(r"astar-newcard-[a-z0-9][a-z0-9-]{2,45}",a.session):
        p.error("--session must be a dedicated astar-newcard-* name, never a1-math")
    if not a.run_id or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{2,63}",a.run_id):
        p.error("--run-id is required (same when resuming)")
    if not 0<a.hours<=12:
        p.error("--hours must be in (0,12]")
    cli(["status","-s",a.session])
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        archive=tmp/"icml_astar_long.zip"
        sig,n=release_zip(archive)
        remote(a.session,tmp,"""
import subprocess
p=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader'],text=True).strip()
if p: raise RuntimeError('GPU has active compute; no jobs will be stopped or displaced')
print('DEDICATED_GPU_READY', flush=True)
""")
        cli(["drivemount","-s",a.session,"/content/drive"])
        cli(["upload","-s",a.session,str(archive),archive.name])
        out="/content/drive/MyDrive/ICML_ASTAR_Long_20261203/"+a.run_id
        command=["--out",out,"--hours",str(a.hours),"--through",a.through,"--lanes",*a.lanes]
        release_command=[]
        if a.release_on_success or a.release_on_terminal:
            # Verified exit code from remote Python through a one-time sentinel below.
            release_command=["stop","-s",a.session]
        source="""
import os, sys, zipfile, hashlib, subprocess, time, json
from pathlib import Path
name='icml_astar_long.zip'
sha=__HASH__
assert os.path.ismount('/content/drive'), 'Drive is not mounted'
p=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader'],text=True).strip()
assert not p, 'GPU acquired compute after preflight; refusing co-tenancy'
arc=next((x for x in (Path('/content')/name,Path('/')/name,Path(name))
          if x.is_file() and hashlib.sha256(x.read_bytes()).hexdigest()==sha),None)
assert arc is not None, 'Uploaded archive absent or SHA-256 mismatch'
root=Path('/content/icml_astar_long')/sha[:16]
root.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(arc) as z:
 assert z.testzip() is None
 assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in z.namelist())
 z.extractall(root)
started=time.time()
argv=__COMMAND__
ret=subprocess.run([sys.executable,'-u',str(root/'bootstrap.py'),*argv]).returncode
markers=[f for f in Path(argv[1]).glob('*/queue_summary.json')
         if json.loads(f.read_text()).get('time',0)>=started]
if len(markers)==1:
 print('ASTAR_NEW_CARD_QUEUE_TERMINAL_'+sha[:16],flush=True)
if ret==0 and len(markers)==1:
 print('ASTAR_NEW_CARD_QUEUE_OK_'+sha[:16],flush=True)
else:
 raise RuntimeError('Requested work did not complete or terminal summary missing; inspect Drive')

""".replace("__HASH__",repr(sig)).replace("__COMMAND__",repr(command))
        print(f"PACKAGE_UPLOADED files={n} sha256={sig}",flush=True)
        worker=tmp/"remote.py"
        worker.write_text(source)
        proc=subprocess.Popen(["colab","exec","-s",a.session,"-f",str(worker),"--timeout","0"],
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        token="ASTAR_NEW_CARD_QUEUE_OK_"+sig[:16]
        success=False
        terminal=False
        try:
            for line in proc.stdout:
                print(line,end="",flush=True)
                success |= line.strip()==token
                terminal |= line.strip()=="ASTAR_NEW_CARD_QUEUE_TERMINAL_"+sig[:16]
        finally:
            proc.stdout.close()
        rc=proc.wait()
        if release_command and ((rc==0 and success) or (terminal and a.release_on_terminal)):
            cli(release_command)
        if rc or not success:
            raise RuntimeError("Queue did not complete all requested stages; inspect the durable records")

if __name__=="__main__":
    main()
