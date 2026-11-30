#!/usr/bin/env python3
"""Guarded launcher for every GPU (MLX / MPS) job in the resolution-law weekend run.

Stdlib only (macOS has no `timeout` or `flock`). One GPU job at a time, enforced by a lock file.

Usage (from the repo root):
  python3 experiments/resolution_law/tools/gpu_job.py \
      --run-id L1_bank_dev_v1 --max-hours 4 [--expect-rows 12345 --rows-file rows.jsonl] \
      [--min-free-gb 6] [--nice 0] [--allow-retry] -- <command> [args...]

Writes into results/local_runs/resolution_law_20261128/runs/<RUN_ID>/:
  job.json        command, cwd, start time, git HEAD, limits
  stdout.log / stderr.log
  heartbeat       JSON refreshed every 60 s while the child runs (rows written so far)
  SEALED          JSON {rows, rows_sha256, elapsed_s} -- only on exit 0 and a correct row count
  FAILED          JSON {reason, exit_code, ...}      -- on any failure
Appends one start line and one end line to runs/job_index.jsonl.

Exit codes: child's exit code on failure (an admitted child exit 75 maps to wrapper exit 1); 0 on success;
            75 = refused to start (BUSY / LOCKED / LOWMEM / LOWDISK / EXISTS). A refusal is not a failure:
            do CPU backlog work and retry later. Never delete the lock of a live process.
"""
import argparse, datetime, fcntl, hashlib, json, os, re, shutil, signal, subprocess, sys, tempfile, threading, time
from contextlib import contextmanager
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
RUNS = REPO / "results" / "local_runs" / "resolution_law_20261128"
if os.environ.get("RL_RUNS_ROOT"):  # self-test only; refused unless the path says "selftest"
    assert "selftest" in os.environ["RL_RUNS_ROOT"], "RL_RUNS_ROOT override is for self-tests only"
    RUNS = Path(os.environ["RL_RUNS_ROOT"])
LOCK = RUNS / ".gpu.lock"
INDEX = RUNS / "runs" / "job_index.jsonl"
TEMPFAIL = 75


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def available_gb():
    out = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
    m = re.search(r"page size of (\d+) bytes", out)
    page = int(m.group(1)) if m else 16384
    def pages(name):
        m = re.search(rf"{name}:\s+(\d+)\.", out)
        return int(m.group(1)) if m else 0
    return (pages("Pages free") + pages("Pages inactive") + pages("Pages speculative") + pages("Pages purgeable")) * page / 2**30


def own_tree():
    """PIDs of this process and its ancestors (so the launching shell / agent is not counted as busy)."""
    pids, pid = set(), os.getpid()
    table = {}
    for line in subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout.splitlines():
        a, b = line.split()
        table[int(a)] = int(b)
    while pid and pid not in pids:
        pids.add(pid)
        pid = table.get(pid, 0)
    return pids


def busy_processes(cpu_threshold=30.0):
    """Foreign python processes using substantial CPU (MLX / MPS jobs show up here). Stopped (T) or idle ones are ignored."""
    mine = own_tree()
    busy = []
    out = subprocess.run(["ps", "-axo", "pid=,stat=,pcpu=,rss=,command="], capture_output=True, text=True).stdout
    for line in out.splitlines():
        parts = line.split(None, 4)
        if len(parts) < 5:
            continue
        pid, stat, pcpu, rss, cmd = int(parts[0]), parts[1], float(parts[2]), int(parts[3]), parts[4]
        if pid in mine or "python" not in cmd.lower() or stat.startswith("T"):
            continue
        if pcpu >= cpu_threshold:
            busy.append({"pid": pid, "pcpu": pcpu, "rss_mb": rss // 1024, "cmd": cmd[:160]})
    return busy


def pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def active_group(pgid):
    """The admitted child is a new session leader. Exclude reaped/zombie members."""
    table = subprocess.run(["ps", "-axo", "pid=,pgid=,stat="], capture_output=True, text=True, check=True).stdout
    for line in table.splitlines():
        pid, group, stat = line.split()
        if int(group) == pgid and not stat.startswith("Z"):
            try:
                if os.getsid(int(pid)) == pgid:
                    return True
            except ProcessLookupError:
                continue
    return False


def git_head():
    r = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() or None


def count_rows(path):
    if not path or not path.exists():
        return 0
    with open(path, "rb") as f:
        return sum(1 for line in f if line.strip())


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def index(event):
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    with open(INDEX, "a") as f:
        f.write(json.dumps(event) + "\n")


def refuse(reason, **extra):
    msg = {"refused": reason, "time_utc": now(), **extra}
    print(json.dumps(msg), file=sys.stderr)
    sys.exit(TEMPFAIL)


@contextmanager
def lock_directory():
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(LOCK.parent, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def acquire_lock(run_id):
    with lock_directory():
        if LOCK.exists():
            try:
                holder = json.loads(LOCK.read_text())
                valid = isinstance(holder, dict) and isinstance(holder.get("pid"), int) and holder["pid"] > 0
            except (OSError, ValueError):
                valid = False
            if not valid:
                refuse("LOCKED", detail="unreadable owner; never remove a lock without confirming its holder exited")
            if pid_alive(holder["pid"]):
                refuse("LOCKED", holder=holder)
            owner_run = holder.get("run_id", "")
            if not isinstance(owner_run, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,80}", owner_run):
                refuse("LOCKED", detail="unverified run identity in dead wrapper lock")
            owner_dir = RUNS / "runs" / owner_run
            job_path = owner_dir / "job.json"
            try:
                job = json.loads(job_path.read_text()) if job_path.is_file() else {}
            except (OSError, ValueError):
                refuse("LOCKED", detail="dead wrapper has an unreadable start receipt")
            identities = set()
            for name, key in [("child.json", "pgid"), ("heartbeat", "child_pid")]:
                path = owner_dir / name
                if not path.is_file():
                    continue
                try:
                    data = json.loads(path.read_text())
                    pgid = data[key]
                except (OSError, ValueError, KeyError):
                    refuse("LOCKED", detail="dead wrapper has an unreadable child receipt")
                if job.get("wrapper_pid") is not None:
                    if data.get("wrapper_pid") != holder["pid"] or data.get("attempt") != job["attempt"]:
                        continue
                elif job.get("started_utc") and data.get("time_utc", data.get("started_utc", "")) < job["started_utc"]:
                    continue
                if isinstance(pgid, int) and pgid > 0:
                    identities.add(pgid)
            if job and not identities and not any((owner_dir/n).is_file() for n in ("SEALED", "FAILED")):
                refuse("LOCKED", detail="dead accepted wrapper has no fresh child identity; reconcile before reuse")
            for pgid in identities:
                if pid_alive(pgid) or active_group(pgid):
                    refuse("LOCKED", detail="dead wrapper's child session is still active", pgid=pgid)
            index({"event": "stale_lock_removed", "holder": holder, "time_utc": now()})
            LOCK.unlink()
        # Publish a fully initialized inode without replacing an existing lock.
        fd, name = tempfile.mkstemp(prefix=".gpu-owner-", dir=LOCK.parent)
        try:
            with os.fdopen(fd, "w") as f:
                json.dump({"pid": os.getpid(), "run_id": run_id, "started_utc": now()}, f)
                f.flush()
                os.fsync(f.fileno())
            os.link(name, LOCK)
        except FileExistsError:
            refuse("LOCKED", detail="concurrent holder published its lock")
        finally:
            os.unlink(name)


def release_own_lock():
    with lock_directory():
        try:
            if json.loads(LOCK.read_text()).get("pid") == os.getpid():
                LOCK.unlink()
        except FileNotFoundError:
            pass


def next_attempt(out, allow_retry):
    if (out / "SEALED").exists():
        refuse("EXISTS", detail="run is SEALED; choose a new run id (never overwrite sealed evidence)")
    failed = list(out.glob("FAILED*"))
    if not failed:
        if (out / "job.json").exists():
            refuse("EXISTS", detail="started run has no terminal receipt; inspect its heartbeat and reconcile first")
        return 1
    if not allow_retry:
        refuse("EXISTS", detail="previous attempt FAILED; pass --allow-retry after logging root cause in LEDGER.md")
    previous = max([len(failed)] + [int(json.loads(p.read_text())["attempt"]) for p in failed])
    if not (out / "FAILED").exists() and (out / "job.json").exists():
        job = json.loads((out / "job.json").read_text())
        if job["attempt"] > previous:
            refuse("EXISTS", detail="incomplete accepted retry needs a terminal receipt")
    if previous >= 3:
        refuse("RETRY_CAP", detail="3 attempts already failed: mark BLOCKED in STATE.json and move on")
    return previous + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--max-hours", type=float, required=True)
    ap.add_argument("--expect-rows", type=int, default=None)
    ap.add_argument("--rows-file", default="rows.jsonl", help="relative to the run directory")
    ap.add_argument("--min-free-gb", type=float, default=6.0)
    ap.add_argument("--min-free-disk-gb", type=float, default=20.0)
    ap.add_argument("--nice", type=int, default=0)
    ap.add_argument("--allow-retry", action="store_true", help="permit a new attempt when FAILED exists (never when SEALED exists)")
    ap.add_argument("--skip-busy-check", action="store_true", help="only for CPU-only jobs; logged")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    if not cmd:
        ap.error("missing command after --")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,80}", a.run_id):
        ap.error("bad run id")

    out = RUNS / "runs" / a.run_id
    next_attempt(out, a.allow_retry)  # Read-only until all admission checks and the lock succeed.

    if shutil.disk_usage(str(REPO)).free / 2**30 < a.min_free_disk_gb:
        refuse("LOWDISK", free_gb=round(shutil.disk_usage(str(REPO)).free / 2**30, 1))
    avail = available_gb()
    if avail < a.min_free_gb:
        refuse("LOWMEM", available_gb=round(avail, 1))
    if not a.skip_busy_check:
        busy = busy_processes()
        if busy:
            refuse("BUSY", processes=busy)

    acquire_lock(a.run_id)
    try:
        attempt = next_attempt(out, a.allow_retry)
        out.mkdir(parents=True, exist_ok=True)
        if (out / "FAILED").exists():
            prior = out / f"FAILED.attempt{attempt - 1}"
            if prior.exists():
                refuse("EXISTS", detail="conflicting attempt receipts; inspect before retry")
            (out / "FAILED").rename(prior)
    except BaseException:
        release_own_lock()
        raise
    rows_path = out / a.rows_file
    started = time.time()
    job = {"run_id": a.run_id, "attempt": attempt, "wrapper_pid": os.getpid(), "cmd": cmd, "cwd": os.getcwd(), "started_utc": now(),
           "git_head": git_head(), "max_hours": a.max_hours, "expect_rows": a.expect_rows,
           "rows_file": str(rows_path), "min_free_gb": a.min_free_gb, "skip_busy_check": a.skip_busy_check,
           "available_gb_at_start": round(avail, 1)}
    (out / "job.json").write_text(json.dumps(job, indent=1))
    index({"event": "start", **job})

    stdout = open(out / "stdout.log", "a")
    stderr = open(out / "stderr.log", "a")
    env = dict(os.environ, RL_RUN_DIR=str(out), RL_RUN_ID=a.run_id, PYTHONUNBUFFERED="1")
    try:
        child = subprocess.Popen(cmd, stdout=stdout, stderr=stderr, env=env,
                                 preexec_fn=(lambda: os.nice(a.nice)) if a.nice else None, start_new_session=True)
    except (OSError, subprocess.SubprocessError) as exc:
        print(str(exc), file=stderr)
        stdout.close(); stderr.close()
        failed = dict(run_id=a.run_id, attempt=attempt, ended_utc=now(), elapsed_s=round(time.time()-started, 1),
                      reason="CHILD_LAUNCH_ERROR", exit_code=None, rows=count_rows(rows_path), expect_rows=a.expect_rows)
        try:
            (out / "FAILED").write_text(json.dumps(failed, indent=1))
            index({"event": "failed", **failed})
            print(json.dumps({"failed": failed}), file=sys.stderr)
        finally:
            release_own_lock()
        return 1
    (out / "child.json").write_text(json.dumps(dict(pid=child.pid,pgid=child.pid,wrapper_pid=os.getpid(),attempt=attempt,started_utc=now())))
    state = {"reason": None, "lowmem_strikes": 0}
    stop_requested = threading.Event()
    cleanup = threading.Lock()

    def stop_child(reason):
        with cleanup:
            state["reason"] = reason
            try:
                if not active_group(child.pid):
                    return
                os.killpg(child.pid, signal.SIGTERM)
                for _ in range(30):
                    child.poll()
                    if not active_group(child.pid):
                        return
                    time.sleep(1)
                os.killpg(child.pid, signal.SIGKILL)
                for _ in range(10):
                    if not active_group(child.pid):
                        return
                    time.sleep(.1)
            except ProcessLookupError:
                pass
            except PermissionError as exc:
                state["cleanup_error"] = str(exc)

    def watch():
        while child.poll() is None:
            mem = available_gb()
            (out / "heartbeat").write_text(json.dumps({"time_utc": now(), "elapsed_s": round(time.time() - started),
                                                         "rows": count_rows(rows_path), "available_gb": round(mem, 1),
                                                         "child_pid": child.pid, "wrapper_pid": os.getpid(), "attempt": attempt}))
            state["lowmem_strikes"] = state["lowmem_strikes"] + 1 if mem < a.min_free_gb / 2 else 0
            if state["lowmem_strikes"] >= 3:
                stop_child("LOWMEM_RUNTIME")
                return
            for _ in range(60):
                if child.poll() is not None:
                    return
                if stop_requested.is_set():
                    stop_child(state["reason"])
                    return
                if time.time() - started > a.max_hours * 3600:
                    stop_child("TIMEOUT")
                    return
                time.sleep(1)

    def forward(signum, frame):
        # Re-entering Popen.poll/wait inside the main thread's wait signal
        # handler can prevent reaping after the owned child exits.
        state["reason"] = f"SIGNAL_{signum}"
        stop_requested.set()
    signal.signal(signal.SIGTERM, forward)
    signal.signal(signal.SIGINT, forward)

    watcher = threading.Thread(target=watch, daemon=True)
    watcher.start()
    code = child.wait()
    watcher.join(timeout=5)
    if active_group(child.pid):
        stop_child(state["reason"] or "OWNED_DESCENDANTS_ALIVE")
    still_active = active_group(child.pid)
    stdout.close(); stderr.close()
    elapsed = round(time.time() - started, 1)
    rows = count_rows(rows_path)
    try:
        if code == 0 and state["reason"] is None and (a.expect_rows is None or rows == a.expect_rows):
            seal = {"run_id": a.run_id, "attempt": attempt, "ended_utc": now(), "elapsed_s": elapsed, "rows": rows,
                    "rows_sha256": sha256(rows_path) if rows_path.exists() else None, "expect_rows": a.expect_rows}
            (out / "SEALED").write_text(json.dumps(seal, indent=1))
            index({"event": "sealed", **seal})
            print(json.dumps({"sealed": seal}))
            return 0
        reason = state["reason"] or ("ROWCOUNT" if code == 0 else "EXIT_NONZERO")
        fail = {"run_id": a.run_id, "attempt": attempt, "ended_utc": now(), "elapsed_s": elapsed, "reason": reason,
                "exit_code": code, "rows": rows, "expect_rows": a.expect_rows}
        if still_active:
            fail.update(unresolved_owned_group=child.pid, cleanup_error=state.get("cleanup_error"))
        (out / "FAILED").write_text(json.dumps(fail, indent=1))
        index({"event": "failed", **fail})
        print(json.dumps({"failed": fail}), file=sys.stderr)
        return (128 - code) if code < 0 else (1 if code == TEMPFAIL else (code or 1))
    finally:
        if not still_active:
            release_own_lock()


if __name__ == "__main__":
    sys.exit(main())
