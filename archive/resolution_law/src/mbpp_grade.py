"""Score terminal code with the recorded macOS MBPP sandbox and public task contract."""
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from bank_common import guard
import mbpp_worker


@lru_cache(maxsize=1)
def grader_hash():
    h=hashlib.sha256()
    for p in (Path(__file__),Path(mbpp_worker.__file__)):h.update(p.read_bytes())
    return h.hexdigest()


@lru_cache(maxsize=1)
def prepare():
    scratch=guard.RUNS/"analysis/bootstrap/mbpp_tmp"
    scratch.mkdir(parents=True,exist_ok=True)
    tempfile.tempdir=str(scratch)
    # Resolve the real interpreter before sandbox-exec. The system's /usr/bin
    # dispatch shim requires a second executable outside the worker's allowlist.
    os.environ["MBPP_PYTHON"]=str((Path.home()/"miniconda3/bin/python3").resolve())
    result=mbpp_worker.smoke_test()
    if not result["ok"]:raise RuntimeError("MBPP sandbox smoke failed: "+json.dumps(result))


@lru_cache(maxsize=2048)
def checked(code,setup,tests):
    prepare()
    if not code:return []
    result=mbpp_worker.check(code,setup,tests)
    if any(r["status"]=="infra_error" for r in result):
        raise RuntimeError("MBPP evaluator infrastructure failure: "+json.dumps(result))
    return [r["status"] for r in result]


def grade(text,problem):
    fence=re.search(r"\x60{3}(?:python|py)?[ \t]*\n(.*?)(?:\x60{3}|\Z)",text,flags=re.S|re.I)
    code=(fence.group(1) if fence else text).strip()
    tests=tuple(problem["test_list"])+tuple(problem.get("challenge_test_list") or [])
    if not tests:raise ValueError("Missing MBPP assertions")
    outcomes=checked(code,problem["test_setup_code"],tests)
    return bool(code),bool(outcomes) and all(s=="pass" for s in outcomes),outcomes
