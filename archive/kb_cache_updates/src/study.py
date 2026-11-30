"""Study-local immutable outputs, process receipts and training/test separation."""
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path

WS=Path(__file__).resolve().parents[1]
REPO=WS.parents[1]
RUN=PORTFOLIO=REPO/"results/local_runs/kb_cache_updates_20261129"
DESIGN=RUN/"protocol"
DEV=RUN/"development"
INPUT=RUN/"inputs"
STATE=WS/"STATE.json"
LEDGER=WS/"LEDGER.md"


def now():
    return dt.datetime.now(dt.timezone.utc)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write(path,data,*,immutable=False):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    raw=(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()
    if immutable and path.exists():
        if raw!=path.read_bytes():raise FileExistsError(path)
        return
    tmp=path.with_name(path.name+f".{os.getpid()}.pending")
    with tmp.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
    if immutable:
        try:os.link(tmp,path)
        finally:tmp.unlink()
    else:os.replace(tmp,path)


def relative(path):
    return str(Path(path).resolve().relative_to(REPO))


def log(title,lines):
    with LEDGER.open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        f.write("\n## "+now().isoformat()+" · "+title+"\n\n"+"".join("- "+x+"\n" for x in lines))
        f.flush();os.fsync(f.fileno())


def protocol():
    s=read(STATE);p=WS/"DEVELOPMENT_CONTRACT.json"
    if s["prereg_sha256"]!=sha(p) or sha(p)!=sha(DESIGN/"development_contract.frozen.json") or sha(p) not in LEDGER.read_text():raise ValueError("Unregistered development contract")
    return read(p)


def stage(name):
    if os.environ.get("WITNESS_STAGE")!=name:raise PermissionError("Use the registered supervisor")


def finished(name):
    xs=list((RUN/"jobs").glob(name+".a*/SEALED.json"))
    if len(xs)!=1 or sha(xs[0]) not in LEDGER.read_text():raise ValueError("Missing sealed job "+name)
    return xs[0]
