"""Import-only guards every analysis script in the resolution-law run must call (stdlib only).

    import sys; sys.path.insert(0, "experiments/resolution_law/tools"); import rl_guard as G
    rows = G.load_sealed_rows("L1_bank_dev_v1")          # refuses unsealed / hash-mismatched / row-count-mismatched runs
    G.require_prediction_freeze()                       # call before reading ANY test-split outcome
    G.assert_split(rows, "dev")                          # every row belongs to the declared split

Each guard raises GuardError with a message saying exactly what is missing; do not catch it to continue.
"""
import hashlib, json, os
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
WS = REPO / "experiments" / "resolution_law"
RUNS = REPO / "results" / "local_runs" / "resolution_law_20261128"
if os.environ.get("RL_RUNS_ROOT"):  # self-test only
    assert "selftest" in os.environ["RL_RUNS_ROOT"], "RL_RUNS_ROOT override is for self-tests only"
    RUNS = Path(os.environ["RL_RUNS_ROOT"])
FREEZE = RUNS / "analysis" / "predictions" / "predictions_frozen.json"
LEDGER = WS / "LEDGER.md"


class GuardError(RuntimeError):
    pass


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_dir(run_id):
    return RUNS / "runs" / run_id


def require_sealed(run_id):
    d = run_dir(run_id)
    seal_path = d / "SEALED"
    if not seal_path.exists():
        state = "FAILED" if (d / "FAILED").exists() else ("RUNNING/ABSENT")
        raise GuardError(f"{run_id}: not SEALED ({state}); analyze only sealed runs, or label output PARTIAL explicitly")
    seal = json.loads(seal_path.read_text())
    job = json.loads((d / "job.json").read_text())
    rows_path = Path(job["rows_file"])
    if seal.get("rows_sha256") and sha256_file(rows_path) != seal["rows_sha256"]:
        raise GuardError(f"{run_id}: rows file changed after sealing (hash mismatch) -- sealed evidence must never be edited")
    return seal, job, rows_path


def load_sealed_rows(run_id):
    seal, job, rows_path = require_sealed(run_id)
    rows = [json.loads(l) for l in open(rows_path) if l.strip()]
    if len(rows) != seal["rows"]:
        raise GuardError(f"{run_id}: row count {len(rows)} != sealed {seal['rows']}")
    return rows


def require_prediction_freeze():
    """Test-split outcomes may only be read after predictions are frozen AND their hash is in LEDGER.md."""
    if not FREEZE.exists():
        raise GuardError("predictions_frozen.json missing: freeze dev-based predictions before touching test outcomes")
    digest = sha256_file(FREEZE)
    if not LEDGER.exists() or digest not in LEDGER.read_text():
        raise GuardError(f"freeze hash {digest} not recorded in LEDGER.md; record it (ledger entry) before test analysis")
    return digest


def assert_split(rows, split, key="split"):
    bad = [r.get("problem_id", "?") for r in rows if r.get(key) != split]
    if bad:
        raise GuardError(f"{len(bad)} rows not in split {split!r}, e.g. {bad[:3]}")


def assert_min(name, value, minimum):
    """Anti-shrink check: pre-registered minimum sample sizes (see PREREG_GATES.json 'minimums')."""
    if value < minimum:
        raise GuardError(f"{name}={value} below pre-registered minimum {minimum}; this run cannot feed a gate")


def prereg():
    return json.loads((WS / "PREREG_GATES.json").read_text())
