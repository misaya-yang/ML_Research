"""Start or resume one A1 stage on an existing Colab assignment, with a workstation checkpoint mirror."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import uuid
import zipfile


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ORIGINAL=ROOT/"results/local_runs/a1-colab-prep-20261202/a1-colab.zip"
ORIGINAL_SHA="72b4f15325381d22e23d5d3096e58f2aa1f7dae12da90554825c7985431fb797"
STORE=ROOT/"results/local_runs/a1-colab-ready-goal-20261202"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(out):
    if digest(ORIGINAL.read_bytes())!=ORIGINAL_SHA:raise ValueError("Original public bundle hash mismatch")
    with zipfile.ZipFile(ORIGINAL) as old:
        members={n:old.read(n) for n in old.namelist()}
    # The first real A100 smoke showed that vLLM's Mistral tokenizer needs its
    # Hugging Face extra. These versions reached EngineCore initialization.
    members["requirements.txt"] += b"mistral-common[hf-hub]==1.9.0\nhuggingface-hub==0.36.2\n"
    members["ready_worker.py"]=(HERE/"ready_worker.py").read_bytes()
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        file=Path(tmp)/"payload.zip"
        with zipfile.ZipFile(file,"w") as archive:
            for n,data in members.items():
                info=zipfile.ZipInfo(n,date_time=(2026,12,2,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
                archive.writestr(info,data)
        data=file.read_bytes();sha=digest(data);dest=out/("a1-"+sha+".zip")
        if not dest.exists():
            try:
                with dest.open("xb") as f:f.write(data)
            except FileExistsError:pass
        if digest(dest.read_bytes())!=sha:raise ValueError("Local public bundle collision")
    return dest,sha,members


def sample_signature(parts,cfg,stage):
    small=stage=="smoke"
    identity={"model":cfg["model"],"revision":cfg["model_revision"],
              "samples":cfg["smoke_samples" if small else "samples"],"max_tokens":cfg["smoke_max_tokens" if small else "max_tokens"],
              "panel":digest(parts["panel.json"]),"questions":digest(parts["questions.json"]),
              "runner":digest(parts["pool.py"]),"vllm":cfg["vllm"],"transformers":cfg["transformers"]}
    return digest(json.dumps(identity,sort_keys=True).encode())


def inspect_chunk(data,pid,start,size,signature):
    rows=[json.loads(line) for line in data.splitlines()]
    if [(r["pid"],r["sample_idx"],r["run_signature"]) for r in rows]!=[(pid,i,signature) for i in range(start,start+size)]:
        raise ValueError("Received chunk does not match the requested problem, samples or settings.")
    if any(not isinstance(r["raw_output"],str) or r["finish_reason"] not in ("stop","length") or r["n_tokens"]<0 for r in rows):
        raise ValueError("Invalid raw completion.")


def existing(directory):
    candidates=list(directory.glob("*.json"))
    if not candidates:return None
    sums={digest(p.read_bytes()) for p in candidates}
    if len(sums)!=1 or any(p.stem not in sums for p in candidates):raise ValueError(f"Conflicting or corrupted local chunks in {directory}")
    return candidates[0]


def save(directory,data):
    directory.mkdir(parents=True,exist_ok=True)
    sha=digest(data);path=directory/(sha+".json")
    with tempfile.NamedTemporaryFile(dir=directory,delete=False) as f:
        tmp=Path(f.name);f.write(data);f.flush()
        import os
        os.fsync(f.fileno())
    try:
        try:os.link(tmp,path)
        except FileExistsError:pass
    finally:tmp.unlink(missing_ok=True)
    if existing(directory)!=path:raise ValueError("Mirror publication failed.")


def export_file(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as f:f.write(data)


def current_session(name):
    """Only ask the installed Colab client for existing assignments. No login or VM creation."""
    client=shutil.which("colab")
    if not client:raise SystemExit("Install the official google-colab-cli first.")
    python=Path(client).resolve().parent/"python"
    probe="""
import contextlib,io,json,sys
from colab_cli import auth
from colab_cli.common import state
def no_interaction(*args,**kwargs):raise RuntimeError("OAuth login required")
auth._run_remote_flow=no_interaction
try:
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        assignments=state.client.list_assignments()
        local=state.store.list()
    matched=[{"name":s.name,"hardware":a.accelerator.value,"variant":a.variant.name,"locally_running":bool(s.running)}
             for a in assignments for s in local.values() if s.name==sys.argv[1] and s.endpoint==a.endpoint]
    result={"authenticated":True,"account_assignment_count":len(assignments),"matched":matched}
except Exception as e:
    result={"authenticated":False,"matched":[],"error":type(e).__name__,"requires_login":str(e)=="OAuth login required"}
print(json.dumps(result))
"""
    proc=subprocess.run([str(python),"-B","-c",probe,name],capture_output=True,text=True,timeout=60)
    if proc.returncode:raise SystemExit("The installed Colab client could not read assignment status.")
    return json.loads(proc.stdout)


REMOTE="""
import hashlib,io,json,os,platform,shutil,subprocess,sys,urllib.request,zipfile
from pathlib import Path
nonce=job['nonce']
def logged(cmd,**kwargs):
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',**kwargs) as child:
        for line in child.stdout:print(line,end='',flush=True)
        code=child.wait()
    if code:raise RuntimeError(f'{Path(cmd[0]).name} exited {code}')
name='a1-'+sha+'.zip'
archive=next((p for p in (Path('/content')/name,Path('/')/name,Path.cwd()/name) if p.is_file()),None)
if archive is None or hashlib.sha256(archive.read_bytes()).hexdigest()!=sha:raise RuntimeError('Public bundle is absent or its SHA differs')
if platform.machine() not in ('x86_64','amd64'):raise RuntimeError('The pinned vLLM Linux wheel needs x86_64')
tools=Path('/content/a1-ready-tools');tools.mkdir(exist_ok=True)
uv=shutil.which('uv')
if not uv:
    uv=tools/'uv-0.9.27'
    if not uv.is_file():
        url='https://files.pythonhosted.org/packages/15/19/b35928e55307beb69b60b88446df3cb8d7ff3ba0993fc2214a43266c17d1/uv-0.9.27-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl'
        wheel=urllib.request.urlopen(url,timeout=90).read()
        if hashlib.sha256(wheel).hexdigest()!='79939f7e92d707fb84933509df747d1b88b00d94ebe41f3a1e30916cc33c7307':raise RuntimeError('uv wheel SHA mismatch')
        with zipfile.ZipFile(io.BytesIO(wheel)) as z:
            entry=next(n for n in z.namelist() if n.endswith('.data/scripts/uv'))
            tmp=tools/('uv-'+nonce+'.part');tmp.write_bytes(z.read(entry));tmp.chmod(0o755);tmp.replace(uv)
work=Path('/content')/('a1-work-'+sha[:16]);work.mkdir(exist_ok=True)
with zipfile.ZipFile(archive) as z:z.extractall(work)
logged(['nvidia-smi','--query-gpu=name,memory.total,memory.free,driver_version','--format=csv,noheader'])
envdir=Path('/content/a1-ready-vllm012')
check="import importlib.metadata as m; import sys; sys.exit(0 if all(m.version(k)==v for k,v in {'vllm':'0.12.0','transformers':'4.57.3','mistral-common':'1.9.0','huggingface-hub':'0.36.2'}.items()) else 1)"
compatible=next((p for p in (envdir/'bin/python',Path('/content/a1-vllm-012-local/bin/python'),Path('/content/a1-vllm-012/bin/python'))
                 if p.exists() and subprocess.run([str(p),'-c',check],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0),None)
py=compatible or (envdir/'bin/python')
if not compatible and not py.exists():
    interpreter=sys.executable if (3,10)<=sys.version_info[:2]<(3,14) else '3.12'
    logged([str(uv),'venv','--python',interpreter,'--allow-existing',str(envdir)])
req=work/'requirements.txt'
if not compatible:
    logged([str(uv),'pip','install','--python',str(py),'-r',str(req)])
    subprocess.run([str(py),'-c',check],check=True)
probe="import torch; f,t=torch.cuda.mem_get_info(); print(torch.cuda.get_device_name(), torch.cuda.get_device_capability(), f, t); assert torch.cuda.is_bf16_supported() and f>=.90*t and .90*t>14496047104, 'BF16 memory check failed'; x=torch.ones((16,16),device='cuda',dtype=torch.bfloat16); assert (x@x)[0,0].item()==16"
logged([str(py),'-c',probe])
job['public_dir']=str(archive.parent)
jobfile=work/('job-'+nonce+'.json');jobfile.write_text(json.dumps(job))
logged([str(py),'-u',str(work/'ready_worker.py'),str(jobfile)],env=dict(os.environ,HF_HUB_DISABLE_IMPLICIT_TOKEN='1'))
"""


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage",choices=["status","smoke","pilot","development","reserve","live-smoke","live-pilot"])
    ap.add_argument("--session",default="a1-math");ap.add_argument("--output",type=Path)
    ap.add_argument("--import-raw",type=Path,help="Validate and mirror an already downloaded complete pool range; local only")
    ap.add_argument("--mirror",type=Path,default=STORE/"mirror")
    ap.add_argument("--shard",type=int,default=0);ap.add_argument("--count",type=int,default=1)
    ap.add_argument("--width",type=int,choices=(1,4,8),default=4,help="Physical concurrent proposals in each live timing batch")
    ap.add_argument("--dry-run",action="store_true")
    a=ap.parse_args()
    if a.stage=="status":
        print(json.dumps(current_session(a.session)));return
    if a.output is None:
        extra=f"-w{a.width}.json" if a.stage.startswith("live-") else ".raw.jsonl"
        a.output=STORE/"runs"/f"{a.stage}-s{a.shard}-n{a.count}{extra}"
    if a.output.exists():ap.error("Use a new output path.")
    bundle,sha,parts=prepare(STORE);cfg=json.loads(parts["panel.json"]);live=a.stage.startswith("live-")
    allids=cfg["pilot"][:1 if a.stage=="live-smoke" else 3] if live else cfg[a.stage]
    if not 0<=a.shard<a.shard+a.count<=(len(allids)+3)//4:ap.error("Shard range outside the fixed stage")
    ids=allids[a.shard*4:(a.shard+a.count)*4];n=cfg["smoke_samples" if a.stage=="smoke" else "samples"]
    signature=sample_signature(parts,cfg,a.stage);nonce=uuid.uuid4().hex
    paths={};known={}
    if not live:
        for i,pid in enumerate(ids):
            for start in range(0,n,8):
                key=f"{i}-{start}"; directory=a.mirror/signature/digest(pid.encode())/str(start)
                paths[key]=directory;old=existing(directory)
                if old:
                    inspect_chunk(old.read_bytes(),pid,start,min(8,n-start),signature)
                    known[key]=old.stem
    job=dict(stage=a.stage,ids=ids,width=a.width,nonce=nonce,mirrored=known)
    code="job="+repr(job)+"\nsha="+repr(sha)+"\n"+REMOTE
    compile(code,"<colab-exec>","exec")
    print(json.dumps(dict(session=a.session,stage=a.stage,problems=len(ids),bundle=str(bundle),mirror=str(a.mirror),
                          local_chunks=len(known),expected_chunks=len(paths),timing_width=a.width if live else None)),flush=True)
    if a.dry_run:return
    if a.import_raw:
        if live:ap.error("--import-raw accepts pool output only")
        raw=a.import_raw.read_bytes();groups={}
        for line in raw.splitlines():
            r=json.loads(line); k=(r["pid"],r["sample_idx"])
            if k in groups:raise ValueError("Duplicate sample index in downloaded source")
            groups[k]=r
        if set(groups)!={(pid,i) for pid in ids for i in range(n)}:raise ValueError("Downloaded source is incomplete or contains different IDs.")
        validated={}
        for key in paths:
            i,start=map(int,key.split("-"));pid=ids[i];size=min(8,n-start)
            data="".join(json.dumps(groups[pid,j],sort_keys=True,ensure_ascii=False)+"\n" for j in range(start,start+size)).encode()
            inspect_chunk(data,pid,start,size,signature);validated[key]=data
            if key in known and digest(data)!=known[key]:raise ValueError("Local import conflicts with a verified chunk.")
        for key,data in validated.items():save(paths[key],data);known[key]=digest(data)
        print("Imported verified source SHA-256",digest(raw),flush=True)
    needs_gpu=live or len(known)<len(paths)
    done=False;live_path=None
    if needs_gpu:
        status=current_session(a.session)
        if not status["authenticated"]:
            if status.get("requires_login"):raise SystemExit("Complete Google OAuth in your own terminal with colab sessions.")
            raise SystemExit("Colab assignment lookup failed: "+status.get("error","unknown"))
        if len(status["matched"])!=1 or status["matched"][0]["variant"]!="GPU":
            raise SystemExit(f"No unique existing GPU named {a.session}.")
        if status["matched"][0]["locally_running"]:
            raise SystemExit(f"The Colab CLI marks {a.session} busy. A second job was not submitted.")
        subprocess.run(["colab","upload","-s",a.session,str(bundle),bundle.name],check=True)
        with tempfile.TemporaryDirectory() as tmp:
            program=Path(tmp)/"run.py";program.write_text(code)
            cmd=["colab","exec","-s",a.session,"--timeout","0","-f",str(program)]
            with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace") as child:
                for line in child.stdout:
                    command=re.search(rf"A1X {nonce} (chunk|trial|result) ([\w-]+) ([0-9a-f]{{64}})",line)
                    if not command:
                        if f"A1DONE {nonce}" in line:done=True
                        print(line,end="",flush=True)
                        continue
                    kind,key,h=command.groups();local=Path(tmp)/(h+".json")
                    subprocess.run(["colab","download","-s",a.session,f"a1-{nonce}-{h}.bin",str(local)],check=True,stdout=subprocess.DEVNULL)
                    data=local.read_bytes()
                    if digest(data)!=h:raise ValueError("Downloaded artifact checksum mismatch")
                    if kind=="chunk":
                        i,start=map(int,key.split("-"))
                        inspect_chunk(data,ids[i],start,min(8,n-start),signature)
                        save(paths[key],data)
                    else:
                        loc=a.mirror/"timing"/nonce/key;save(loc,data)
                        if kind=="result":live_path=existing(loc)
                    print(f"Mirrored {kind} {key} {h}",flush=True)
                status=child.wait()
            if status or not done:raise SystemExit(f"Remote job did not signal completion; CLI exit {status}. Verified local chunks are resumable.")
    if live:
        if not live_path:raise ValueError("Complete live timing receipt missing")
        data=live_path.read_bytes();r=json.loads(data)
        if r["ids"]!=ids or r["width"]!=a.width or len(r["records"])!=3*r["replicates"]*len(ids):raise ValueError("Incomplete live timing receipt")
    else:
        completed=[existing(d) for d in paths.values()]
        if not all(completed):raise ValueError("Incomplete local mirror; resume the same command.")
        data=b"".join(p.read_bytes() for p in completed)
    export_file(a.output,data);print("Verified output SHA-256",digest(data),flush=True)


if __name__=="__main__":main()
