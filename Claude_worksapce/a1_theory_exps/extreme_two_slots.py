"""Durable fair-priority scheduler for the *remaining* M4 extreme runs only."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

JOBS = {
    # exp7 has one Pool worker; its controller is not a second compute worker.
    "exp7_constant_gap": 291,
    "exp1_fractional_separation": 1550,
    "exp3_k_dependence": 1367,
}
MAX_FAILURES = 3
POLL = 3
WINDOW = 15 * 60
HERE = Path(__file__).resolve().parent
STOP = False


def request_stop(signum, frame):
    global STOP
    STOP = True


def records(path):
    unique = {}
    if path.is_file():
        for line in path.read_bytes().splitlines():
            try:
                row = json.loads(line)
                unique[row["key"]] = row
            except (ValueError, KeyError, TypeError):
                continue  # an interrupted append is not a completed cell
    return unique


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def atomic(path, obj):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, indent=2) + "\n")
    temp.replace(path)


def load(path, default):
    return json.loads(path.read_text()) if path.is_file() else default


def replay_waiting(fd):
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    fcntl.flock(fd, fcntl.LOCK_UN)
    return False


def ps_group(pid):
    """Check for still-live members of an old, specifically recorded group."""
    result = subprocess.run(["ps", "-ax", "-o", "pid=,pgid=,state=,command="],
                            capture_output=True, text=True, check=True)
    members = []
    for l in result.stdout.splitlines():
        parts = l.split(maxsplit=3)
        if len(parts) == 4 and parts[1] == str(pid) and not parts[2].startswith("Z"):
            members.append((int(parts[0]), parts[3]))
    return members


def append_progress(out, body):
    with (out / "extreme-two-slots-progress.jsonl").open("a") as f:
        f.write(json.dumps(body) + "\n")


def observed_eta(rows, running):
    # Cell completion rates, not inferred step speed; only issue the
    # extrapolation with ≥3 new durable cells in the recent 15-minute window.
    newer = []
    now = datetime.now()
    for r in rows.values():
        try:
            t = datetime.fromisoformat(r["t"])
            if t.tzinfo is not None:
                t = t.astimezone().replace(tzinfo=None)
            if 0 <= (now-t).total_seconds() <= WINDOW:
                newer.append(t)
        except (ValueError, TypeError, KeyError):
            pass
    elapsed = (now-min(newer)).total_seconds() if newer else 0.
    rate = (len(newer)-1)*3600/elapsed if len(newer)>=3 and elapsed>0 else None
    return dict(recent_cells=len(newer), observation_window_s=round(elapsed,1),
                recent_cells_per_hour=round(rate,2) if rate else None,
                status="recent_checkpoint_rate" if running and rate else
                    "queued_or_paused" if not running else "insufficient_recent_checkpoints")


def terminate_group(proc):
    if proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGCONT)
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=12)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait(timeout=10)


def schedule(out):
    out.mkdir(parents=True, exist_ok=True)
    lock = out / "extreme-two-slots.lock"
    with lock.open("a") as own, (out / "replay_priority.lock").open("a") as priority:
        try:
            fcntl.flock(own, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("scheduler already active; second instance refused")
        state_file = out / "extreme-two-slots-state.json"
        prev = load(state_file, {})
        # Session restart must not create duplicate writers. Even a living
        # group whose leader vanished is treated as a blocker, not killed
        # blindly or supplemented with a second writer.
        for pid in prev.get("running", {}).values():
            members = ps_group(pid)
            if members:
                raise SystemExit(f"previous compute group {pid} still active: {[p for p,_ in members]}")
        failures = prev.get("failures", {})
        (out / "runner.pid").write_text(f"{os.getpid()}\n")
        workers = {}  # name -> [Popen, durable count at launch]
        paused = False
        next_log = 0.
        last_counts = {j: len(records(out / j / "cells.jsonl")) for j in JOBS}

        def launch(name):
            cmd = [sys.executable, "-uB", str(HERE / f"{name}.py"),
                   "--extreme", "--out", str(out), "--workers", "1"]
            with (out / f"{name}.log").open("a") as log:
                log.write(f"\n[{utc()}] two-slot scheduler starts one worker from {last_counts[name]} cells\n")
                log.flush()
                p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                     start_new_session=True)
            print(utc(), "start", name, p.pid, "cells", last_counts[name], flush=True)
            workers[name] = (p, last_counts[name])

        def receipt(exit_status=None):
            metrics = {}
            for name,total in JOBS.items():
                rr=records(out / name / "cells.jsonl")
                n=len(rr)
                info=observed_eta(rr, name in workers and not paused)
                rate=info["recent_cells_per_hour"]
                info["linear_eta_hours"] = (round((total-n)/rate,2) if rate and name in workers
                                             and not paused and n<total else 0. if n>=total else None)
                info["progress"]=[n,total]
                metrics[name]=info
            body={"updated":utc(), "scheduler_pid":os.getpid(), "max_compute_workers":2,
                  "priority_paused":paused, "running":{n:p.pid for n,(p,_) in workers.items()},
                  "failures":failures, "experiments":metrics,
                  "exp2":"completed and excluded", "eta_note":"linear recent saved-cell estimate; cells are heterogeneous"}
            if exit_status is not None:
                body["end"]=exit_status
            atomic(state_file,body)
            return body

        try:
            while not STOP:
                changed = False
                last_counts = {j: len(records(out / j / "cells.jsonl")) for j in JOBS}
                for name,(p,start_count) in list(workers.items()):
                    code = p.poll()
                    if code is None:
                        continue
                    del workers[name]
                    changed = True
                    if last_counts[name] < JOBS[name] and (code or last_counts[name]==start_count):
                        failures[name] = failures.get(name,0)+1
                    print(utc(), "exit", name, code, "count", last_counts[name],
                          "observed failures", failures.get(name,0), flush=True)
                want_pause=replay_waiting(priority.fileno())
                if want_pause != paused:
                    paused=want_pause
                    for p,_ in workers.values():
                        try:
                            os.killpg(p.pid, signal.SIGSTOP if paused else signal.SIGCONT)
                        except ProcessLookupError:
                            pass
                    changed=True
                    print(utc(), "replay_priority", "pause" if paused else "resume", flush=True)
                runnable=[j for j,t in JOBS.items() if last_counts[j]<t and failures.get(j,0)<MAX_FAILURES]
                if not paused:
                    for name in runnable:
                        if len(workers)>=2:
                            break
                        if name not in workers:
                            launch(name)
                            changed=True
                if changed or time.monotonic()>=next_log:
                    append_progress(out,receipt())
                    next_log=time.monotonic()+30
                if not workers and not runnable:
                    receipt("complete" if all(last_counts[j]>=t for j,t in JOBS.items()) else "failed_retry_cap")
                    break
                time.sleep(POLL)
        finally:
            if workers:
                for p,_ in list(workers.values()):
                    terminate_group(p)
                workers.clear()
                receipt("stopped_with_checkpoints")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    a=p.parse_args()
    for sig in (signal.SIGINT,signal.SIGTERM):
        signal.signal(sig,request_stop)
    schedule(a.out.expanduser().resolve())


if __name__=="__main__":
    main()
