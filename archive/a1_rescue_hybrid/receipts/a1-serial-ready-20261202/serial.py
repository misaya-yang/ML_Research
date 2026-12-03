"""Prepare a development plan, collect on an existing A100 after approval, or replay locally."""
import argparse
from collections import defaultdict
from contextlib import contextmanager
import fcntl
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid
import zipfile

from serial_tape import CAP, SCHEMA, encoded, immutable, sha, validate_task


HERE = Path(__file__).resolve().parent
DEFAULT_SOURCE = HERE.parents[3] / "ICML_2027"
PUBLIC_ZIP = "results/local_runs/a1-colab-prep-20261202/a1-colab.zip"
PUBLIC_SHA = "72b4f15325381d22e23d5d3096e58f2aa1f7dae12da90554825c7985431fb797"
READY_SHA = "f7ec8c33cdf987d97bb31de32d9d8918c351d593cdb51362f36ac7a174d015a6"
KERNELS = ("pool.py", "boxed.py", "live.py", "power_prefix.py", "exact_blocks.py")
EXTRAS = b"mistral-common[hf-hub]==1.9.0\nhuggingface-hub==0.36.2\n"


def public(source):
    data = (source / PUBLIC_ZIP).read_bytes()
    if sha(data) != PUBLIC_SHA:
        raise ValueError("Wrong frozen public archive")
    return zipfile.ZipFile(io.BytesIO(data))


def development(panel, ids):
    if (not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids)
            or len(set(ids)) != len(ids) or not set(ids) <= set(panel["development"])
            or set(ids) & set(panel["reserve"])):
        raise ValueError("Supply a nonempty ordered list of unique development IDs, disjoint from reserve")
    return ids


def select(source, shard, count):
    with public(source) as old:
        panel = json.loads(old.read("panel.json"))
    n = len(panel["development"])
    if not 0 <= shard < shard + count <= (n + 3) // 4:
        raise ValueError("Shard indices must fit the public four-problem development plan")
    return development(panel, panel["development"][4*shard:4*(shard+count)])


def parts(source, ids):
    with public(source) as old:
        panel_data = old.read("panel.json")
        panel = json.loads(panel_data)
        development(panel, ids)
        question_data = old.read("questions.json")
        questions = json.loads(question_data)
        # Only these public prompts enter the upload. No prior output, score or gold enters the archive.
        selected = {pid: questions[pid] for pid in ids}
        config = {k: panel[k] for k in ("model", "model_revision", "answer_suffix", "max_tokens",
                                        "vllm", "transformers", "data", "revision")}
        members = {name: old.read(name) for name in KERNELS}
        members["requirements.txt"] = old.read("requirements.txt") + EXTRAS
    spec = {"schema": SCHEMA, "ids": ids, "raw_per_task": CAP, "width": 1, "replicate": 0,
            "config": config, "seed_stage": "timing", "frozen_archive_sha256": PUBLIC_SHA,
            "frozen_panel_sha256": sha(panel_data), "frozen_questions_sha256": sha(question_data),
            "prompt_text_sha256": {pid: sha((text + config["answer_suffix"]).encode()) for pid, text in selected.items()}}
    members.update({"questions.json": encoded(selected), "serial_manifest.json": encoded(spec),
                    "ready_worker.py": (HERE / "serial_tape.py").read_bytes()})
    return members, spec


def pack_bytes(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as dest:
        for name in sorted(members):
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 2, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            dest.writestr(info, members[name])
    return buf.getvalue()


def package(source, ids, out):
    members, spec = parts(source, ids)
    data = pack_bytes(members)
    target = out / ("a1-" + sha(data) + ".zip")
    immutable(target, data)
    return target, spec


def open_bundle(source, path):
    data = path.read_bytes()
    digest = sha(data)
    if path.name != "a1-" + digest + ".zip":
        raise ValueError("Use the content-addressed payload returned by pack")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        ids = json.loads(z.read("serial_manifest.json"))["ids"]
        expected, spec = parts(source, ids)
        if sorted(z.namelist()) != sorted(expected) or any(z.read(k) != v for k, v in expected.items()):
            raise ValueError("Payload differs from reviewed worker, public prompts or frozen kernels")
    return digest, spec


def bridge(source):
    path = source / "experiments/a1_colab/ready.py"
    if sha(path.read_bytes()) != READY_SHA:
        raise ValueError("Frozen Colab bridge hash changed")
    spec = importlib.util.spec_from_file_location("original_a1_bridge", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def remote_program(original, ticket, resume, mirrored=None):
    job = {"nonce": ticket["nonce"], "bundle_sha256": ticket["bundle_sha256"], "resume": resume}
    job["mirrored"] = mirrored or {}
    code = "job=" + repr(job) + "\nsha=" + repr(ticket["bundle_sha256"]) + "\n" + original.REMOTE
    compile(code, "<serial-colab>", "exec")
    return code


def read_ticket(state, digest, session=None):
    ticket = json.loads((state / "ticket.json").read_bytes())
    if (ticket["bundle_sha256"] != digest or not re.fullmatch("[0-9a-f]{32}", ticket["nonce"])
            or (session is not None and ticket["session"] != session)):
        raise ValueError("Ticket does not match this payload or existing assignment")
    return ticket


def valid_key(key, count):
    return key == "result" or key in {f"task-{i}" for i in range(count)} or bool(re.fullmatch(r"partial-[0-9a-f]{64}", key))


def download(session, remote_name, local):
    subprocess.run(["colab", "download", "-s", session, remote_name, str(local)], check=True)


def mirror(state, ticket, key, h, count):
    if not valid_key(key, count) or not re.fullmatch("[0-9a-f]{64}", h):
        raise ValueError("Invalid checkpoint key or checksum")
    path = state / "mirror" / (key + ".json")
    if path.is_file():
        if sha(path.read_bytes()) != h:
            raise ValueError("Conflicting local checkpoint")
        if key == "result":
            immutable(state / "mirror/result.sha256", (h + "\n").encode())
        return
    with tempfile.TemporaryDirectory() as temp:
        artifact = Path(temp) / "piece.json"
        download(ticket["session"], f"a1-{ticket['nonce']}-{h}.bin", artifact)
        data = artifact.read_bytes()
        if sha(data) != h:
            raise ValueError("Download checksum mismatch")
        immutable(path, data)
        if key == "result":
            immutable(state / "mirror/result.sha256", (h + "\n").encode())


def fetch(state, ticket, count):
    with tempfile.TemporaryDirectory() as temp:
        index = Path(temp) / "index.json"
        download(ticket["session"], f"a1-serial-{ticket['nonce']}-index.json", index)
        for key, h in json.loads(index.read_bytes()).items():
            mirror(state, ticket, key, h, count)
    return (state / "mirror/result.json").exists()


@contextmanager
def exclusive(state):
    state.mkdir(parents=True, exist_ok=True)
    with (state / "client.lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def run(args, digest, spec):
    with exclusive(args.state):
        n = len(spec["ids"])
        exists = (args.state / "ticket.json").is_file()
        if args.command == "fetch":
            ticket = read_ticket(args.state, digest, args.session)
            complete = fetch(args.state, ticket, n)
            if complete:
                load_mirror(args.state, ticket, spec, args.bundle)
            print(json.dumps({"mirrored_complete": complete, "run": ticket["nonce"]}))
            return
        original = bridge(args.source)
        if exists:
            ticket = read_ticket(args.state, digest, args.session)
            if (args.state / "mirror/result.json").is_file():
                load_mirror(args.state, ticket, spec, args.bundle)
                print("Locally complete; verified without contacting the assignment.")
                return
        status = original.current_session(args.session)
        match = status.get("matched", [])
        if (not status.get("authenticated") or len(match) != 1 or match[0]["variant"] != "GPU" or
                "A100" not in match[0]["hardware"].upper() or match[0]["locally_running"]):
            raise RuntimeError("A unique, authenticated, idle existing A100 assignment is required")
        if not exists:
            ticket = {"session": args.session, "nonce": uuid.uuid4().hex, "bundle_sha256": digest}
            immutable(args.state / "ticket.json", encoded(ticket))
        known = {p.stem: sha(p.read_bytes()) for p in (args.state/"mirror").glob("task-*.json")}
        if any(not valid_key(k, n) for k in known):
            raise ValueError("Workstation mirror contains foreign tasks")
        code = remote_program(original, ticket, exists, known)
        subprocess.run(["colab", "upload", "-s", args.session, str(args.bundle), args.bundle.name], check=True)
        end = False
        with tempfile.TemporaryDirectory() as temp:
            program = Path(temp) / "run.py"
            program.write_text(code)
            cmd = ["colab", "exec", "-s", args.session, "--timeout", "0", "-f", str(program)]
            with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                  errors="replace") as child:
                for line in child.stdout:
                    match = re.search(rf"A1SERIAL {ticket['nonce']} (task-[0-9]+|partial-[0-9a-f]{{64}}|result) ([0-9a-f]{{64}})\b", line)
                    if match:
                        mirror(args.state, ticket, *match.groups(), n)
                    if "A1SERIALDONE " + ticket["nonce"] in line:
                        end = True
                    print(line, end="", flush=True)
                rc = child.wait()
        if rc or not end:
            raise RuntimeError("Completion unconfirmed. Keep this state directory, fetch completed checkpoints first.")
        load_mirror(args.state, ticket, spec, args.bundle)
        print("All requested raw rows and separate setup records verified locally.")


def load_mirror(state, ticket, spec, package_path):
    sys.path.insert(0, str(package_path.resolve()))
    from boxed import last_boxed
    from pool import seed_for
    root = state / "mirror"
    final_bytes = (root / "result.json").read_bytes()
    if sha(final_bytes) != (root / "result.sha256").read_text().strip():
        raise ValueError("Downloaded final-receipt checksum mismatch")
    result = json.loads(final_bytes)
    identity = {"manifest_sha256": sha(encoded(spec)), "nonce": ticket["nonce"],
                "bundle_sha256": ticket["bundle_sha256"]}
    if (any(result.get(k) != v for k, v in identity.items()) or
            [p["pid"] for p in result["tasks"]] != spec["ids"]):
        raise ValueError("Final receipt is for another bundle, run or order")
    intervals = defaultdict(list)
    sessions = set()
    for init in result["initializations"]:
        s = init["session"]
        if (s in sessions or init["kind"] != "initialization" or
                init["duration_ns"] != init["end"]["monotonic_ns"] - init["start"]["monotonic_ns"] or
                init["duration_ns"] < 0):
            raise ValueError("Invalid initialization")
        sessions.add(s)
        intervals[s].append((init["start"]["monotonic_ns"], init["end"]["monotonic_ns"]))
    grouped, warmups = {}, []
    for i, entry in enumerate(result["tasks"]):
        key, pid = entry["key"], entry["pid"]
        if key != f"task-{i}":
            raise ValueError("Unexpected checkpoint sequence")
        data = (root / (key + ".json")).read_bytes()
        part = json.loads(data)
        if (sha(data) != entry["sha256"] or part["pid"] != pid or
                any(part.get(k) != v for k, v in identity.items())):
            raise ValueError("Corrupted or mixed task checkpoint")
        grouped[pid] = []
        for row in validate_task(part, spec, last_boxed, seed_for):
            s = row["session"]
            if s not in sessions:
                raise ValueError("Request has no recorded initialization")
            intervals[s].append((row["start"]["monotonic_ns"], row["end"]["monotonic_ns"]))
            (warmups if row["kind"] == "warmup" else grouped[pid]).append(row)
    for seq in intervals.values():
        if any(s < prev_end for (_, prev_end), (s, _) in zip(seq, seq[1:])):
            raise ValueError("Overlapping or unordered physical requests")
    return grouped, warmups, result["initializations"]


def local_replay(args, digest, spec):
    from replay import analyze, read_marks
    ticket = read_ticket(args.state, digest)
    grouped, warmups, init = load_mirror(args.state, ticket, spec, args.bundle)
    marks = read_marks(args.scored, grouped)
    result = analyze(grouped, marks)
    rows = [r for group in grouped.values() for r in group]
    summary = {"schema": SCHEMA, "bundle_sha256": digest, "nonce": ticket["nonce"], "ids": spec["ids"],
               "scored_sha256": sha(args.scored.read_bytes()) if args.scored else None,
               "requests": len(rows), "research_tokens": sum(r["n_tokens"] for r in rows),
               "research_request_ns": sum(r["duration_ns"] for r in rows),
               "warmup_calls": len(warmups), "warmup_tokens": sum(r["n_tokens"] for r in warmups),
               "warmup_ns": sum(r["duration_ns"] for r in warmups),
               "initializations": len(init), "initialization_ns": sum(r["duration_ns"] for r in init),
               "unscored": marks is None, "per_task": result}
    raw = b"".join(encoded(r) for r in rows)
    summary["raw_sha256"] = sha(raw)
    immutable(args.out / "serial.raw.jsonl", raw)
    immutable(args.out / "replay.json", encoded(summary))
    print(json.dumps({k: v for k, v in summary.items() if k not in ("per_task", "ids")}))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="original source checkout")
    sub = p.add_subparsers(dest="command", required=True)
    select_p = sub.add_parser("select", help="local, metadata-only four-question development shard selection")
    select_p.add_argument("--shard", type=int, required=True)
    select_p.add_argument("--count", type=int, required=True, help="number of adjacent development shards")
    select_p.add_argument("--out", type=Path, required=True)
    pack = sub.add_parser("pack", help="local build from an ordered JSON list of candidate development IDs")
    pack.add_argument("--ids", type=Path, required=True)
    pack.add_argument("--out", type=Path, required=True, help="directory for content-addressed upload")
    for name in ("plan", "run", "fetch", "replay"):
        cmd = sub.add_parser(name, help={"plan":"offline plan and compile the old Colab bootstrap",
                           "run":"submit or resume on the same authorized, already-assigned A100",
                           "fetch":"download previously exported checkpoints only", "replay":"local CPU replay from a verified mirror"}[name])
        cmd.add_argument("--bundle", type=Path, required=True)
        if name != "plan":
            cmd.add_argument("--state", type=Path, required=True, help="one durable workstation directory per collection")
        if name in ("run", "fetch"):
            cmd.add_argument("--session", required=True)
        if name == "replay":
            cmd.add_argument("--out", type=Path, required=True)
            cmd.add_argument("--scored", type=Path, help="original locally scored rows, exactly this tape")
    a = p.parse_args()
    if a.command == "select":
        ids = select(a.source, a.shard, a.count)
        immutable(a.out, encoded(ids))
        print(json.dumps({"ids": len(ids), "ids_sha256": sha(encoded(ids)), "path": str(a.out)}))
        return
    if a.command == "pack":
        bundle, _ = package(a.source, json.loads(a.ids.read_bytes()), a.out)
        print(bundle.resolve())
        return
    digest, spec = open_bundle(a.source, a.bundle)
    if a.command == "plan":
        remote_program(bridge(a.source), {"nonce": "0"*32, "bundle_sha256": digest}, False)
        n = len(spec["ids"])
        print(json.dumps({"local_plan_only": True, "bundle_sha256": digest, "manifest_sha256": sha(encoded(spec)),
                          "ids": n, "width": 1, "raw_per_task": CAP, "research_requests": n*CAP,
                          "warmup_calls_uninterrupted": n, "max_new_tokens_per_research_request": spec["config"]["max_tokens"],
                          "initializations_uninterrupted": 1, "model": spec["config"]["model"],
                          "revision": spec["config"]["model_revision"], "existing_colab_bootstrap_compiles": True}))
    elif a.command == "replay":
        local_replay(a, digest, spec)
    else:
        run(a, digest, spec)


if __name__ == "__main__":
    main()
