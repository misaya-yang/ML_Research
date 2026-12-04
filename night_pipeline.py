"""Generation, durable checkpoint transport and publishing for two Colab GPUs."""

import argparse
import base64
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
from threading import Event, Thread
import time
from types import SimpleNamespace
from zipfile import ZIP_DEFLATED, ZipFile


REPO = Path(__file__).resolve().parent
GENERATOR = Path("Claude_worksapce/a1_theory_exps")
BRANCH = "codex/night-pipeline-20261203"
BASE = "a67a4e85e7da480d46c4dbbc82f05c4084ca7ca0"
SESSIONS = {"a100": "a1-a100-std", "g4": "a1-g4"}
COUNTS = {"aime2024": 30, "aime2025-I": 15, "aime2025-II": 15, "amc23": 40, "math500": 500}
SHORT = tuple(COUNTS)[:-1]
ALL = tuple(COUNTS)
REV = {
    "Qwen/Qwen2.5-7B-Instruct": "a09a35458c702b33eeacc393d103063234e8bc28",
    "Qwen/Qwen2.5-1.5B-Instruct": "989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
    "ibm-granite/granite-3.3-8b-instruct": "51dd4bc2ade4059a6bd87649d68aa11e4fb2529b",
    "HuggingFaceH4/MATH-500": "6e4ed1a2a79af7d8630a6b768ec859cb5af4d3be",
    "Maxwell-Jia/AIME_2024": "8d88b2876a82a080e2f172cc9b25d0d9d2cb4792",
    "opencompass/AIME2025": "a6ad95f611d72cf628a80b58bd0432ef6638f958",
    "math-ai/amc23": "80815d37005feb82cd7f8fbc6901d5d3eff43057",
}
TASKS = {"a100": [("qwen7b", SHORT), ("qwen1.5b", ALL)], "g4": [("granite8b", ALL)]}
SHARD = re.compile(r"^((?:qwen7b|qwen1\.5b|granite8b)(?:-t\d+(?:\.\d+)?)?)/(aime2024|aime2025-I|aime2025-II|amc23|math500)/([a-f0-9]{20})\.b(\d+)\.jsonl\.gz$")
EVENT = "NIGHT_EVENT "
CHECKPOINT_SECONDS = 30 * 60
EXPORT_SECONDS = 120


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read(path, default=None):
    return json.loads(path.read_text()) if path.is_file() else default


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        handle.write(value if isinstance(value, bytes) else (json.dumps(value, indent=2) + "\n").encode())
        handle.flush()
        os.fsync(handle.fileno())
    temp.replace(path)


def sha(data):
    return hashlib.sha256(data).hexdigest()


@contextmanager
def locked(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def emit(kind, **data):
    print(EVENT + json.dumps(dict(kind=kind, **data)), flush=True)


def export_shard(path, key):
    data = path.read_bytes()
    digest = sha(data)
    for offset in range(0, len(data), 2300):
        emit("shard", path=key, sha256=digest, length=len(data), offset=offset,
             bytes=base64.b64encode(data[offset:offset + 2300]).decode())


class TransformersWarmup:
    """Use the existing model stack for real, seeded exp5 blocks during setup."""

    def __init__(self, model, revision, tokenizer_revision, **kwargs):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(model, revision=tokenizer_revision)
        self.tokenizer.padding_side = "left"
        if self.tokenizer.pad_token_id is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        self.backend = AutoModelForCausalLM.from_pretrained(model, revision=revision,
                                                          torch_dtype=torch.bfloat16).to("cuda").eval()

    def get_tokenizer(self):
        return self.tokenizer

    def generate(self, prompts, params, use_tqdm=False):
        from transformers import LogitsProcessor, LogitsProcessorList

        torch = self.torch
        output = []
        eos = self.backend.generation_config.eos_token_id
        end_tokens = set(eos if isinstance(eos, list) else [eos]) - {None}
        for start in range(0, len(prompts), 16):
            batch = params[start:start + 16]
            streams = [torch.Generator(device="cuda").manual_seed(item.seed) for item in batch]

            class Draw(LogitsProcessor):
                def __call__(self, _, scores):
                    picks = [torch.multinomial(row.softmax(-1), 1, generator=g)
                             for row, g in zip(scores.float(), streams)]
                    return torch.full_like(scores, -float("inf")).scatter_(1, torch.stack(picks), 0.)

            inputs = self.tokenizer(prompts[start:start + len(batch)], padding=True, add_special_tokens=False,
                                    return_tensors="pt").to("cuda")
            assert all(row.max_tokens == batch[0].max_tokens for row in batch)
            with torch.inference_mode():
                ids = self.backend.generate(**inputs, max_new_tokens=batch[0].max_tokens, do_sample=False,
                                            logits_processor=LogitsProcessorList([Draw()]),
                                            pad_token_id=self.tokenizer.pad_token_id)
            for row in ids[:, inputs.input_ids.shape[1]:].tolist():
                end = next((i for i, token in enumerate(row) if token in end_tokens), None)
                tokens = row[:end + 1] if end is not None else row
                output.append(SimpleNamespace(outputs=[SimpleNamespace(
                    token_ids=tokens, finish_reason="stop" if end is not None else "length",
                    text=self.tokenizer.decode(tokens, skip_special_tokens=True))]))
        return output


def generator(task, output):
    """Call the repository generator with its existing row format and pinned HF revisions."""
    sys.path.insert(0, str(REPO / GENERATOR))
    import datasets
    import exp5_llm_generate as gen
    warm = os.environ.get("NIGHT_TRANSFORMERS_STOP")
    if warm:
        sys.modules["vllm"] = SimpleNamespace(LLM=TransformersWarmup, SamplingParams=SimpleNamespace)
    import vllm

    datasets_load = datasets.load_dataset
    original_llm = vllm.LLM
    original_load = gen.load_problems
    original_write = gen.write_atomic

    def load_dataset(name, *args, **kwargs):
        return datasets_load(name, *args, revision=REV[name], **kwargs)

    def model(*args, **kwargs):
        revision = REV[kwargs["model"]]
        tuning = task.get("gpu_tuning", {})
        if not warm and tuning.get("max_num_seqs"):
            kwargs["max_num_seqs"] = tuning["max_num_seqs"]
        return original_llm(*args, **kwargs, revision=revision, tokenizer_revision=revision)

    def panel(name):
        items = original_load(name)
        assert len(items) == COUNTS[name]
        if task.get("selection") == "existing-math-hash":
            items = sorted(items, key=lambda row: sha(("a1-mainline-math500-v1/" + row["pid"]).encode()))
        if task.get("question_limit"):
            items = items[:task["question_limit"]]
        if task.get("pids"):  # Claude Code 2026-12-03: targeted depth on advantage-zone questions only
            wanted = set(task["pids"])
            items = [row for row in items if row["pid"] in wanted]
        return items

    def shard(path, rows):
        original_write(path, rows)
        if task["kind"] != "smoke":
            name = path.relative_to(output / "pools").as_posix()
            if os.environ.get("NIGHT_BATCH_EXPORT"):
                emit("block_written", path=name)
            else:
                export_shard(path, name)
        if warm and Path(warm).exists():
            raise SystemExit(0)

    datasets.load_dataset, vllm.LLM = load_dataset, model
    if task.get("base_model"):
        # Claude Code 2026-12-03: temperature arm. Pool tag (task["model"], e.g. qwen7b-t0.7) aliases the base
        # model's weights; every exp5 SamplingParams gets task["temperature"]. Seeds are exp5's, so draw idx at
        # T and at T=1 share a seed (common random numbers); they are separate pools, never merged.
        gen.MODELS[task["model"]] = gen.MODELS[task["base_model"]]
        temperature = float(task["temperature"])
        original_params = vllm.SamplingParams

        def params(*args, **kwargs):
            kwargs["temperature"] = temperature
            return original_params(*args, **kwargs)
        vllm.SamplingParams = params
    gen.load_problems, gen.write_atomic = panel, shard
    out = ["--out", str(output)]
    emit("fallback_started" if warm else "generator_started", task=task["name"], arguments=task,
         engine="transformers" if warm else "vllm")
    if task["kind"] == "smoke":
        sys.argv = [str(REPO / GENERATOR / "exp5_llm_generate.py"), *out, "--model", "qwen7b", "--datasets",
                    "aime2024", "--limit", "4", "--requests_per_call", "512", "--gpu_mem", "0.93"]
        gen.main()
        shards = list((output / "pools/qwen7b/aime2024").glob("*.jsonl.gz"))
        if len(shards) != 4 or any(len(gzip.decompress(p.read_bytes()).splitlines()) != 128 for p in shards):
            raise RuntimeError("Smoke did not produce four complete 128-draw blocks")
        sys.argv = [str(REPO / GENERATOR / "exp5_llm_generate.py"), *out, "--list", "--datasets", *SHORT]
        gen.main()
        emit("smoke_verified", questions=4, rows=512, dataset_counts={d: COUNTS[d] for d in SHORT})
        return
    jobs = [f"{task['model']}:{name}:b{block}" for block in task["blocks"] for name in task["datasets"]]
    memory = str(task.get("gpu_tuning", {}).get("gpu_memory_utilization", .93))
    sys.argv = [str(REPO / GENERATOR / "exp5_llm_generate.py"), *out, "--model", task["model"], "--jobs",
                ",".join(jobs), "--requests_per_call", "128" if warm else str(task.get("requests_per_call", 2048)), "--gpu_mem", memory]
    gen.main()


def gpu_info():
    row = subprocess.check_output(["nvidia-smi", "--query-gpu=uuid,name,memory.free,memory.total",
                                   "--format=csv,noheader,nounits"], text=True).strip().splitlines()
    if len(row) != 1:
        raise RuntimeError("Expected one Colab GPU")
    uuid, name, free, total = [s.strip() for s in row[0].split(",")]
    busy = subprocess.check_output(["nvidia-smi", "--query-compute-apps=pid",
                                    "--format=csv,noheader,nounits"], text=True).strip()
    return dict(uuid=uuid, gpu=name, free_mib=int(free), total_mib=int(total), busy=bool(busy))


def python_for_gpu(task_path, output):
    check = ("import torch,vllm,datasets,transformers; assert torch.cuda.is_available(); "
             "assert vllm.__version__=='0.12.0' and datasets.__version__=='4.4.1' "
             "and transformers.__version__=='4.57.3'")
    envdir = Path("/content/a1-night-vllm012")
    candidates = [Path("/content/a1-table3-uv-vllm012/bin/python"), envdir / "bin/python", Path(sys.executable)]
    for python in candidates:
        if python.is_file() and subprocess.run([python, "-c", check], capture_output=True, timeout=60).returncode == 0:
            return python
    warm_check = "import torch,datasets,transformers; assert torch.cuda.is_available()"
    warm_candidates = [Path(sys.executable), Path("/content/a1-calm-frac-py312/bin/python")]
    warm_python = next((p for p in warm_candidates if p.is_file() and subprocess.run(
        [p, "-c", warm_check], capture_output=True, timeout=35).returncode == 0), None)
    sentinel = task_path.with_name("stop-transformers")
    fallback = None
    if warm_python:
        warm_out = output.with_name("warm-smoke") if read(task_path)["kind"] == "smoke" else output
        fallback = subprocess.Popen([warm_python, "-B", Path(__file__).resolve(), "generate", task_path, warm_out],
                                    env={**os.environ, "NIGHT_TRANSFORMERS_STOP": str(sentinel),
                                         "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1"})
        emit("fallback_scheduled", python=str(warm_python))
    else:
        emit("fallback_unavailable", reason="No existing Python has importable torch, datasets, transformers and CUDA")
    try:
        return install_vllm(envdir, check)
    finally:
        if fallback:
            sentinel.touch()
            try:
                fallback.wait(timeout=90)
            except subprocess.TimeoutExpired:
                fallback.terminate()
                fallback.wait(timeout=20)


def install_vllm(envdir, check):
    uv = shutil.which("uv")
    if not uv:
        subprocess.run([sys.executable, "-m", "pip", "install", "--index-url", "https://pypi.org/simple",
                        "uv==0.9.27"], check=True, timeout=120)
        uv = shutil.which("uv")
    if not uv:
        raise RuntimeError("uv is required to make the pinned Python 3.12 environment")
    emit("setup", reason="No existing environment passed the pinned CUDA/vLLM check")
    subprocess.run([uv, "venv", "--python", "3.12", "--allow-existing", envdir], check=True, timeout=180)
    python = envdir / "bin/python"
    subprocess.run([uv, "pip", "install", "--index-url", "https://pypi.org/simple", "--python", python,
                    "-r", REPO / "requirements_colab.txt"], check=True, timeout=600)
    subprocess.run([python, "-c", check], check=True, timeout=60)
    return python


def worker_process(card, task_path, output):
    gpu = gpu_info()
    supported = "A100" in gpu["gpu"] and 38000 <= gpu["total_mib"] <= 45000 if card == "a100" else (
        "RTX PRO 6000 Blackwell" in gpu["gpu"] and gpu["total_mib"] >= 90000)
    if not supported or gpu["busy"] or gpu["free_mib"] < .93 * gpu["total_mib"]:
        raise RuntimeError(f"Wrong, occupied, or low-free-memory GPU: {gpu}")
    with locked(Path(f"/tmp/a1-table3-{gpu['uuid']}.lock")):
        emit("hardware", **gpu)
        finished = Event()

        def monitor():
            while not finished.is_set():
                try:
                    raw = subprocess.check_output(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total",
                                                  "--format=csv,noheader,nounits"], text=True, timeout=10)
                    util, used, total = map(int, raw.strip().split(","))
                    emit("gpu_telemetry", observed_utc=utc(), gpu_utilization_pct=util, memory_used_mib=used,
                         memory_total_mib=total, cuda_process=gpu_info()["busy"])
                except (OSError, ValueError, subprocess.SubprocessError):
                    pass
                finished.wait(30)

        Thread(target=monitor, daemon=True).start()
        try:
            python = python_for_gpu(task_path, output)
            env = {k: v for k, v in os.environ.items() if k not in {"GH_TOKEN", "GITHUB_TOKEN", "GIT_ASKPASS"}}
            subprocess.run([python, "-B", Path(__file__).resolve(), "generate", str(task_path), str(output)],
                           check=True, env={**env, "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1", "PYTHONUNBUFFERED": "1"})
            emit("task_complete")
        finally:
            finished.set()


def worker(card, task_path, output):
    """Reattach an SSH client to a VM-local task instead of killing it on a transport loss."""
    spec = read(task_path)
    if not re.fullmatch(r"[A-Za-z0-9.-]+", spec["name"]):
        raise ValueError("Invalid durable task name")
    state = Path("/content/night-answer-workers") / card / spec["name"]
    state.mkdir(parents=True, exist_ok=True)
    manifest = state / "spec.json"
    receipt = state / "exit.json"
    proc_file = state / "process.json"
    stdout = state / "events.log"
    durable = state / "out"
    with (state / "attach.lock").open("a") as attach:
        fcntl.flock(attach, fcntl.LOCK_EX)
        old = read(manifest)
        identity = lambda x: {k: v for k, v in x.items() if k != "gpu_tuning"}
        if old and identity(old) != identity(spec):
            raise ValueError("A durable task exists with a different frozen manifest")
        previous = read(proc_file, {})
        previous_pid = previous.get("pid")
        try:
            cmdline = Path(f"/proc/{previous_pid}/cmdline").read_bytes() if previous_pid else b""
        except FileNotFoundError:
            cmdline = b""
        alive = os.fsencode(str(receipt)) in cmdline.split(b"\0")
        exit_state = read(receipt)
        if not alive and (not exit_state or exit_state["returncode"]):
            write(manifest, spec)
            for source in (output / "pools").rglob("*.jsonl.gz"):
                dest = durable / source.relative_to(output)
                if not dest.is_file():
                    write(dest, source.read_bytes())
            if receipt.exists():
                receipt.unlink()
            with stdout.open("ab") as out:
                proc = subprocess.Popen([sys.executable, "-u", str(Path(__file__).resolve()), "worker-process",
                                         card, manifest, durable, receipt], stdin=subprocess.DEVNULL,
                                         stdout=out, stderr=subprocess.STDOUT, start_new_session=True,
                                         env={**os.environ, "NIGHT_BATCH_EXPORT": "1"})
            write(proc_file, {"pid": proc.pid})

    restored = {p.relative_to(output / "pools").as_posix() for p in (output / "pools").rglob("*.jsonl.gz")}

    def export_ready():
        if spec["kind"] == "smoke":
            return
        for path in sorted((durable / "pools").rglob("*.jsonl.gz")):
            key = path.relative_to(durable / "pools").as_posix()
            if key not in restored and SHARD.fullmatch(key):
                export_shard(path, key)
                restored.add(key)

    # Leave a short margin ahead of the publisher's 30-minute checkpoint. A
    # reattachment is itself a checkpoint trigger for any unmirrored files.
    # Claude Code 2026-12-03: mirror finished blocks to the controller every 2 minutes (was 28) so a reclaimed VM
    # loses at most ~2 minutes of verified shards; git pushes stay on the 30-minute checkpoint cadence.
    next_export = 0 if previous_pid else time.monotonic() + EXPORT_SECONDS
    with stdout.open("r", errors="replace") as events:
        while True:
            if time.monotonic() >= next_export:
                export_ready()
                next_export = time.monotonic() + EXPORT_SECONDS
            line = events.readline()
            if line:
                print(line, end="", flush=True)
                continue
            result = read(receipt)
            if result is not None:
                print(events.read(), end="", flush=True)
                export_ready()
                if result["returncode"]:
                    raise RuntimeError(result.get("reason") or "Durable GPU process failed")
                return
            time.sleep(1)


def checked_shard(key, blob):
    match = SHARD.fullmatch(key)
    if not match:
        raise ValueError(f"Unexpected or disallowed shard {key}")
    _, dataset, key_hash, block = match.groups()
    rows = [json.loads(line) for line in gzip.decompress(blob).splitlines()]
    if len(rows) != 128:
        raise ValueError("Incomplete 128-draw generation block")
    pid = rows[0]["pid"]
    if (not pid.startswith(dataset + "/") or sha(pid.encode())[:20] != key_hash
            or any(row["pid"] != pid or row["idx"] != 128 * int(block) + i or "label" not in row
                   for i, row in enumerate(rows))):
        raise ValueError(f"Invalid shard IDs or indices: {key}")
    return rows


class Store:
    def __init__(self, base, card):
        self.base = base / card
        self.card = card
        self.shards = self.base / "shards"
        self.closing = self.base / "sealed"
        self.status = self.base / "status.json"
        self.state = read(self.status, {"card": card, "finished": {}, "started": {}, "retry": 0})
        self.partial = {}

    def mark(self, **fields):
        self.state.update(updated_utc=utc(), **fields)
        write(self.status, self.state)

    def receive(self, event):
        key = event["path"]
        if not SHARD.fullmatch(key) or not 0 < event["length"] <= 2_000_000:
            raise ValueError(f"Disallowed shard stream key: {key}")
        buf = self.partial.setdefault(key, bytearray())
        if len(buf) != event["offset"]:
            raise ValueError("Stream checkpoint out of order")
        buf.extend(base64.b64decode(event["bytes"], validate=True))
        if len(buf) > event["length"]:
            raise ValueError("Oversized shard")
        if len(buf) != event["length"]:
            return False
        data = bytes(buf)
        if sha(data) != event["sha256"]:
            raise ValueError("Shard checksum mismatch")
        checked_shard(key, data)
        dest = self.shards / key
        if dest.is_file() and dest.read_bytes() != data:
            raise ValueError(f"Existing verified shard differs: {key}")
        if not dest.is_file():
            write(dest, data)
        del self.partial[key]
        return True

    def counts(self, task):
        matching = Counter()
        stems = {sha(p.encode())[:20] for p in task["pids"]} if task.get("pids") else None
        for dataset in task.get("datasets", ()):
            found = defaultdict_set(self.shards / task["model"] / dataset)
            required = set(task["blocks"])
            matching[dataset] = sum(required <= blocks for stem, blocks in found.items()
                                    if stems is None or stem in stems)
        return matching

    def finish(self, task):
        if task["kind"] != "smoke":
            actual = self.counts(task)
            expect = expected_counts(task)
            if dict(actual) != expect:
                raise ValueError(f"Incomplete finished task {task['name']}: {dict(actual)}, expected {expect}")
            # Only seal datasets with the complete defined panel; interim warm-up slices are checkpoints.
            if task.get("seal", True):
                for dataset in task["datasets"]:
                    write(self.closing / task["model"] / f"{dataset}.json", dict(model=task["model"], dataset=dataset,
                          questions=actual[dataset], blocks=task["blocks"], task=task["name"]))
        self.state["finished"][task["name"]] = utc()
        self.mark(phase="task_complete", current=task["name"], error=None)


def defaultdict_set(path):
    blocks = {}
    for p in path.glob("*.jsonl.gz"):
        stem, idx = p.name.split(".b", 1)
        blocks.setdefault(stem, set()).add(int(idx.split(".", 1)[0]))
    return blocks


def task(model, datasets, blocks=range(8), **extra):
    return dict(name=extra.pop("name", model + "-1024"), kind="generate", model=model,
                datasets=list(datasets), blocks=list(blocks), **extra)


def expected_counts(task_spec):
    if task_spec.get("pids"):
        return {d: sum(p.startswith(d + "/") for p in task_spec["pids"]) for d in task_spec["datasets"]}
    return {d: task_spec.get("question_limit", COUNTS[d]) for d in task_spec.get("datasets", ())}


# Claude Code 2026-12-03: an editable queue. The controller re-reads night_plan.json before every task, so the
# cards can be re-tilted without restarting it. Tasks listed under "superseded" are skipped (and a running one
# that is stopped on purpose is not counted as a failed retry).
PLAN = REPO / "night_plan.json"


def is_retired(card):
    return card in (read(PLAN, {}) or {}).get("retired_cards", [])


def plan_entries(card):
    plan = read(PLAN, {}) or {}
    skip = set(plan.get("superseded", {}).get(card, []))
    return [spec for spec in plan.get("cards", {}).get(card, []) if spec["name"] not in skip], skip


def zone_candidates(store, model, datasets, from_block):
    """Gated or borderline questions on this card's verified block `from_block` (frozen screen.py gate)."""
    sys.path.insert(0, str(REPO / "experiments/a1_fractional"))
    from screen import metrics, good
    picked = []
    for dataset in datasets:
        for path in sorted((store.shards / model / dataset).glob(f"*.b{from_block}.jsonl.gz")):
            rows = [json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()]
            counts = Counter(r["label"] for r in rows if r["label"] != "<none>")
            if not counts:
                continue
            x = metrics(list(counts.values()))
            if good(x) or (x["top1"] <= .40 and x["top2"] <= .50 and x["powered2"] >= .70):
                picked.append(rows[0]["pid"])
    return sorted(set(picked))


def expand(store, spec):
    """Claude Code 2026-12-03: plan entries of kind auto_depth become a pids task, frozen at first expansion so a
    controller restart re-attaches to the identical manifest."""
    if spec.get("kind") != "auto_depth":
        return dict(spec)
    frozen = store.state.setdefault("auto_depth", {})
    if spec["name"] not in frozen:
        frozen[spec["name"]] = zone_candidates(store, spec["model"], spec["datasets"], spec.get("from_block", 0))
        store.mark()
    pids = frozen[spec["name"]]
    extra = {k: v for k, v in spec.items() if k not in {"name", "kind", "model", "datasets", "blocks", "from_block"}}
    datasets = [d for d in spec["datasets"] if any(p.startswith(d + "/") for p in pids)]
    return task(spec["model"], datasets, spec["blocks"], name=spec["name"], pids=pids, seal=False, **extra)


def next_task(store, base):
    done = store.state["finished"]
    entries, _ = plan_entries(store.card)
    for spec in entries:
        if spec["name"] not in done:
            spec = expand(store, spec)
            if spec.get("pids") == []:  # nothing in or near the zone: record and move on
                done[spec["name"]] = "no-candidates " + utc()
                store.mark()
                continue
            return spec
    if store.card == "a100" and "a100-smoke" not in done:
        return dict(name="a100-smoke", kind="smoke")
    if store.card == "g4" and "qwen7b-math500-existing-100x128" not in done:
        return task("qwen7b", ["math500"], [1], name="qwen7b-math500-existing-100x128", question_limit=100,
                    selection="existing-math-hash")
    for model, datasets in TASKS[store.card]:
        pending = task(model, datasets)
        if pending["name"] not in done:
            if store.card == "g4":
                peer = read(base / "a100/status.json", None)
                if peer is None:
                    peer = read(REPO / "night_status.json", {}).get("cards", {}).get("a100", {})
                a100 = peer.get("started", {})
                if "qwen1.5b-1024" not in a100:
                    # Keep the G4 busy on the prior MATH500 model while the A100 completes its predecessor.
                    step = int(store.state.get("waiting_round", 0))
                    blocks = [1] if step == 0 else range(step + 1)
                    return task("qwen7b", ["math500"], blocks, name=f"g4-waiting-math-{step}")
            return pending
    model = TASKS[store.card][-1][0]
    block = int(store.state.get("fallback_block", 8))
    return task(model, ["math500"], range(block + 1), name=f"{model}-math500-plus-b{block}")


BOOT = '''
import base64,hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
wire=json.load(sys.stdin); root=Path('/content')/wire['namespace']; root.mkdir()
data=base64.b64decode(wire['zip'],validate=True)
assert hashlib.sha256(data).hexdigest()==wire['sha256']
with zipfile.ZipFile(io.BytesIO(data)) as z:z.extractall(root)
subprocess.run([sys.executable,'-B',root/'night_pipeline.py','worker',wire['card'],root/'task.json',root/'out'],check=True)
'''


def bundle(store, task_spec):
    stream = io.BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        for rel in ("night_pipeline.py", "requirements_colab.txt", GENERATOR / "exp5_llm_generate.py",
                    GENERATOR / "answer_label.py"):
            archive.write(REPO / rel, str(rel))
        tuning = read(store.base / "gpu_tuning.json", {})
        archive.writestr("task.json", json.dumps({**task_spec, "gpu_tuning": tuning}))
        for dataset in task_spec.get("datasets", ()):
            for src in (store.shards / task_spec["model"] / dataset).glob("*.jsonl.gz"):
                key = src.relative_to(store.shards).as_posix()
                if int(SHARD.fullmatch(key)[4]) in task_spec["blocks"]:
                    archive.write(src, f"out/pools/{key}")
    return stream.getvalue()


def run_task(store, task_spec, direct):
    root = store.base / "attempts" / f"{time.time_ns()}"
    root.mkdir(parents=True)
    package = bundle(store, task_spec)
    target = "night-" + store.card + "-" + root.name
    if direct:
        with ZipFile(io.BytesIO(package)) as archive:
            archive.extractall(root)
        command = [sys.executable, "-B", root / "night_pipeline.py", "worker", store.card, root / "task.json", root / "out"]
        payload = None
    else:
        cli = Path.home() / ".local/bin/colab"
        command = [cli, "ssh", "-s", SESSIONS[store.card], "--", "python", "-u", "-c", BOOT]
        payload = json.dumps({"card": store.card, "namespace": target, "zip": base64.b64encode(package).decode(),
                              "sha256": sha(package)})
    store.partial.clear()
    expect = expected_counts(task_spec)
    store.mark(phase="connecting", current=task_spec["name"], done_questions=sum(store.counts(task_spec).values()),
               total_questions=sum(expect.values()) or 4, dataset_counts=dict(store.counts(task_spec)),
               error=None, last_progress_utc=utc())
    complete = False
    received_blocks = 0
    store.last_received = 0
    last_display = 0.0
    with (root / "run.log").open("w", buffering=1) as log:
        with subprocess.Popen(command, stdin=subprocess.PIPE if payload else subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1) as proc:
            if payload:
                proc.stdin.write(payload)
                proc.stdin.close()
            for line in proc.stdout:
                if not line.startswith(EVENT):
                    log.write(line)
                    continue
                e = json.loads(line.removeprefix(EVENT))
                if e["kind"] == "shard":
                    if store.receive(e):
                        received_blocks += 1
                        store.last_received = received_blocks
                        if time.monotonic() - last_display >= 2:
                            counts = store.counts(task_spec)
                            store.mark(done_questions=sum(counts.values()), dataset_counts=dict(counts),
                                       verified_new_blocks=received_blocks, last_progress_utc=utc())
                            last_display = time.monotonic()
                else:
                    log.write(line)
                    if e["kind"] == "generator_started":
                        store.state["started"].setdefault(task_spec["name"], utc())
                        store.mark(phase="running", last_progress_utc=utc())
                    if e["kind"] == "setup":
                        store.mark(phase="preparing_dependencies", error=e["reason"], last_progress_utc=utc())
                    if e["kind"] in {"fallback_scheduled", "fallback_started"}:
                        store.mark(phase="transformers_fallback", fallback=e, last_progress_utc=utc())
                    if e["kind"] == "fallback_unavailable":
                        store.mark(fallback=e)
                    if e["kind"] == "block_written":
                        store.mark(last_progress_utc=utc())
                    if e["kind"] == "hardware":
                        store.mark(hardware=e, last_progress_utc=utc())
                    if e["kind"] == "smoke_verified":
                        store.mark(done_questions=4, dataset_counts=e["dataset_counts"], last_progress_utc=utc())
                    complete = complete or e["kind"] == "task_complete"
            code = proc.wait()
    if code or not complete or store.partial:
        detail = (root / "run.log").read_text(errors="replace").splitlines()[-1:]
        raise RuntimeError(f"Colab exit {code}. {' '.join(detail)[:480]}")
    if task_spec["kind"] != "smoke":
        counts = store.counts(task_spec)
        store.mark(done_questions=sum(counts.values()), dataset_counts=dict(counts), verified_new_blocks=received_blocks)
    store.finish(task_spec)


def absorb_old_g4(store, legacy):
    """Mirror the pre-existing G4 stream through completion. Never stop its GPU worker."""
    data = legacy / "answers/pools/qwen7b/math500"
    while True:
        for path in data.glob("*.jsonl.gz"):
            key = "qwen7b/math500/" + path.name
            dest = store.shards / key
            if not dest.is_file():
                raw = path.read_bytes()
                checked_shard(key, raw)
                write(dest, raw)
        completed = len(list((store.shards / "qwen7b/math500").glob("*.b1.jsonl.gz")))
        old = read(legacy / "status.json", {})
        store.mark(phase="running_existing", current="qwen7b-math500-existing-100x128", done_questions=completed,
                   total_questions=100, error=old.get("reason"), next_task="Qwen 7B MATH500 expansion, then Granite when A100 Qwen 1.5B starts",
                   last_progress_utc=utc() if completed != store.state.get("done_questions") else store.state.get("last_progress_utc", utc()))
        if completed == 100 and old.get("phase") in {"answer_pool_complete_screening", "complete"}:
            # The CUDA process is already done. Only retire our previous local screening bridge if still present.
            pid = int((legacy / "dispatch.pid").read_text())
            ps = subprocess.run(["/bin/ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True)
            if str(legacy / "launch.py") in ps.stdout and old.get("phase") == "answer_pool_complete_screening":
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
            store.finish(task("qwen7b", ["math500"], [1], name="qwen7b-math500-existing-100x128", question_limit=100))
            return
        if old.get("phase") in {"incomplete", "session_disconnected"}:
            store.mark(phase="resuming_existing", error=f"Previous G4 generation stopped at {completed}/100: {old.get('reason')}")
            return
        time.sleep(4)


def gpu_queue(base, card, direct=False, smoke_log=None, legacy=None):
    store = Store(base, card)
    with locked(store.base / "queue.lock"):
        if is_retired(card):
            store.mark(phase="retired", current=None, next_task=None, error=None)
            return
        if smoke_log and "a100-smoke" not in store.state["finished"]:
            smoke_started = store.state.get("last_progress_utc", utc())
            for _ in range(180):
                text = smoke_log.read_text(errors="replace") if smoke_log.is_file() else ""
                store.mark(phase="smoke", current="a100-smoke", done_questions=0, total_questions=4,
                           next_task="qwen7b-1024", last_progress_utc=smoke_started)
                if "NIGHT_SMOKE_DONE 4 512" in text:
                    store.state["started"]["a100-smoke"] = utc()
                    store.mark(done_questions=4, dataset_counts={d: COUNTS[d] for d in SHORT})
                    store.finish(dict(name="a100-smoke", kind="smoke"))
                    break
                if "Traceback" in text or "RuntimeError:" in text or "HTTP 429" in text:
                    break
                time.sleep(4)
        if legacy and "qwen7b-math500-existing-100x128" not in store.state["finished"]:
            absorb_old_g4(store, legacy)
        while not is_retired(card):
            spec = next_task(store, base)
            store.mark(next_task=next_label(store, spec), error=None)
            try:
                run_task(store, spec, direct)
            except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
                # Claude Code 2026-12-03: a deliberate stop (task listed as superseded in night_plan.json) or an
                # attempt that delivered verified blocks before a transport drop is not a failure of the card.
                if spec["name"] in plan_entries(card)[1]:
                    store.mark(phase="superseded", error=f"{spec['name']} superseded by night_plan.json", retry=0)
                    continue
                progressed = getattr(store, "last_received", 0) > 0
                tries = 1 if progressed else store.state.get("retry", 0) + 1
                fails = store.state.get("task_fails", {})
                fails[spec["name"]] = 0 if progressed else fails.get(spec["name"], 0) + 1
                store.state["task_fails"] = fails
                store.mark(phase="retry_wait", error=str(error), retry=tries)
                if tries >= 6:
                    store.mark(phase="waiting_for_replacement", error=str(error))
                    return
                if fails[spec["name"]] >= 3 and any(s["name"] == spec["name"] for s in plan_entries(card)[0]):
                    # Skip a plan task that keeps failing without progress, so the card moves on.
                    store.state["finished"][spec["name"]] = "skipped-after-3-failures " + utc()
                    store.mark(error=f"skipped {spec['name']} after 3 failures: {error}")
                time.sleep(20 * min(tries, 3))
            else:
                if "-plus-b" in spec["name"]:
                    store.state["fallback_block"] = spec["blocks"][-1] + 1
                if spec["name"].startswith("g4-waiting-"):
                    store.state["waiting_round"] = store.state.get("waiting_round", 0) + 1
                store.mark(retry=0)
        store.mark(phase="retired", current=None, next_task=None, error=None)


def next_label(store, current):
    entries, _ = plan_entries(store.card)
    names = [s["name"] for s in entries if s["name"] not in store.state["finished"]]
    if current["name"] in names:
        later = names[names.index(current["name"]) + 1:]
        return later[0] if later else "plan exhausted: original Codex queue"
    if store.card == "a100" and current["name"] in {"a100-smoke", "qwen7b-1024"}:
        return "qwen7b-1024" if current["name"] == "a100-smoke" else "qwen1.5b-1024"
    if store.card == "g4" and current["name"].startswith("g4-waiting-"):
        return "granite8b-1024 after A100 Qwen 1.5B starts"
    return "MATH500 continuation"


def git(*args, env=None, input=None):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True, env=env,
                          input=input, check=True, timeout=480).stdout.strip()


def get_base():
    ref = f"refs/heads/{BRANCH}"
    found = subprocess.run(["git", "-C", REPO, "ls-remote", "--exit-code", "--heads", "origin", ref],
                           capture_output=True, text=True, timeout=45)
    if found.returncode == 2:
        return BASE
    found.check_returncode()
    git("fetch", "--quiet", "--no-tags", "origin", ref)
    return git("rev-parse", "FETCH_HEAD")


def json_at(commit, path):
    try:
        return json.loads(git("show", f"{commit}:{path}"))
    except subprocess.CalledProcessError:
        return None


def materialize(seal, shards, dest):
    target = seal["dataset"]
    model = seal["model"]
    blocks = set(seal["blocks"])
    expected = seal["questions"]
    found = defaultdict_set(shards / model / target)
    required = sorted(stem for stem, saved in found.items() if blocks <= saved)
    if len(required) != expected:
        raise ValueError(f"Cannot publish {model}/{target}: {len(required)} complete question IDs, expected {expected}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    rows = 0
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as out:
        temp = Path(out.name)
        for stem in required:
            for block in sorted(blocks):
                source = shards / model / target / f"{stem}.b{block}.jsonl.gz"
                for line in gzip.decompress(source.read_bytes()).splitlines(keepends=True):
                    out.write(line)
                    digest.update(line)
                    rows += 1
        out.flush()
        os.fsync(out.fileno())
    if rows != expected * len(blocks) * 128:
        temp.unlink()
        raise ValueError(f"Canonical row count failed for {model}/{target}")
    temp.replace(dest)
    write(dest.with_suffix(".done"), {**seal, "rows": rows, "rows_per_question": 128 * len(blocks),
                                     "dataset_size": COUNTS[target], "sha256": digest.hexdigest()})


def copy_checkpoints(base, owners, previous, prior_commit):
    paths = []
    seals = dict(previous.get("pools", {}))
    # Paths that were already committed are immutable. Compare the tracked existence, not a local cache file.
    seen = set(git("ls-tree", "-r", "--name-only", prior_commit, "results/checkpoints").splitlines())
    for card in owners:
        directory = base / card
        for src in sorted((directory / "shards").rglob("*.jsonl.gz")):
            key = src.relative_to(directory / "shards").as_posix()
            if not SHARD.fullmatch(key):
                raise ValueError(f"Unexpected shard: {key}")
            relative = f"results/checkpoints/{card}/{key}"
            if relative not in seen:
                dest = REPO / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not dest.is_file():
                    try:
                        os.link(src, dest)
                    except OSError:
                        shutil.copyfile(src, dest)
                paths.append(relative)
        for seal_path in sorted((directory / "sealed").glob("*/*.json")):
            seal = read(seal_path)
            address = f"{seal['model']}/{seal['dataset']}"
            if seals.get(address) == seal:
                continue
            old = seals.get(address)
            if old and (seal["questions"] < old["questions"] or not set(old["blocks"]) <= set(seal["blocks"])):
                raise RuntimeError(f"Refusing to shrink the published complete pool: {address}")
            dest = REPO / "results/pools" / f"{address}.jsonl"
            materialize(seal, directory / "shards", dest)
            paths += [str(dest.relative_to(REPO)), str(dest.with_suffix(".done").relative_to(REPO))]
            seals[address] = seal
    return paths, seals


def card_status(base, card, previous):
    state = read(base / card / "status.json", previous)
    if not state:
        return dict(card=card, phase="waiting", current=None, done_questions=0, total_questions=0,
                    error=None, retry=0, next_task=None, finished={}, started={})
    state = dict(state)
    stamp = state.get("last_progress_utc") or state.get("updated_utc")
    age = (datetime.now(timezone.utc) - datetime.fromisoformat(stamp)).total_seconds() if stamp else 0
    if age >= 900 and state.get("phase") not in {"task_complete", "retired"}:
        state["stalled_minutes"] = int(age // 60)
        state["stalled_reason"] = state.get("error") or f"No new verified shard during {state.get('phase')}"
    return state


def status_markdown(header):
    rows = ["# Colab answer-pool generation", ""]
    note = (read(PLAN, {}) or {}).get("note")
    if note:  # Claude Code 2026-12-03: change log for other agents; lives in night_plan.json
        rows += [line for line in note] + [""]
    rows += [f"Checkpoint UTC {header['checkpoint_utc']}", f"Data commit `{header['checkpoint_commit']}`", ""]
    for card, s in header["cards"].items():
        gpu = s.get("gpu_utilization_pct")
        rows += [f"## {'A100 40GB' if card == 'a100' else 'G4 96GB'}", "",
                 f"- Current task `{s.get('current') or 'waiting'}` · {s.get('phase')}",
                 f"- Questions {s.get('done_questions', 0)}/{s.get('total_questions', 0)}",
                 f"- Last checkpoint UTC {s.get('checkpoint_utc', 'pending')} · `{s.get('checkpoint_commit', 'pending')}`",
                 f"- GPU heartbeat {s.get('last_heartbeat', 'pending')} · {'unavailable' if gpu is None else f'{gpu}% GPU'}",
                 f"- Retries {s.get('retry', 0)} · {s.get('stalled_reason') or s.get('error') or 'No reported error'}",
                 f"- Next `{s.get('next_task') or 'waiting'}`", ""]
    return ("\n".join(rows) + "\n").encode()


def checkpoint(base, owners):
    prior_commit = get_base()
    previous = json_at(prior_commit, "night_status.json") or {}
    cards = {card: card_status(base, card, previous.get("cards", {}).get(card)) if card in owners
             else previous.get("cards", {}).get(card) or card_status(base, card, None) for card in SESSIONS}
    paths, seals = copy_checkpoints(base, owners, previous, prior_commit)
    files = ["night_pipeline.py", "requirements_colab.txt", "RUNBOOK_COLAB.md", ".gitattributes"]
    files += [f for f in ("night_plan.json", "night_heartbeat.py") if (REPO / f).is_file()]
    if "colab_night_protocol" not in previous or len(owners) == 2:
        paths += files
    with tempfile.TemporaryDirectory(prefix="night-index-") as directory:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(directory) / "index")}
        git("read-tree", prior_commit, env=env)
        for start in range(0, len(paths), 120):
            git("add", "-f", "--", *paths[start:start+120], env=env)
        if any(path.endswith(".jsonl") for path in paths):
            for path in paths:
                if path.endswith(".jsonl") and not git("show", ":" + path, env=env).startswith("version https://git-lfs.github.com/spec/v1"):
                    raise RuntimeError("Git LFS did not filter the canonical pool; checkpoint withheld")
        tree = git("write-tree", env=env)
        data_commit = git("commit-tree", tree, "-p", prior_commit, "-m", "Checkpoint Colab answer shards", env=env)
        stamp = utc()
        for card in owners:
            cards[card].update(checkpoint_utc=stamp, checkpoint_commit=data_commit)
        status = dict(colab_night_protocol=1, checkpoint_utc=stamp, checkpoint_commit=data_commit,
                      source_commit=BASE, cards=cards, pools=seals)
        write(REPO / "night_status.json", status)
        write(REPO / "NIGHT_STATUS.md", status_markdown(status))
        git("add", "-f", "--", "night_status.json", "NIGHT_STATUS.md", env=env)
        tree = git("write-tree", env=env)
        tip = git("commit-tree", tree, "-p", data_commit, "-m", "Update Colab night status", env=env)
        git("push", "origin", f"{tip}:refs/heads/{BRANCH}")
    write(base / "published.json", {"commit": tip, **status})
    return tip


def restore(base, card):
    state = read(REPO / "night_status.json", {})
    out = base / card
    if not (out / "status.json").exists() and card in state.get("cards", {}):
        write(out / "status.json", state["cards"][card])
    for p in (REPO / "results/checkpoints" / card).rglob("*.jsonl.gz"):
        key = p.relative_to(REPO / "results/checkpoints" / card).as_posix()
        dest = out / "shards" / key
        if not dest.is_file():
            data = p.read_bytes()
            checked_shard(key, data)
            write(dest, data)


def publish_loop(base, owners):
    with locked(base / "publish.lock"):
        prior = read(base / "published.json", {})
        while True:
            now = datetime.now(timezone.utc)
            last = prior.get("checkpoint_utc")
            states = {card: card_status(base, card, None) for card in owners}
            done = any(states[card].get("finished", {}) != prior.get("cards", {}).get(card, {}).get("finished", {})
                       for card in owners)
            newly_stalled = any(bool(states[card].get("stalled_reason")) and
                                not prior.get("cards", {}).get(card, {}).get("stalled_reason") for card in owners)
            if not last or done or newly_stalled or (now - datetime.fromisoformat(last)).total_seconds() >= CHECKPOINT_SECONDS:
                try:
                    print("PUSHED", checkpoint(base, owners), flush=True)
                    prior = read(base / "published.json", {})
                except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
                    # A rejected non-fast-forward is retried from the new remote tip without discarding a shard.
                    detail = getattr(error, "stderr", None) or str(error)
                    write(base / "publish-error.json", {"utc": utc(), "error": detail[-1000:]})
                    print("CHECKPOINT_RETRY", detail[-500:], flush=True)
                    time.sleep(20)
            time.sleep(12)


def run_all(base, owner, smoke_log, legacy):
    cards = list(SESSIONS) if owner == "air" else [owner]
    for card in cards:
        restore(base, card)
    with ThreadPoolExecutor(max_workers=len(cards) + 1) as workers:
        try:
            for card in cards:
                workers.submit(gpu_queue, base, card, owner != "air", smoke_log if card == "a100" else None,
                               legacy if card == "g4" else None)
            publish_loop(base, cards)
        finally:
            workers.shutdown(wait=False, cancel_futures=True)


def main():
    if sys.argv[1] == "worker":
        worker(sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]))
        return
    if sys.argv[1] == "worker-process":
        receipt = Path(sys.argv[5])
        try:
            worker_process(sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]))
        except BaseException as error:
            write(receipt, {"returncode": 1, "reason": str(error)})
            raise
        else:
            write(receipt, {"returncode": 0})
        return
    if sys.argv[1] == "generate":
        generator(read(Path(sys.argv[2])), Path(sys.argv[3]))
        return
    if sys.argv[1] == "card-only":
        base, card = Path(sys.argv[2]), sys.argv[3]
        restore(base, card)
        gpu_queue(base, card, direct=sys.argv[4] == "local")
        return
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("run", "checkpoint"))
    parser.add_argument("--owner", choices=("air", "a100", "g4"), default="air")
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--smoke-log", type=Path)
    parser.add_argument("--legacy-g4", type=Path)
    a = parser.parse_args()
    if a.action == "checkpoint":
        print(checkpoint(a.state, list(SESSIONS) if a.owner == "air" else [a.owner]))
    else:
        run_all(a.state, a.owner, a.smoke_log, a.legacy_g4)


if __name__ == "__main__":
    main()
