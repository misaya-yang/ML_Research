"""Record only observed resource, process, and run-receipt metadata."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gpu_job
import rl_guard as guard


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(path.suffix + f".pending.{os.getpid()}")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def ledger(title, lines):
    with guard.LEDGER.open("a") as f:
        f.write("\n## " + now() + " · " + title + "\n")
        for line in lines:
            f.write("- " + line + "\n")


def resources():
    procs = []
    table = subprocess.check_output(["ps", "-axww", "-o", "pid=,stat=,pcpu=,rss=,command="], text=True)
    ancestors = gpu_job.own_tree()
    for line in table.splitlines():
        fields = line.split(None, 4)
        if len(fields) != 5 or int(fields[0]) in ancestors:
            continue
        pid, state, cpu, rss, cmd = fields
        exe = cmd.split()[0]
        if "python" not in Path(exe).name.lower():
            continue
        # Keep process identities, excluding unrelated arguments, tokens and environment.
        script = next((Path(arg).name for arg in cmd.split()[1:] if arg.endswith(".py")), None)
        procs.append(dict(pid=int(pid), state=state, cpu_percent=float(cpu), rss_kib=int(rss),
                          executable=Path(exe).name, script=script))
    return dict(observed_utc=now(), free_ram_gib=gpu_job.available_gb(),
                free_disk_bytes=shutil.disk_usage(guard.REPO).free, foreign_python=procs,
                prereg_sha256=guard.sha256_file(guard.WS / "PREREG_GATES.json"),
                tools_sha256={p.name: guard.sha256_file(p) for p in (guard.WS / "tools").glob("*.py")})


def refresh():
    statefile = guard.WS / "STATE.json"
    state = json.loads(statefile.read_text())
    lock = guard.RUNS / ".gpu.lock"
    state["running"] = []
    def live_json(path):
        try:
            return json.loads(path.read_text())
        except (FileNotFoundError,ValueError):
            return None
    holder=live_json(lock)
    if holder:
        if gpu_job.pid_alive(holder["pid"]):
            beat = guard.run_dir(holder["run_id"]) / "heartbeat"
            state["running"] = [dict(holder, heartbeat=live_json(beat))]
            aliases={holder["run_id"]}
            job=live_json(beat.parent/"job.json")
            if job and "--manifest" in job["cmd"]:
                aliases.add(Path(job["cmd"][job["cmd"].index("--manifest")+1]).stem)
            state["queue_gpu"] = [q for q in state["queue_gpu"] if q not in aliases]
    for cpu_lock in (guard.RUNS/"runs").glob("*/.cpu.lock"):
        try:
            pid=int(cpu_lock.read_text())
        except (FileNotFoundError,ValueError):
            continue
        if gpu_job.pid_alive(pid):
            beat=cpu_lock.parent/"heartbeat"
            state["running"].append(dict(run_id=cpu_lock.parent.name,pid=pid,kind="cpu",
                    heartbeat=live_json(beat)))
    index = guard.RUNS / "runs/job_index.jsonl"
    if index.exists():
        for line in index.read_text().splitlines():
            event = json.loads(line)
            if event["event"] not in ("sealed", "failed"):
                continue
            run_id, attempt, status = event["run_id"], event["attempt"], event["event"].upper()
            title = f"{run_id} · attempt {attempt} · {status}"
            if title in guard.LEDGER.read_text():
                continue
            folder = guard.run_dir(run_id)
            job = json.loads((folder / "job.json").read_text())
            lines = ["command: " + shlex.join(job["cmd"]), "receipt: " + str(folder.relative_to(guard.REPO)),
                     f"rows: {event['rows']} / {event['expect_rows']}; ended {event['ended_utc']}"]
            if "rows_sha256" in event:
                lines.append("rows_sha256: " + str(event["rows_sha256"]))
            else:
                lines.append("failure: " + event["reason"])
                state["retries"][run_id] = attempt
            ledger(title, lines)
            state["queue_gpu"] = [q for q in state["queue_gpu"] if q != run_id]
    state["last_updated_utc"] = now()
    return state


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--environment", action="store_true")
    parser.add_argument("--processes", action="store_true")
    parser.add_argument("--next")
    parser.add_argument("--queue", nargs="*")
    parser.add_argument("--phase")
    parser.add_argument("--observe",help="Report one heartbeat or terminal receipt for the named physical run")
    args = parser.parse_args()
    if args.processes:
        path = guard.RUNS / "analysis/bootstrap/environment_processes.json"
        if path.exists():
            raise FileExistsError(path)
        save(path, resources())
        ledger("BOOTSTRAP · process inventory correction", [
            "Darwin truncated the comm column when followed by command. The full-width process inventory is "
            + str(path.relative_to(guard.REPO)) + ". The original receipt remains available."])
    if args.environment:
        path = guard.RUNS / "analysis/bootstrap/environment.json"
        if path.exists():
            raise FileExistsError(path)
        record = resources()
        save(path, record)
        ledger("BOOTSTRAP · STARTED", ["environment and frozen hashes: " + str(path.relative_to(guard.REPO)),
               "ownership: foreign processes recorded and left in place"])
        print(json.dumps(record))
    state = refresh()
    if args.observe:
        folder=guard.run_dir(args.observe)
        if folder.resolve().parent!=guard.RUNS/"runs":raise ValueError("Invalid physical run")
        terminal=next((name for name in ("SEALED","FAILED") if (folder/name).is_file()),None)
        beat=folder/"heartbeat"
        try:h=json.loads(beat.read_text())
        except (FileNotFoundError,ValueError):h={}
        measure=gpu_job.available_gb();disk=shutil.disk_usage(guard.REPO).free/2**30
        age=time.time()-beat.stat().st_mtime if beat.exists() else None
        own=next((r for r in state["running"] if r["run_id"]==args.observe),None)
        long_logs=[]
        for name in ("stdout.log","stderr.log"):
            p=folder/name
            if p.is_file() and p.stat().st_size>=201:
                with p.open("rb") as f:count=sum(1 for _ in f)
                if count>200:long_logs.append(dict(log=name,lines=count))
        status=dict(run_id=args.observe,terminal=terminal,heartbeat_age=age,free_gib=measure,disk_gib=disk,
                    heartbeat_rows=h.get("rows"),wrapper_pid=own["pid"] if own else None,long_logs=long_logs)
        if terminal:status["receipt"]=json.loads((folder/terminal).read_text())
        status["investigate"]=not terminal and (measure<6 or disk<20 or (age is not None and age>180) or not own)
        print(json.dumps(status))
    if args.next:
        state["next_action"] = args.next
    if args.queue is not None:
        state["queue_gpu"] = args.queue
    if args.phase is not None:
        state["phase"] = args.phase
    save(guard.WS / "STATE.json", state)


if __name__ == "__main__":
    main()
