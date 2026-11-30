"""Evidence I/O for the decision tool; closed studies are read-only inputs."""
import fcntl
import importlib.util
import os
from pathlib import Path


WS=Path(__file__).resolve().parents[1]
REPO=WS.parents[1]
RUN=PORTFOLIO=REPO/"results/local_runs/rank_reversal_decisions_20261129"
DESIGN=RUN/"design"
CAP=RUN/"capacity"
WAVE=RUN/"wave"
OLD=REPO/"results/local_runs/prospective_rank_reversal_20261129"
OLD_SRC=REPO/"experiments/prospective_rank_reversal/src"
FIRST_SRC=REPO/"experiments/benchmark_witness_transfer/src"
LEDGER=WS/"LEDGER.md"
STATE=WS/"STATE.json"


def module(path):
    spec=importlib.util.spec_from_file_location("frozen_"+path.stem,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m


_base=module(FIRST_SRC/"study.py")
now,sha,read,write,relative=_base.now,_base.sha,_base.read,_base.write,_base.relative


def log(title,lines):
    with LEDGER.open("a") as out:
        fcntl.flock(out,fcntl.LOCK_EX)
        out.write("\n## "+now().isoformat()+" · "+title+"\n\n"+"".join("- "+x+"\n" for x in lines))
        out.flush();os.fsync(out.fileno())


def protocol():
    s=read(STATE)
    p=WS/"PREREG_GATES.json"
    if sha(p)!=s["prereg_sha256"] or sha(p)!=sha(DESIGN/"protocol.frozen.json") or sha(p) not in LEDGER.read_text():
        raise ValueError("Unregistered protocol")
    return read(p)


def require_stage(name):
    if os.environ.get("WITNESS_STAGE")!=name:raise PermissionError("Use the budgeted local supervisor")


def finished(name):
    a=list((RUN/"jobs").glob(name+".a*/SEALED.json"))
    if len(a)!=1 or sha(a[0]) not in LEDGER.read_text():raise ValueError("Unsealed job "+name)
    return a[0]


def locked(path):
    d=read(path)
    if sha(path) not in LEDGER.read_text():raise ValueError("Missing lock")
    for f,h in d["files"].items():
        if sha(REPO/f)!=h:raise ValueError("Changed "+f)
    return d
