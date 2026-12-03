# Resume the nightly answer-pool generation

Use a Colab on the same GPU class as the interrupted queue. Set `CARD` in the single cell below to `a100` for A100 40 GB or `g4` for the 96 GB Blackwell G4. Add `GH_TOKEN` as a Colab secret with write access to `misaya-yang/ML_Research` and allow notebook access. Run one replacement per card queue. The other card can keep running.

```python
from pathlib import Path
from google.colab import userdata
import os, subprocess, sys

CARD = "a100"  # or "g4"
assert CARD in {"a100", "g4"}
branch = "codex/night-pipeline-20261203"
base = Path("/content/a1-night-20261203")
base.mkdir(exist_ok=True)
repo = base / "repo"
secret = os.environ.get("GH_TOKEN") or userdata.get("GH_TOKEN")
assert secret, "Set the GH_TOKEN Colab secret with access to push the branch"
askpass = base / "askpass"
askpass.write_text('#!/bin/sh\ncase "$1" in *Username*) echo x-access-token;; *) printf "%s\\n" "$GH_TOKEN";; esac\n')
askpass.chmod(0o700)
env = dict(os.environ, GH_TOKEN=secret, GIT_ASKPASS=str(askpass), GIT_TERMINAL_PROMPT="0",
           GIT_LFS_SKIP_SMUDGE="1")
if subprocess.run(["git", "lfs", "version"], capture_output=True).returncode:
    subprocess.run(["apt-get", "-qq", "update"], check=True)
    subprocess.run(["apt-get", "-qq", "install", "-y", "git-lfs"], check=True)
assert not repo.exists(), "This cell already initialized this Colab. Check the run log before starting another runner."
subprocess.run(["git", "clone", "--depth", "1", "--branch", branch,
                "https://github.com/misaya-yang/ML_Research.git", str(repo)], env=env, check=True)
subprocess.run(["git", "-C", str(repo), "lfs", "install", "--local"], env=env, check=True)
subprocess.run(["git", "-C", str(repo), "config", "user.name", "Colab night pipeline"], check=True)
subprocess.run(["git", "-C", str(repo), "config", "user.email", "misaya-yang@users.noreply.github.com"], check=True)
log = base / f"{CARD}.log"
with log.open("xb") as out:
    p = subprocess.Popen([sys.executable, "-B", str(repo / "night_pipeline.py"), "run", "--owner", CARD,
                          "--state", str(base / "work")], env=env, stdin=subprocess.DEVNULL,
                         stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
with (base / f"{CARD}-heartbeat.log").open("xb") as out:
    subprocess.Popen([sys.executable, "-B", str(repo / "night_heartbeat.py"), "--owner", CARD,
                      "--state", str(base / "work")], env=env, stdin=subprocess.DEVNULL,
                     stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
print(f"Queue {CARD} started as PID {p.pid}. Log {log}")
```

- Each verified generation block is an original exp5 128-row shard. A detached process keeps generating if the monitoring connection drops. It writes blocks on the Colab VM, and the connection transfers them on the checkpoint cadence, at task completion, and when reattaching. Recovery after reclamation reads completed blocks in `results/checkpoints/<card>/<model>/<dataset>/` and skips them. Work after the last remote checkpoint may need regeneration.
- Consumers use `results/pools/<model>/<dataset>.jsonl` only when `<dataset>.done` exists in the same commit. The marker contains the SHA-256, exact number of questions, index blocks and rows. The initial G4 Qwen 7B MATH500 cohort covers 100 of 500 questions and original sample indices 128–255. Later fallback checkpoints expand the same pool.
- The full JSONL files are Git LFS objects. Use `git lfs pull` for a consumer checkout. A replacement runner can use `GIT_LFS_SKIP_SMUDGE=1` because it restores from compressed checkpoints.
- `night_status.json` and `NIGHT_STATUS.md` identify the last data checkpoint. A status-only heartbeat updates `last_heartbeat`, utilization and VRAM every 10 minutes. The Air sends one light `colab exec` request per session on that tick. It uses the same request to sample GPU telemetry when the SSH stream lacks a fresh reading. Raw checkpoints are pushed every 30 minutes, after task completion and on the first reported stall. All pushes are fast-forward updates to this branch.
- When the pinned vLLM stack is missing, the worker tries a usable preinstalled Transformers/CUDA stack on the current answer task while installation runs. It switches after a complete block if possible. Missing runtime telemetry is recorded with its error and no guessed utilization. Three sustained low readings inform the next generation launch.
- A100 runs 4-question smoke, validates public dataset counts, generates Qwen 7B, then Qwen 1.5B. G4 finishes the existing Qwen 7B MATH500 cohort, fills more MATH500 until Qwen 1.5B starts, then generates Granite. Each card extends its last model's MATH500 pool when its main queue finishes. All rows preserve the exp5 schema.
