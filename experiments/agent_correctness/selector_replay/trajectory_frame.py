"""Freeze a Git metadata frame and prepare only the enrolled shared readers."""

import argparse
from hashlib import sha1
import json
from pathlib import Path, PurePosixPath
import re
from string import ascii_uppercase
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from selector_prep import digest, manifest_metadata, read_json, relative_path, write_json


SOURCE = {
    "repository": "Naqu6/swe-bench-experiments",
    "commit": "592fab009250df780b068ea6523e3c5110c6e76a",
    "path": "evaluation/verified/20250126_codemonkeys/trajs",
}
OID = re.compile(r"[0-9a-f]{40}")
CASE_ID = re.compile(r"[A-Za-z0-9_.-]+__[A-Za-z0-9_.-]+-[0-9]+")
SELECTION_TRACE = "10_selection_state_machine_with_ensembled_solutions/0.json"


def get_bytes(url, limit):
    request = Request(url, headers={"User-Agent": "frozen-trajectory-frame/1.0"})
    with urlopen(request, timeout=25) as response:
        content = response.read(limit + 1)
    if len(content) > limit:
        raise ValueError(f"Public response exceeds its byte limit: {url}")
    return content


def metadata_tree_oid(entries):
    """Verify the official Git tree from immediate child metadata alone."""
    ordered = sorted(entries, key=lambda row: row["path"].encode() + (b"/" if row["type"] == "tree" else b""))
    body = b"".join(row["mode"].lstrip("0").encode() + b" " + row["path"].encode() + b"\0" + bytes.fromhex(row["sha"])
                    for row in ordered)
    return sha1(f"tree {len(body)}\0".encode() + body).hexdigest()


def read_signed_json(path, expected):
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError(f"Input does not match its frozen SHA-256: {path}")
    return json.loads(raw)


def index_entries(entries):
    index = {row["id"]: row for row in entries}
    if not entries or len(index) != len(entries):
        raise ValueError("Expected a nonempty collection of distinct task trees")
    if any(set(row) != {"id", "tree_oid"} or not CASE_ID.fullmatch(row["id"]) or
           not OID.fullmatch(row["tree_oid"]) for row in entries):
        raise ValueError("Each task entry must contain just an instance ID and tree OID")
    return index


def read_frame(path, sha256):
    frame = read_signed_json(path, sha256)
    if frame["schema_version"] != 1 or frame["source"] != SOURCE:
        raise ValueError("Expected the pinned author trajectory source")
    index_entries(frame["entries"])
    if not OID.fullmatch(frame["trajectory_tree_oid"]):
        raise ValueError("Invalid trajectory directory OID in the frame")
    return frame


def snapshot(args):
    root = "https://api.github.com/repos/" + SOURCE["repository"]
    directory = SOURCE["path"].rsplit("/", 1)[0]
    listing = json.loads(get_bytes(f"{root}/contents/{quote(directory)}?ref={SOURCE['commit']}", 1_000_000))
    entry, = [row for row in listing if row["name"] == "trajs" and row["type"] == "dir"]
    signed = entry["sha"]
    if not OID.fullmatch(signed):
        raise ValueError("Invalid trajectory directory OID")
    tree = json.loads(get_bytes(f"{root}/git/trees/{signed}", 1_000_000))
    if tree["truncated"] or tree["sha"] != signed or metadata_tree_oid(tree["tree"]) != signed:
        raise ValueError("The complete metadata must reproduce the pinned nonrecursive Git tree")
    entries = sorted(({"id": row["path"], "tree_oid": row["sha"]} for row in tree["tree"] if row["type"] == "tree"),
                     key=lambda row: row["id"])
    index_entries(entries)
    write_json(args.output, {"schema_version": 1, "source": SOURCE, "trajectory_tree_oid": signed, "entries": entries})
    print(f"{len(entries)} task trees")


def seen_entries(path):
    raw = path.read_bytes()
    ids = json.loads(raw)
    if not isinstance(ids, list) or any(not isinstance(ident, str) for ident in ids):
        raise ValueError("The exclusion list must be a JSON array of task identifiers")
    return set(ids), digest(raw)


def lock_sampling(args):
    frame = read_frame(args.frame, args.frame_sha256)
    seen, seen_sha = seen_entries(args.seen)
    eligible = sum(row["id"] not in seen for row in frame["entries"])
    if not args.seed or not 0 < args.count <= eligible:
        raise ValueError(f"A nonempty seed and a count in 1..{eligible} are required")
    write_json(args.output, {"frame_sha256": args.frame_sha256, "seen_sha256": seen_sha,
                             "seed": args.seed, "count": args.count, "eligible_count": eligible,
                             "order": "SHA-256 of compact UTF-8 JSON [seed, case_id], then case_id"})


def select(args):
    frame = read_frame(args.frame, args.frame_sha256)
    seen, seen_sha = seen_entries(args.seen)
    lock = read_signed_json(args.lock, args.lock_sha256)
    if lock["frame_sha256"] != args.frame_sha256 or lock["seen_sha256"] != seen_sha:
        raise ValueError("The sampling lock names a different frame or exclusion list")
    eligible = [row for row in frame["entries"] if row["id"] not in seen]
    if len(eligible) != lock["eligible_count"] or not 0 < lock["count"] <= len(eligible):
        raise ValueError("The eligible task count differs from the sampling lock")

    def rank(row):
        key = json.dumps([lock["seed"], row["id"]], ensure_ascii=False, separators=(",", ":")).encode()
        return digest(key), row["id"]

    selected = sorted(eligible, key=rank)[:lock["count"]]
    write_json(args.output, {"frame_sha256": args.frame_sha256, "sampling_lock_sha256": args.lock_sha256,
                             "entries": selected})


def reader_files(trace):
    """Preserve the previous shared reader's serialization using only public fields."""
    message = trace["messages"][1]
    if message["role"] != "user":
        raise ValueError("Missing the initial public review packet")
    initial = message["content"]
    issue = re.findall(r"\n<issue>\s*\n(.*?)\n</issue>", initial, re.S)[-1].replace("\r\n", "\n").strip()
    title = issue.splitlines()[0]
    copies = issue.split(title)
    if len(copies) == 3 and not copies[0] and copies[1].strip() == copies[2].strip():
        issue = title + "\n" + copies[1].strip()
    patches = [row["patch"] for row in trace["candidates"]]
    if (not 0 < len(patches) <= len(ascii_uppercase) or len(set(patches)) != len(patches) or
            any(not isinstance(patch, str) or not patch or "\n~~~~" in patch for patch in patches)):
        raise ValueError("Candidate patches cannot be serialized into the fixed reader")
    shas = [digest(patch.encode()) for patch in patches]
    positions = sorted(range(len(patches)), key=shas.__getitem__)
    aliases = dict(zip(ascii_uppercase, positions))
    text = ["# Review packet\n\nThe reported issue and all submitted candidate patches follow. You can consult "
            "the supplied base source files and archived execution records.\n\n## Reported issue\n\n",
            issue, "\n\n## Submitted patches\n\n"]
    for alias, index in aliases.items():
        patch = patches[index]
        text.extend([f"### Candidate {alias}\n\n~~~~diff\n", patch,
                     "" if patch.endswith("\n") else "\n", "~~~~\n\n"])
    files = {"CASE.md": "".join(text).encode()}
    for name, content in re.findall(r'<file path="([^"]+)">\n(.*?)\n</file>', initial, re.S):
        relative = PurePosixPath(name)
        if relative.is_absolute() or ".." in relative.parts or not relative.parts or "\0" in name:
            raise ValueError("Invalid archived base path")
        files[(PurePosixPath("base") / relative).as_posix()] = content.encode()
    tests = trace["generated_tests"]
    original = trace["original_codebase_outputs"]
    edited = trace["edited_codebase_outputs"]
    for round_id, (test, baseline, changed) in enumerate(zip(tests, original, edited, strict=True), 1):
        if len(changed) != len(patches):
            raise ValueError("Archived execution rows differ from the candidate pool")
        files[f"probes/round-{round_id}.py"] = test.encode()
        lines = []
        for alias, outcome in [("Original", baseline), *((key, changed[pos]) for key, pos in aliases.items())]:
            if set(outcome) != {"stdout", "exit_code", "timed_out"}:
                raise ValueError("Unexpected public execution columns")
            lines.extend([f"## {alias} (exit_code={outcome['exit_code']}, timed_out={outcome['timed_out']})", outcome["stdout"]])
        files[f"probes/round-{round_id}-outputs.txt"] = ("\n".join(lines) + "\n").encode()
    return files, {alias: shas[pos] for alias, pos in aliases.items()}


def live_trace(ident):
    root = f"https://raw.githubusercontent.com/{SOURCE['repository']}/{SOURCE['commit']}/{SOURCE['path']}"
    return get_bytes(f"{root}/{quote(ident)}/{SELECTION_TRACE}", 16 * 1024 * 1024)


def local_trace(root, ident):
    return (root / ident / "archive/selector.json").read_bytes()


def assemble(args, entries, load_trace, basis, expected=None):
    template, _ = manifest_metadata(args.template)
    runner = template["runner"]
    for field in ("run_cards", "run_pi"):
        runner[field]["path"] = str(relative_path(args.template, runner[field]["path"]))
    runner["runtime"] = str(relative_path(args.template, runner["runtime"]))
    destination = args.output.resolve()
    if destination.exists():
        raise FileExistsError(f"Materialization destination already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    cases, receipts = [], []
    with TemporaryDirectory(prefix="trajectory-materialize-", dir=destination.parent) as temp:
        stage = Path(temp) / "cohort"
        stage.mkdir()
        for entry in entries:
            ident = entry["id"]
            reason = None
            try:
                raw = load_trace(ident)
                files, patches = reader_files(json.loads(raw))
            except HTTPError as error:
                if error.code not in (404, 410):
                    raise
                reason = f"Pinned selection trace unavailable (HTTP {error.code})"
            except FileNotFoundError:
                reason = "Pinned selection trace absent in local cache"
            except (IndexError, KeyError, TypeError, ValueError) as error:
                reason = f"Pinned selection trace has incomplete public material ({type(error).__name__})"
            if reason:
                if expected is not None:
                    raise ValueError(f"Known replay reader unavailable for {ident}: {reason}")
                cases.append({"id": ident, "unavailable": reason})
                receipts.append({**entry, "unavailable": reason})
                continue

            shas = {name: digest(data) for name, data in files.items()}
            overall = digest("".join(f"{sha}  {name}\n" for name, sha in sorted(shas.items())).encode())
            row = {"id": ident, "reader": str(destination / ident / "reader"), "files": shas,
                   "reader_sha256": overall, "candidate_sha256": patches}
            if expected is not None and any(row[key] != expected[ident][key] for key in ("files", "reader_sha256", "candidate_sha256")):
                raise ValueError(f"Reconstructed reader differs from the previous common material: {ident}")
            for name, data in files.items():
                target = stage / ident / "reader" / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            archive = stage / ident / "archive/selector.json"
            archive.parent.mkdir(parents=True, exist_ok=True)
            archive.write_bytes(raw)
            cases.append(row)
            receipts.append({**entry, "trace_sha256": digest(raw), "reader_sha256": overall,
                             "candidate_count": len(patches), "public_file_count": len(files)})
        manifest = {"schema_version": 1, "runner": runner, "arms": template["arms"], "cases": cases,
                    "sampling_frame_sha256": args.frame_sha256}
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        receipt = {"basis": basis, "source": SOURCE, "frame_sha256": args.frame_sha256,
                   "manifest_sha256": digest((stage / "manifest.json").read_bytes()), "cases": receipts}
        (stage / "materialization.json").write_text(json.dumps(receipt, indent=2) + "\n")
        stage.rename(destination)
    print(f"{receipt['manifest_sha256']}  {destination / 'manifest.json'}")
    print(f"{sum('unavailable' not in case for case in cases)} readers prepared across {len(cases)} enrolled tasks")


def materialize(args):
    frame = read_frame(args.frame, args.frame_sha256)
    enrolled = read_signed_json(args.enrollment, args.enrollment_sha256)
    original = index_entries(frame["entries"])
    selected = index_entries(enrolled["entries"])
    if enrolled["frame_sha256"] != args.frame_sha256 or any(original.get(ident) != row for ident, row in selected.items()):
        raise ValueError("The enrollment does not match the frozen task trees")
    def load_trace(ident):
        return local_trace(args.local_traces, ident) if args.local_traces else live_trace(ident)
    assemble(args, enrolled["entries"], load_trace, {"enrollment_sha256": args.enrollment_sha256})


def replay_known(args):
    frame = read_frame(args.frame, args.frame_sha256)
    template, template_sha = manifest_metadata(args.template)
    expected = {case["id"]: case for case in template["cases"]}
    original = index_entries(frame["entries"])
    entries = [original[ident] for ident in expected]
    def load_trace(ident):
        raw = local_trace(args.local_traces, ident)
        prior = read_json(args.local_traces / ident / "public-manifest.json")
        if digest(raw) != prior["trajectory_sha256"]:
            raise RuntimeError(f"Known trace differs from its original freeze: {ident}")
        return raw
    assemble(args, entries, load_trace, {"known_replay_manifest_sha256": template_sha}, expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    p = sub.add_parser("snapshot", help="Read the pinned Git directory metadata and commit its task trees")
    p.add_argument("output", type=Path)
    p.set_defaults(fn=snapshot)
    p = sub.add_parser("lock-sampling", help="Freeze exclusions, seed and sample size")
    p.add_argument("frame", type=Path)
    p.add_argument("frame_sha256")
    p.add_argument("seen", type=Path)
    p.add_argument("seed")
    p.add_argument("count", type=int)
    p.add_argument("output", type=Path)
    p.set_defaults(fn=lock_sampling)
    p = sub.add_parser("select", help="Select IDs from a signed metadata frame and sampling lock")
    p.add_argument("frame", type=Path)
    p.add_argument("frame_sha256")
    p.add_argument("seen", type=Path)
    p.add_argument("lock", type=Path)
    p.add_argument("lock_sha256")
    p.add_argument("output", type=Path)
    p.set_defaults(fn=select)
    p = sub.add_parser("materialize", help="Prepare readers only for the signed enrollment")
    p.add_argument("frame", type=Path)
    p.add_argument("frame_sha256")
    p.add_argument("enrollment", type=Path)
    p.add_argument("enrollment_sha256")
    p.add_argument("template", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--local-traces", type=Path)
    p.set_defaults(fn=materialize)
    p = sub.add_parser("replay-known", help="Rebuild existing common readers offline and compare the frozen digests")
    p.add_argument("frame", type=Path)
    p.add_argument("frame_sha256")
    p.add_argument("template", type=Path)
    p.add_argument("local_traces", type=Path)
    p.add_argument("output", type=Path)
    p.set_defaults(fn=replay_known)
    args = parser.parse_args()
    try:
        args.fn(args)
    except (RuntimeError, ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
