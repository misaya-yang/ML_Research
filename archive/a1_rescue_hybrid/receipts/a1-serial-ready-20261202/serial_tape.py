"""Single-writer width-one collector. Executed as ready_worker.py inside the public payload."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import uuid


CAP = 32
SCHEMA = "a1-development-serial-v1"


def encoded(x):
    return (json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, data):
    """Atomically publish bytes on the same filesystem, including a durable directory entry."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        tmp = Path(handle.name)
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.replace(tmp, path)
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        tmp.unlink(missing_ok=True)


def immutable(path, data):
    if path.is_file():
        if path.read_bytes() != data:
            raise ValueError(f"Conflicting evidence at {path.name}")
    else:
        atomic(path, data)


def ticks():
    return {"utc_unix_ns": time.time_ns(), "monotonic_ns": time.monotonic_ns()}


def timed(fn):
    start = ticks()
    value = fn()
    end = ticks()
    elapsed = end["monotonic_ns"] - start["monotonic_ns"]
    if elapsed < 0:
        raise ValueError("Monotonic clock moved backwards")
    return value, {"start": start, "end": end, "duration_ns": elapsed}


def charge(spec, index, pid, kind):
    cfg = spec["config"]
    warm = kind == "warmup"
    return {"kind": kind, "pid": pid, "sample_idx": index,
            "generator_pid": ("warm/" + pid) if warm else (f"timing/{pid}/0"),
            "max_tokens": 1 if warm else cfg["max_tokens"],
            "prompt_text_sha256": spec["prompt_text_sha256"][pid]}


def validate_row(row, spec, last_boxed, seed_for):
    kind = row["kind"]
    pid = row["pid"]
    i = row["sample_idx"]
    if (kind not in ("warmup", "research") or pid not in spec["ids"] or
            type(i) is not int or not 0 <= i < (1 if kind == "warmup" else CAP)):
        raise ValueError("Invalid request identity or index")
    expected = charge(spec, i, pid, kind)
    if any(row.get(k) != v for k, v in expected.items()):
        raise ValueError("Unexpected generation identity, limit or prompt")
    if row["seed"] != seed_for(spec["config"]["model_revision"], "timing", row["generator_pid"], i):
        raise ValueError("Generator seed mismatch")
    if (not isinstance(row["raw_output"], str) or row["finish_reason"] not in ("stop", "length") or
            type(row["n_tokens"]) is not int or not 0 <= row["n_tokens"] <= expected["max_tokens"] or
            type(row["prompt_len"]) is not int or row["prompt_len"] < 1 or
            not re.fullmatch("[0-9a-f]{64}", row["prompt_ids_sha256"])):
        raise ValueError("Malformed native generation receipt")
    if row["output_sha256"] != sha(row["raw_output"].encode()) or row["answer"] != last_boxed(row["raw_output"]):
        raise ValueError("Decoded text hash or boxed answer mismatch")
    if row["duration_ns"] != row["end"]["monotonic_ns"] - row["start"]["monotonic_ns"] or row["duration_ns"] < 0:
        raise ValueError("Duration does not match the monotonic request interval")
    if not all(type(row[t][k]) is int for t in ("start", "end") for k in ("utc_unix_ns", "monotonic_ns")):
        raise ValueError("Missing clock fields")


class Journal:
    """Each durable intent may consume one physical call. An unresolved intent is never retried."""
    def __init__(self, path):
        self.path = path
        self.receipts = []
        self.pending = None
        if path.exists():
            with path.open("rb") as src:
                for line in src:
                    if not line.endswith(b"\n"):
                        raise ValueError("Torn journal; possible charged request; no automatic retry")
                    self.observe(json.loads(line))

    def observe(self, event):
        if event["event"] == "intent" and self.pending is None and event["seq"] == len(self.receipts):
            self.pending = event
        elif (event["event"] == "done" and self.pending and
              event["seq"] == self.pending["seq"] and
              all(event["row"].get(k) == v for k, v in self.pending["identity"].items())):
            self.receipts.append(event["row"])
            self.pending = None
        else:
            raise ValueError("Ambiguous or out-of-order journal; no automatic retry")

    def write(self, event):
        with self.path.open("ab") as f:
            f.write(encoded(event))
            f.flush()
            os.fsync(f.fileno())
        self.observe(event)

    def invoke(self, identity, fn, prepare):
        seq = len(self.receipts)
        self.write({"event": "intent", "seq": seq, "identity": identity, "at": ticks()})
        value, times = timed(fn)
        row = {**identity, **times, **prepare(value)}
        self.write({"event": "done", "seq": seq, "row": row})
        return value


def validate_task(part, spec, last_boxed, seed_for):
    pid, rows = part["pid"], part["receipts"]
    research = []
    warmed = set()
    prompt = set()
    for row in rows:
        validate_row(row, spec, last_boxed, seed_for)
        if row["pid"] != pid:
            raise ValueError("Mixed problem receipts")
        prompt.add((row["prompt_len"], row["prompt_ids_sha256"]))
        session = row["session"]
        if row["kind"] == "warmup":
            if session in warmed:
                raise ValueError("Duplicate warmup in one invocation")
            warmed.add(session)
        elif session not in warmed:
            raise ValueError("Research request without a preceding session warmup")
        else:
            research.append(row["sample_idx"])
    if research != list(range(CAP)) or len(prompt) != 1:
        raise ValueError("Incomplete tape, duplicate index or changing native prompt")
    return rows


def collect(spec, questions, identity, store, make_generator, hardware, last_boxed, seed_for,
            export, resume=False, after_request=None, mirrored=None):
    if (spec["schema"] != SCHEMA or spec["width"] != 1 or spec["raw_per_task"] != CAP or
            not spec["ids"] or len(set(spec["ids"])) != len(spec["ids"]) or
            set(questions) != set(spec["ids"]) or set(spec["prompt_text_sha256"]) != set(questions)):
        raise ValueError("Manifest is not a width-one ordered development tape")
    for pid, q in questions.items():
        if sha((q + spec["config"]["answer_suffix"]).encode()) != spec["prompt_text_sha256"][pid]:
            raise ValueError("Prompt text does not match the manifest")
    full_id = {**identity, "manifest_sha256": sha(encoded(spec))}
    if resume and not (store / "identity.json").exists():
        raise RuntimeError("Prior VM journal absent; earlier charges unknown; no automatic restart")
    store.mkdir(parents=True, exist_ok=True)
    with (store / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        old_identity = (store / "identity.json").exists()
        immutable(store / "identity.json", encoded(full_id))
        journal_path = store / "journal.jsonl"
        if not journal_path.exists():
            if resume or old_identity:
                raise RuntimeError("Journal missing from existing run; earlier charges unknown")
            immutable(journal_path, b"")
        journal = Journal(journal_path)
        if journal.pending:
            raise RuntimeError("Unresolved possibly charged intent; evidence preserved; no automatic retry: " +
                               json.dumps(journal.pending["identity"], ensure_ascii=False))
        rows = {pid: [] for pid in spec["ids"]}
        for row in journal.receipts:
            if row["kind"] != "initialization":
                validate_row(row, spec, last_boxed, seed_for)
                rows[row["pid"]].append(row)
        # The workstation may know more than a rolled-back or wrong VM.
        # Compare all known complete tasks before initializing a model or making a request.
        for key, expected_sha in (mirrored or {}).items():
            if not re.fullmatch(r"task-(0|[1-9][0-9]*)", key):
                raise ValueError("Unexpected mirrored task identity")
            pos = int(key[5:])
            if pos >= len(spec["ids"]):
                raise ValueError("Mirrored task outside manifest")
            pid = spec["ids"][pos]
            known = {**full_id, "pid": pid, "receipts": rows[pid]}
            validate_task(known, spec, last_boxed, seed_for)
            if sha(encoded(known)) != expected_sha:
                raise ValueError("Local and VM checkpoint conflict; no new requests")
        parts = []
        generator = None
        session = uuid.uuid4().hex
        for pos, pid in enumerate(spec["ids"]):
            done = [r["sample_idx"] for r in rows[pid] if r["kind"] == "research"]
            if done != list(range(len(done))) or len(done) > CAP:
                raise ValueError("Partial tape has a hole, duplicate or excess index")
            if len(done) < CAP:
                if generator is None:
                    info = hardware()
                    generator = journal.invoke({"kind": "initialization", "session": session},
                                               lambda: make_generator(spec["config"]), lambda _: {"hardware": info})
                def request(kind, i):
                    ident = {**charge(spec, i, pid, kind), "session": session}
                    def generate():
                        return generator(ident["generator_pid"], questions[pid], [i], ident["max_tokens"], "timing")
                    def parse(native):
                        if (len(native) != 1 or native[0]["pid"] != ident["generator_pid"] or
                                native[0]["sample_idx"] != i):
                            raise ValueError("Native width, identity or seed index mismatch")
                        record = dict(native[0])
                        del record["pid"], record["sample_idx"]
                        record["output_sha256"] = sha(record["raw_output"].encode())
                        record["answer"] = last_boxed(record["raw_output"])
                        return record
                    journal.invoke(ident, generate, parse)
                    row = journal.receipts[-1]
                    validate_row(row, spec, last_boxed, seed_for)
                    rows[pid].append(row)
                    if after_request:
                        after_request(row)
                request("warmup", 0)
                for index in range(len(done), CAP):
                    request("research", index)
            part = {**full_id, "pid": pid, "receipts": rows[pid]}
            validate_task(part, spec, last_boxed, seed_for)
            blob = encoded(part)
            export(f"task-{pos}", blob)
            parts.append({"pid": pid, "key": f"task-{pos}", "sha256": sha(blob)})
        result = {**full_id, "tasks": parts,
                  "initializations": [r for r in journal.receipts if r["kind"] == "initialization"]}
        export("result", encoded(result))
        return result


def run_job(job):
    # Heavy model libraries are imported only by the official production generator.
    import pool
    from boxed import last_boxed
    base = Path(__file__).resolve().parent
    spec = json.loads((base / "serial_manifest.json").read_bytes())
    q = json.loads((base / "questions.json").read_bytes())
    nonce = job["nonce"]
    if not re.fullmatch("[0-9a-f]{32}", nonce) or not re.fullmatch("[0-9a-f]{64}", job["bundle_sha256"]):
        raise ValueError("Invalid run identity")
    store = Path("/content/a1-serial-tapes") / nonce
    public = Path(job["public_dir"])
    index_file = public / f"a1-serial-{nonce}-index.json"
    index = json.loads(index_file.read_bytes()) if index_file.exists() else {}
    def export(key, data):
        h = sha(data)
        immutable(public / f"a1-{nonce}-{h}.bin", data)
        index[key] = h
        atomic(index_file, encoded(index))
        print(f"A1SERIAL {nonce} {key} {h}", flush=True)
    try:
        collect(spec, q, {"nonce": nonce, "bundle_sha256": job["bundle_sha256"]}, store,
                pool.make_generator, pool.hardware, last_boxed, pool.seed_for, export, resume=job["resume"],
                mirrored=job.get("mirrored"))
    except BlockingIOError:
        raise  # Another writer owns this VM journal.
    except BaseException:
        # Exception paths retain every completed row plus any unresolved intent.
        # A hard VM loss can still destroy the last not-yet-mirrored task.
        log = store / "journal.jsonl"
        if log.is_file():
            data = log.read_bytes()
            export("partial-" + sha(data), data)
        raise
    print(f"A1SERIALDONE {nonce}", flush=True)


if __name__ == "__main__":
    run_job(json.loads(Path(sys.argv[1]).read_text()))
