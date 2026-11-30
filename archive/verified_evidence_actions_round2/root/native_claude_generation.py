"""Tool-free, fresh-context research calls through the configured Claude client.

No credential files are read by this wrapper. Authentication remains inside the
installed client. Raw provider receipts, including usage, are retained per call.
This is a separate model/effort protocol from MLX, not a token-matched comparison
between providers. Both experimental arms get the same provider configuration.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--requests", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--lock-path", type=Path, required=True)
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default="max")
    ap.add_argument("--output-cap", type=int, default=4096)
    ap.add_argument("--usd-cap-per-call", type=float, default=2.0)
    a = ap.parse_args()
    cancellation = a.requests.with_suffix(a.requests.suffix + ".cancelled.json")
    if cancellation.exists():
        print(json.dumps({"event": "cancelled_before_inference", "record": json.loads(cancellation.read_text())}), flush=True)
        return
    rows = [json.loads(s) for s in a.requests.read_text().splitlines() if s.strip()]
    assert len({r["id"] for r in rows}) == len(rows)
    request_sha = digest(a.requests)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    raw_dir = a.output.with_suffix(".raw")
    raw_dir.mkdir(exist_ok=True)
    old = [json.loads(s) for s in a.output.read_text().splitlines()] if a.output.exists() else []
    completed = {r["id"] for r in old}
    for r in old:
        assert r["request_file_sha256"] == request_sha and r["model_requested"] == a.model
        assert r["effort_requested"] == a.effort and r["output_cap_requested"] == a.output_cap
    lock = a.lock_path.open("a+")
    start_wait = time.perf_counter()
    fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
    lock_wait = time.perf_counter() - start_wait
    exe = shutil.which("claude")
    assert exe
    version = subprocess.run([exe, "--version"], capture_output=True, text=True, check=True).stdout.strip()
    metadata = {"runner_sha256": digest(__file__), "client_version": version,
                "request_file_sha256": request_sha, "model_requested": a.model,
                "effort_requested": a.effort, "output_cap_requested": a.output_cap,
                "usd_cap_per_call": a.usd_cap_per_call, "lock_wait_seconds": lock_wait,
                "tools": [], "customization_mode": "safe-mode", "new_session_each_call": True,
                "usage_semantics": "Preserve input, cache-read, cache-creation and output provider fields; include all internal calls and CLI latency. Seed and temperature are not configurable through this client."}
    meta = a.output.with_suffix(a.output.suffix + ".runtime.json")
    if not meta.exists():
        meta.write_text(json.dumps(metadata, indent=2) + "\n")
    print(json.dumps({"event": "configured", **metadata}), flush=True)
    env = os.environ.copy()
    env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(a.output_cap)
    env["CLAUDE_CODE_EFFORT_LEVEL"] = a.effort
    env["CLAUDE_CODE_MAX_RETRIES"] = "1"
    # Credentials and policy settings are never modified. Restrictive client
    # options disable tools/customizations, while managed restrictions still apply.
    with a.output.open("a") as result_file:
        for row in rows:
            if row["id"] in completed:
                continue
            messages = row["messages"]
            assert [m["role"] for m in messages] == ["system", "user"]
            assert not {"gold", "solution_code", "reference_solution", "hidden_tests"} & row.keys()
            call_id = row["id"]
            assert all(c.isalnum() or c in "_-" for c in call_id)
            out_path, err_path = raw_dir / (call_id + ".json"), raw_dir / (call_id + ".stderr.txt")
            command = [exe, "--print", "--model", a.model, "--effort", a.effort,
                       "--safe-mode", "--tools", "", "--disable-slash-commands",
                       "--no-chrome", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
                       "--no-session-persistence", "--prompt-suggestions", "false",
                       "--permission-mode", "dontAsk", "--permission-prompts", "none",
                       "--output-format", "json", "--max-budget-usd", str(a.usd_cap_per_call),
                       "--system-prompt", messages[0]["content"]]
            began = time.perf_counter()
            timed_out = False
            with tempfile.TemporaryDirectory(prefix="icml2027_inference_") as cwd, out_path.open("w") as out, err_path.open("w") as err:
                try:
                    run = subprocess.run(command, input=messages[1]["content"], text=True,
                                         stdout=out, stderr=err, env=env, cwd=cwd, timeout=900)
                    returncode = run.returncode
                except subprocess.TimeoutExpired:
                    timed_out, returncode = True, None
            elapsed = time.perf_counter() - began
            try:
                receipt = json.loads(out_path.read_text())
            except ValueError:
                receipt = None
            rec = {"id": call_id, "task_id": row["task_id"], "arm": row.get("arm"),
                   "request_file_sha256": request_sha, "model_requested": a.model,
                   "effort_requested": a.effort, "output_cap_requested": a.output_cap,
                   "wall_seconds": elapsed, "timed_out": timed_out, "returncode": returncode,
                   "raw_receipt_sha256": digest(out_path), "stderr_sha256": digest(err_path),
                   "receipt": receipt, "text": receipt.get("result", "") if receipt else "",
                   "completed_utc": datetime.now(timezone.utc).isoformat()}
            result_file.write(json.dumps(rec, ensure_ascii=False) + "\n")
            result_file.flush()
            os.fsync(result_file.fileno())
            print(json.dumps({"event": "completed", "id": call_id, "returncode": returncode,
                              "is_error": receipt.get("is_error") if receipt else True,
                              "usage": receipt.get("usage") if receipt else None,
                              "model_usage": receipt.get("modelUsage") if receipt else None,
                              "wall_seconds": elapsed}), flush=True)
            if not receipt or receipt.get("is_error") or returncode != 0:
                print(json.dumps({"event": "stopped_on_client_error", "id": call_id}), flush=True)
                sys.exit(2)


if __name__ == "__main__":
    main()
