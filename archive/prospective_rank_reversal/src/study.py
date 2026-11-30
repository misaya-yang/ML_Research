"""Local paths, frozen evidence handling, and logging for the external leaderboard."""
import datetime as dt
import fcntl
import importlib.util
import os
from pathlib import Path

WS = Path(__file__).resolve().parents[1]
REPO = WS.parents[1]
PORTFOLIO = RUN = REPO / "results/local_runs/prospective_rank_reversal_20261129"
DESIGN = RUN / "design"
INPUT = RUN / "input"
DISC = RUN / "discovery"
EVAL = RUN / "evaluation"
STATE = WS / "STATE.json"
LEDGER = WS / "LEDGER.md"
OLD = REPO/"results/local_runs/independent_directions_20261128/witness_transfer"
PREVIOUS = REPO/"experiments/benchmark_witness_transfer/src"


def library(name):
    spec = importlib.util.spec_from_file_location("witness_original_" + name, PREVIOUS/(name+".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_common = library("study")
now, sha, read, write, relative = _common.now, _common.sha, _common.read, _common.write, _common.relative


def log(title, lines):
    with LEDGER.open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write("\n## " + now().isoformat() + " · " + title + "\n\n")
        f.write("".join("- " + line + "\n" for line in lines))
        f.flush()
        os.fsync(f.fileno())


def protocol():
    s=read(STATE)
    path=WS/("PREREG_GATES.json" if s.get("study_frozen") else "SCOPE.json")
    if sha(path)!=s["prereg_sha256"] or sha(path) not in LEDGER.read_text():
        raise ValueError("Study protocol differs from its ledger entry")
    return read(path)


def job_receipt(stage):
    hits=list((RUN/"jobs").glob(stage+".a*/SEALED.json"))
    if len(hits)!=1 or sha(hits[0]) not in LEDGER.read_text():
        raise ValueError("Missing sealed job " + stage)
    return hits[0]


def stage(name):
    if os.environ.get("WITNESS_STAGE")!=name:
        raise PermissionError("Use the registered local supervisor: "+name)


def bind(path):
    if not path.is_file() or sha(path) not in LEDGER.read_text():
        raise ValueError(f"Unsigned input {relative(path)}")
    return read(path)
