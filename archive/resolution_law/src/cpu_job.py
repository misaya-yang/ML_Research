"""Seal offline CPU evidence without acquiring the GPU lock."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from run_state import gpu_job, guard, now, save


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-id", required=True)
    p.add_argument("--expect-rows", type=int, required=True)
    p.add_argument("--allow-retry", action="store_true")
    p.add_argument("cmd", nargs=argparse.REMAINDER)
    a = p.parse_args()
    assert re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,80}", a.run_id)
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd or a.expect_rows <= 0:
        p.error("Pass command and a positive expected row count")
    folder = guard.run_dir(a.run_id)
    try:
        folder.mkdir()
    except FileExistsError:
        if not a.allow_retry or not (folder/"FAILED").is_file() or (folder/"SEALED").exists():
            return 75
        previous = json.loads((folder/"job.json").read_text())
        if previous.get("kind") != "cpu" or previous.get("run_id") != a.run_id:
            return 75
    lock = folder / ".cpu.lock"
    try:
        with lock.open("x") as f:
            f.write(str(os.getpid()))
    except FileExistsError:
        return 75
    try:
        if (folder / "SEALED").exists() or ((folder / "FAILED").exists() and not a.allow_retry):
            return 75
        attempt = 1+len(list(folder.glob("FAILED*")))
        if attempt > 3:
            return 75
        if (folder/"FAILED").exists():
            (folder/"FAILED").rename(folder/f"FAILED.attempt{attempt-1}")
            for name in ["rows.jsonl", "job.json", "heartbeat"]:
                if (folder/name).exists():
                    (folder/name).rename(folder/f"{name}.attempt{attempt-1}")
        rows = folder / "rows.jsonl"
        job = dict(run_id=a.run_id, attempt=attempt, kind="cpu", cmd=cmd, started_utc=now(),
                   rows_file=str(rows), expect_rows=a.expect_rows, cwd=os.getcwd())
        save(folder/"job.json",job)
        gpu_job.index(dict(event="start", **job))
        tic = time.monotonic()
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", OMP_NUM_THREADS="4", MKL_NUM_THREADS="4",
                   OPENBLAS_NUM_THREADS="4", RL_RUN_DIR=str(folder), RL_RUN_ID=a.run_id)
        reason = None
        with (folder/"stdout.log").open("a") as out, (folder/"stderr.log").open("a") as err:
            try:
                proc = subprocess.Popen(cmd, env=env, stdout=out, stderr=err, preexec_fn=lambda: os.nice(10))
            except OSError as exc:
                print(str(exc),file=err)
                code, reason = 1, "LAUNCH_FAILED"
            else:
                while True:
                    save(folder/"heartbeat", dict(child_pid=proc.pid,time_utc=now(),elapsed_s=time.monotonic()-tic))
                    try:
                        code = proc.wait(timeout=30)
                        break
                    except subprocess.TimeoutExpired:
                        continue
        n = gpu_job.count_rows(rows)
        result = dict(run_id=a.run_id, attempt=attempt, ended_utc=now(), elapsed_s=time.monotonic()-tic,
                      rows=n,expect_rows=a.expect_rows)
        if not code and n == a.expect_rows:
            try:
                with rows.open("rb") as stream:
                    for line in stream:
                        if not isinstance(json.loads(line),dict):
                            raise ValueError("row is not a JSON object")
            except (ValueError, UnicodeError):
                reason = "MALFORMED_ROWS"
        if code or reason or n != a.expect_rows:
            result.update(reason=reason or ("EXIT_NONZERO" if code else "ROWCOUNT"), exit_code=code)
            save(folder/"FAILED",result)
            gpu_job.index(dict(event="failed",**result))
            print(json.dumps(result))
            return code or 1
        result["rows_sha256"] = guard.sha256_file(rows)
        save(folder/"SEALED",result)
        gpu_job.index(dict(event="sealed",**result))
        print(json.dumps(result))
        return 0
    finally:
        lock.unlink()


if __name__ == "__main__":
    sys.exit(main())
