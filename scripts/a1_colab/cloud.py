"""Submit one requested range to an existing Colab session and download its validated raw rows."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import uuid
import zipfile
from prepare import runtime_sources


HERE=Path(__file__).resolve().parent

# Colab exec sets the working directory to /content. The Contents API may use
# / or /content as its root, so write the export next to the uploaded archive.
REMOTE = """
import hashlib, json, os, shutil, subprocess, sys, zipfile
from pathlib import Path
remote_name, digest, stage, shard, count, export = options
archive=next(p for p in (Path('/content')/remote_name,Path('/')/remote_name) if p.is_file())
assert hashlib.sha256(archive.read_bytes()).hexdigest()==digest
work=Path('/content')/('a1-worker-'+digest[:16])
with zipfile.ZipFile(archive) as z: z.extractall(work)
drive=Path('/content/drive/MyDrive')
if not drive.is_dir(): raise RuntimeError('Mount Google Drive for this session before sampling.')
subprocess.run(['nvidia-smi','-L'],check=True)
env=Path('/content/a1-vllm-012')
if not (env/'bin/python').exists():
    if (3,10)<=sys.version_info[:2]<(3,14):
        subprocess.run([sys.executable,'-m','venv',str(env)],check=True)
    else:
        subprocess.run(['uv','venv','--seed','--python','3.12',str(env)],check=True)
py=str(env/'bin/python')
subprocess.run([py,'-m','pip','install','--disable-pip-version-check','-r',str(work/'requirements.txt')],check=True)
probe="import torch; f,t=torch.cuda.mem_get_info(); print('free/total bytes',f,t); assert torch.cuda.is_bf16_supported() and f >= .9*t and .9*t > 14496047104, 'insufficient BF16 model memory for the requested allocation'"
subprocess.run([py,'-c',probe],check=True)
environment=dict(os.environ,HF_HUB_DISABLE_IMPLICIT_TOKEN='1')
common=['--stage',stage,'--shard',str(shard),'--count',str(count),'--store',str(drive/'a1-colab-mistral-v1')]
if stage.startswith('live-'):
    subprocess.run([py,str(work/'live.py'),stage,str(drive/'a1-colab-mistral-v1'),str(archive.parent/export)],
                   env=environment,check=True)
else:
    for action, extra in [('run',[]),('collect',['--output',str(archive.parent/export)])]:
        subprocess.run([py,str(work/'pool.py'),action,*common,*extra],env=environment,check=True)
"""


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage",choices=("smoke","pilot","development","reserve","live-smoke","live-pilot"))
    ap.add_argument("--session",required=True);ap.add_argument("--bundle",required=True,type=Path)
    ap.add_argument("--output",required=True,type=Path);ap.add_argument("--shard",default=0,type=int)
    ap.add_argument("--count",default=1,type=int);ap.add_argument("--dry-run",action="store_true")
    a=ap.parse_args()
    if a.output.exists():ap.error("Use a new output path.")
    with zipfile.ZipFile(a.bundle) as z:
        sources=runtime_sources()
        if sorted(z.namelist())!=sorted([*sources,"panel.json","questions.json"]):ap.error("Unexpected bundle members.")
        for entry,data in sources.items():
            if z.read(entry)!=data:ap.error(f"Bundle {entry} differs from current source.")
        if hashlib.sha256(z.read("questions.json")).hexdigest()!="6703558246f6488b5ec3daff297a289260e710bf05bc2a90ebe7d28a0d7ee16f":
            ap.error("Public question bytes do not match the verified source.")
        panel=json.loads(z.read("panel.json")); questions=json.loads(z.read("questions.json"))
        local=json.loads((HERE/"panel.json").read_text())
        expected={k:v for k,v in local.items() if not k.startswith("previous_") and k!="source_files"}
        if panel!=expected or set(questions)!=set(panel["development"]+panel["reserve"]):ap.error("Bundle panel mismatch.")
        if any(not isinstance(t,str) for t in questions.values()):ap.error("Invalid public questions.")
    live=a.stage.startswith("live-")
    pids=panel["pilot"][:1 if a.stage=="live-smoke" else 3] if live else panel[a.stage]
    total=(len(pids)+3)//4
    if not 0<=a.shard<a.shard+a.count<=total:ap.error(f"{a.stage} has {total} shards.")
    selected=pids[4*a.shard:4*(a.shard+a.count)]
    n=panel["smoke_samples"] if a.stage=="smoke" else panel["samples"]
    digest=hashlib.sha256(a.bundle.read_bytes()).hexdigest()
    remote=f"a1-{digest[:16]}.zip"; export="a1-"+uuid.uuid4().hex+".jsonl"
    code="options = "+repr((remote,digest,a.stage,a.shard,a.count,export))+"\n"+REMOTE
    compile(code,"<colab-exec>","exec")
    workload={"max_raw_generations_including_warmups":37 if a.stage=="live-smoke" else 867} if live else {"rows":n*len(selected)}
    print(json.dumps({"session":a.session,"bundle_sha256":digest,"stage":a.stage,"ids":selected,**workload}),flush=True)
    if a.dry_run:return
    subprocess.run(["colab","upload","-s",a.session,str(a.bundle),remote],check=True)
    subprocess.run(["colab","exec","-s",a.session,"--timeout","0"],input=code,text=True,check=True)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
        dest=Path(tmp)/"raw.jsonl"
        subprocess.run(["colab","download","-s",a.session,export,str(dest)],check=True)
        data=dest.read_bytes()
        if live:
            receipt=json.loads(data)
            if receipt["ids"]!=selected or len(receipt["records"])!=3*len(selected)*receipt["replicates"]:
                raise ValueError("Incomplete live timing receipt")
        else:
            rows=[json.loads(l) for l in data.splitlines()]
            keys={(r["pid"],r["sample_idx"]) for r in rows}
            if len(rows)!=len(keys) or keys!={(pid,i) for pid in selected for i in range(n)}:
                raise ValueError("Downloaded output does not match the requested ID/sample panel.")
        with a.output.open("xb") as f:f.write(data)
    print("download_sha256",hashlib.sha256(data).hexdigest())


if __name__=="__main__":main()
