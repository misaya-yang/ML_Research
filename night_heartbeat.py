"""Sample live GPU telemetry and push it without advancing the data checkpoint."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import night_pipeline as q


HEARTBEAT_SECONDS = 10 * 60
COLAB_PULSE = "print('NIGHT_HEARTBEAT', flush=True)\n"

PROBE = """import subprocess
line=subprocess.check_output(['nvidia-smi','--query-gpu=utilization.gpu,memory.used,memory.total',
                              '--format=csv,noheader,nounits'],text=True).strip()
processes=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid',
                                    '--format=csv,noheader,nounits'],text=True).strip()
print('NIGHT_GPU',line, 'busy' if processes else 'idle',flush=True)
"""


def from_stream(base, card):
    logs = sorted((base / card / "attempts").glob("*/run.log"))
    if not logs:
        return None
    with logs[-1].open("rb") as stream:
        stream.seek(0, 2)
        stream.seek(max(0, stream.tell() - 60000))
        for line in reversed(stream.read().splitlines()):
            if line.startswith(b"NIGHT_EVENT ") and b'"gpu_telemetry"' in line:
                report = json.loads(line.split(b" ", 1)[1])
                lag = datetime.now(timezone.utc) - datetime.fromisoformat(report["observed_utc"])
                if lag.total_seconds() < 95:
                    return report
                break
    return None


def measure(base, card, direct):
    report = from_stream(base, card)
    if direct and report:
        return report
    command = [str(Path.home() / ".local/bin/colab"), "exec", "-s", q.SESSIONS[card], "--timeout", "10"]
    payload = COLAB_PULSE if report else PROBE
    if direct:
        command = [sys.executable, "-c", PROBE]
    try:
        r = subprocess.run(command, input=None if direct else payload, text=True, capture_output=True,
                           check=True, timeout=22)
        if report:
            if "NIGHT_HEARTBEAT" not in r.stdout.strip().splitlines():
                raise RuntimeError("Missing Colab heartbeat acknowledgement")
            return {**report, "colab_exec_ok": True}
        matches = re.findall(r"NIGHT_GPU\s+(\d+),\s*(\d+),\s*(\d+)\s+(busy|idle)", r.stdout)
        if len(matches) != 1:
            raise RuntimeError("No unique nvidia-smi telemetry row")
        util, used, total, busy = matches[0]
        sample = dict(observed_utc=q.utc(), gpu_utilization_pct=int(util), memory_used_mib=int(used),
                      memory_total_mib=int(total), cuda_process=busy == "busy")
        if not direct:
            sample["colab_exec_ok"] = True
        return sample
    except (OSError, RuntimeError, subprocess.SubprocessError) as err:
        sample = report or dict(observed_utc=q.utc(), gpu_utilization_pct=None, memory_used_mib=None,
                                memory_total_mib=None, sample_error=f"nvidia-smi sample unavailable: {type(err).__name__}")
        if not direct:
            sample = {**sample, "colab_exec_ok": False, "colab_exec_error": type(err).__name__}
        return sample


def rolling(base, card, sample, state):
    path = base / card / "telemetry.json"
    old = q.read(path, {"samples": []})
    same = old.get("task") == state.get("current")
    samples = [*old["samples"], sample][-3:] if same else [sample]
    low = len(samples) == 3 and all(r["gpu_utilization_pct"] is not None and r.get("cuda_process") and (
        r["gpu_utilization_pct"] < 70 or r["memory_used_mib"] < r["memory_total_mib"] / 2) for r in samples)
    # Only tune after three distinct observations across at least three minutes.
    span = (datetime.fromisoformat(samples[-1]["observed_utc"]) -
            datetime.fromisoformat(samples[0]["observed_utc"])).total_seconds()
    idle_since = None
    if sample.get("cuda_process") is False:
        idle_since = old.get("idle_since") or sample["observed_utc"]
    elif sample.get("cuda_process") is None:
        idle_since = old.get("idle_since")
    idle_seconds = (datetime.now(timezone.utc) - datetime.fromisoformat(idle_since)).total_seconds() if idle_since else 0
    tuning = None
    if low and span >= 180:
        used, total = sample["memory_used_mib"], sample["memory_total_mib"]
        memory = .95 if used < .94 * total else .93
        tuning = dict(max_num_seqs=512 if card == "a100" else 768, gpu_memory_utilization=memory,
                      effective="next generator launch", reason="three consecutive low GPU or VRAM measurements")
        q.write(base / card / "gpu_tuning.json", tuning)
    telemetry = {**sample, "task": state.get("current"), "samples": samples,
                 "idle_since": idle_since, "idle_seconds": round(idle_seconds), "tuning": tuning}
    if idle_seconds >= 240:
        telemetry["idle_reason"] = state.get("error") or state.get("phase") or "No CUDA process seen"
    q.write(path, telemetry)
    return telemetry


def publish(base, telemetry, code=()):
    # The writer uses a private index and does not rewrite the data publisher's view of status files.
    old = q.get_base()
    status = q.json_at(old, "night_status.json")
    if not status:
        raise RuntimeError("The first data checkpoint must exist before a heartbeat")
    stamp = q.utc()
    status["last_heartbeat"] = stamp
    for card, sample in telemetry.items():
        entry = status["cards"].setdefault(card, {})
        current = q.card_status(base, card, entry)
        current.update({name: entry[name] for name in ("checkpoint_utc", "checkpoint_commit") if name in entry})
        current.update(last_heartbeat=stamp, gpu_utilization_pct=sample["gpu_utilization_pct"], gpu_telemetry=sample)
        status["cards"][card] = current
    with TemporaryDirectory(prefix="night-heartbeat-index-") as directory:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(directory) / "index")}
        q.git("read-tree", old, env=env)
        content = {"night_status.json": json.dumps(status, indent=2) + "\n",
                   "NIGHT_STATUS.md": q.status_markdown(status).decode()}
        for path, text in content.items():
            blob = q.git("hash-object", "-w", "--stdin", env=env, input=text)
            q.git("update-index", "--add", "--cacheinfo", f"100644,{blob},{path}", env=env)
        if code:
            q.git("add", "-f", "--", *code, env=env)
        tip = q.git("commit-tree", q.git("write-tree", env=env), "-p", old, "-m", "Record Colab GPU heartbeats", env=env)
        q.git("push", "origin", f"{tip}:refs/heads/{q.BRANCH}")
    q.write(base / "heartbeat-published.json", {"commit": tip, "last_heartbeat": stamp,
                                              "cards": {card: x["gpu_utilization_pct"] for card, x in telemetry.items()}})
    print("HEARTBEAT_PUSHED", tip, stamp, flush=True)


def recover_if_idle(base, card, owner, state, telemetry):
    if state.get("phase") != "waiting_for_replacement" or telemetry.get("cuda_process") is not False:
        return
    try:
        with q.locked(base / card / "queue.lock"):
            output = base / card / "idle-recovery.log"
            command = [sys.executable, "-B", q.REPO / "night_pipeline.py", "card-only", base, card,
                       "air" if owner == "air" else "local"]
            with output.open("a") as log:
                worker = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                          start_new_session=True)
            print("RECOVERING_IDLE_CARD", card, worker.pid, flush=True)
    except BlockingIOError:
        return


def watch(base, owner, deploy):
    assigned = list(q.SESSIONS) if owner == "air" else [owner]
    with q.locked(base / "heartbeat.lock"), ThreadPoolExecutor(max_workers=len(assigned)) as executor:
        while True:
            cards = [card for card in assigned if not q.is_retired(card)]
            if not cards:
                return
            next_time = time.monotonic() + HEARTBEAT_SECONDS
            states = {card: q.card_status(base, card, None) for card in cards}
            samples = dict(zip(cards, executor.map(lambda card: measure(base, card, owner != "air"), cards)))
            result = {card: rolling(base, card, samples[card], states[card]) for card in cards}
            if owner != "air":
                for card in cards:
                    recover_if_idle(base, card, owner, states[card], result[card])
            for _ in range(4):
                try:
                    publish(base, result, deploy)
                    deploy = ()
                    break
                except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
                    detail = getattr(error, "stderr", None) or str(error)
                    q.write(base / "heartbeat-error.json", {"utc": q.utc(), "error": detail[-800:]})
                    time.sleep(5)
            time.sleep(max(0, next_time - time.monotonic()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--owner", choices=("air", "a100", "g4"), default="air")
    parser.add_argument("--deploy", nargs="*", default=[])
    args = parser.parse_args()
    watch(args.state, args.owner, args.deploy)
