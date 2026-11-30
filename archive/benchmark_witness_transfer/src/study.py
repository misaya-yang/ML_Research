"""Paths, immutable scientific receipts and append-only entries for this study."""
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path


WS = Path(__file__).resolve().parents[1]
REPO = WS.parents[1]
PORTFOLIO = REPO / "results/local_runs/independent_directions_20261128"
RUN = PORTFOLIO / "witness_transfer"
DESIGN = RUN / "design"
ANALYSIS = RUN / "analysis"
RAW = RUN / "raw"
STATE = WS / "STATE.json"
LEDGER = WS / "LEDGER.md"


def now():
    return dt.datetime.now(dt.timezone.utc)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def encode(data):
    return (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def write(path, data, *, immutable=False):
    path = Path(path)
    blob = encode(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    if immutable and path.exists():
        if path.read_bytes() != blob:
            raise FileExistsError(f"Preserving sealed evidence {path}")
        return
    temp = path.with_name(path.name + f".pending.{os.getpid()}")
    with temp.open("xb") as f:
        f.write(blob)
        f.flush()
        os.fsync(f.fileno())
    if immutable:
        try:
            os.link(temp, path)
        finally:
            temp.unlink()
    else:
        os.replace(temp, path)


def relative(path):
    return str(Path(path).relative_to(REPO))


def log(title, lines):
    with LEDGER.open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write("\n## " + now().isoformat() + " · " + title + "\n\n")
        f.write("".join("- " + line + "\n" for line in lines))
        f.flush()
        os.fsync(f.fileno())


def protocol():
    path = WS / "PREREG_GATES.json"
    digest = sha(path)
    if (digest != read(DESIGN / "prereg_frozen.json")["prereg_sha256"]
            or digest != sha(DESIGN / "PREREG_GATES.frozen.json")
            or digest != read(STATE)["prereg_sha256"]):
        raise ValueError("The preregistration does not match its frozen receipts")
    return read(path)


def gated(name):
    info = read(STATE)["gates"][name]
    if not info or info["verdict"] != "PASS":
        raise ValueError(f"{name} has not passed")
    path = REPO / info["path"]
    if sha(path) != info["sha256"] or info["sha256"] not in LEDGER.read_text():
        raise ValueError(f"Unsigned gate receipt for {name}")


def design():
    lock = read(DESIGN / "INPUT_LOCK.json")
    for name in ("manifest.json", "items.json"):
        if sha(DESIGN / name) != lock["files"][name]:
            raise ValueError(f"Input design digest mismatch for {name}")
    if sha(DESIGN / "INPUT_LOCK.json") not in LEDGER.read_text():
        raise ValueError("Input lock is not in the ledger")
    return read(DESIGN / "manifest.json")


def load_role(suite, role):
    import numpy as np
    if suite not in ("mmlu_pro", "bbh") or role not in ("probe", "A", "B", "H", "R"):
        raise ValueError("Unknown suite or role")
    permitted = {
        "g0": {"probe"}, "fit": {"A", "B"}, "holdout": {"A", "B", "H"},
        "census": {"A", "B", "H", "R"}, "sensitivity": {"probe", "A", "B", "H", "R"}
    }
    if role not in permitted.get(os.environ.get("WITNESS_STAGE"), set()):
        raise PermissionError("Role is closed at this stage")
    if role in ("A", "B", "H", "R"):
        gated("G0")
    for needed in (["WITNESS_LOCK"] if role == "H" else ["WITNESS_LOCK", "HOLDOUT_LOCK"] if role == "R" else []):
        lock_path = DESIGN / (needed + ".json")
        if not lock_path.is_file() or sha(lock_path) not in LEDGER.read_text():
            raise PermissionError(f"Unregistered {needed}")
        for path, digest in read(lock_path)["files"].items():
            if sha(REPO / path) != digest:
                raise ValueError(f"Changed predecessor {path}")
    m = design()
    seal_lock = DESIGN / "ROLE_LOCK.json"
    if not seal_lock.is_file() or sha(seal_lock) not in LEDGER.read_text() or read(seal_lock)["files"][relative(RAW/"SEALED.json")] != sha(RAW/"SEALED.json"):
        raise ValueError("The complete role archive has not been registered")
    seal = read(RAW / "SEALED.json")
    path = RAW / f"{suite}.{role}.npz"
    if (seal["manifest_sha256"] != sha(DESIGN / "manifest.json")
            or sha(path) != seal["files"][path.name]):
        raise ValueError("Unsealed role")
    with np.load(path, allow_pickle=False) as f:
        names = [f"t{i:03d}" for i in range(len(m["suites"][suite]["tasks"]))]
        if set(f.files) != set(names):
            raise ValueError("Wrong task axis")
        rows = [f[n] for n in names]
    for y in rows:
        if y.ndim != 2 or y.shape[1] != len(m["models"]) or not np.isin(y, [0, 1]).all():
            raise ValueError("Invalid response matrix")
    return rows if role == "R" else np.stack(rows)
