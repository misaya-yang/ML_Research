"""Plan Pi runs, seal blind votes, and join local author scores by full patch."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import shlex
import sys


PATCH_HEADER = b"\n## Submitted patches\n"
PATCH = re.compile(rb"^### Candidate ([A-Z]+)\n\n~~~~diff\n(.*?)^~~~~\n", re.M | re.S)
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")


def digest(data):
    return sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def write_json(path, value):
    data = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        output.write(data)
    print(f"{digest(data)}  {path}")


def relative_path(file, path):
    return (file.parent / path).resolve()


def at_pointer(value, pointer):
    """Read a JSON Pointer from a vote or an explicitly configured data source."""
    if pointer == "":
        return value
    if not pointer.startswith("/"):
        raise ValueError(f"Invalid JSON pointer: {pointer}")
    for token in pointer[1:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        value = value[int(token)] if isinstance(value, list) and token.isdecimal() else value[token]
    return value


def manifest_metadata(path):
    raw = path.read_bytes()
    manifest = json.loads(raw)
    if manifest["schema_version"] != 1:
        raise ValueError("Unsupported manifest schema")
    if manifest.keys() - {"schema_version", "cases", "arms", "runner", "sampling_frame_sha256"}:
        raise ValueError("Only public manifest fields belong in a selector manifest")
    for case in manifest["cases"]:
        if set(case) == {"id", "unavailable"}:
            if not isinstance(case["unavailable"], str) or not case["unavailable"].strip():
                raise ValueError("An unavailable reader needs a reason")
        elif set(case) != {"id", "reader", "files", "reader_sha256", "candidate_sha256"}:
            raise ValueError("Each case needs reader and patch digests or an unavailable-reader record")
    ids = [case["id"] for case in manifest["cases"]]
    if not ids or len(ids) != len(set(ids)) or not all(IDENTIFIER.fullmatch(key) for key in ids):
        raise ValueError("The manifest must list distinct case identifiers")
    if not manifest["arms"] or not all(IDENTIFIER.fullmatch(arm) and arm != "historical" for arm in manifest["arms"]):
        raise ValueError("The manifest must declare distinct selector arms")
    return manifest, digest(raw)


def public_packets(manifest_path, manifest):
    """Validate each reader and extract exactly the signed patch strings."""
    packets = {}
    for case in manifest["cases"]:
        ident = case["id"]
        if "unavailable" in case:
            packets[ident] = {"unavailable": case["unavailable"], "patches": {}}
            continue
        reader = relative_path(manifest_path, case["reader"])
        paths = list(reader.rglob("*"))
        if any(path.is_symlink() or not (path.is_file() or path.is_dir()) for path in paths):
            raise ValueError(f"Expected ordinary public files for {ident}")
        body = (reader / "CASE.md").read_bytes()
        files = {path.relative_to(reader).as_posix(): digest(path.read_bytes())
                 for path in paths if path.is_file() and path != reader / "CASE.md"}
        files["CASE.md"] = digest(body)
        reader_hash = digest("".join(f"{sha}  {name}\n" for name, sha in sorted(files.items())).encode())
        if files != case["files"] or reader_hash != case["reader_sha256"]:
            raise ValueError(f"Public reader changed: {ident}")
        submitted = body.partition(PATCH_HEADER)[2]
        blocks = PATCH.findall(submitted)
        labels = [label.decode() for label, _ in blocks]
        if len(labels) != len(set(labels)) or set(labels) != set(case["candidate_sha256"]) or not labels:
            raise ValueError(f"Candidate labels do not match their manifest: {ident}")
        patches = {}
        for alias, (_, payload) in zip(labels, blocks, strict=True):
            signed = case["candidate_sha256"][alias]
            if digest(payload) != signed:
                # The Markdown fence inserts one newline after an unterminated patch.
                if not payload.endswith(b"\n") or digest(payload[:-1]) != signed:
                    raise ValueError(f"Candidate text changed: {ident}/{alias}")
                payload = payload[:-1]
            patches[alias] = payload.decode("utf-8")
        if len(set(patches.values())) != len(patches):
            raise ValueError(f"Duplicate full patches: {ident}")
        packets[ident] = {"reader": reader, "files": files, "patches": patches, "reader_sha256": reader_hash}
    return packets


def verified_runner(manifest_path, runner):
    for name in ("run_cards", "run_pi"):
        path = relative_path(manifest_path, runner[name]["path"])
        if digest(path.read_bytes()) != runner[name]["sha256"]:
            raise ValueError(f"Runner source changed: {path}")
    cards = relative_path(manifest_path, runner["run_cards"]["path"])
    pi = relative_path(manifest_path, runner["run_pi"]["path"])
    if pi != cards.parent.parent / "agent_runs/run_pi.py":
        raise ValueError("The runner wrapper must be the run_pi.py invoked by run_cards.py")
    runtime = relative_path(manifest_path, runner["runtime"])
    if (runtime / "revision").read_text().strip() != runner["revision"]:
        raise ValueError("Pi runtime revision changed")
    return cards, runtime


def vote_location(runs, ident, name, arm):
    path = (runs / arm["vote_path"].format(case=ident, arm=name)).resolve()
    if not path.is_relative_to(runs):
        raise ValueError(f"Vote path escapes the run directory: {path}")
    return path


def plan(args):
    manifest, _ = manifest_metadata(args.manifest)
    packets = public_packets(args.manifest, manifest)
    cards, runtime = verified_runner(args.manifest, manifest["runner"])
    commands = []
    outputs = set()
    for ident, packet in packets.items():
        if "unavailable" in packet:
            print(f"Unavailable reader retained in the cohort: {ident}", file=sys.stderr)
            continue
        for name, arm in manifest["arms"].items():
            target = vote_location(args.runs.resolve(), ident, name, arm)
            output = target.parent
            if target.name != "locked.json" or arm["pi_arm"] not in ("free", "active"):
                raise ValueError("Matched full-reader plans require free/active and the run_cards locked.json filename")
            if output.exists() or output in outputs:
                raise ValueError(f"Run destination is reused: {output}")
            outputs.add(output)
            commands.append(shlex.join([sys.executable, "-B", str(cards), str(runtime), str(packet["reader"]),
                                        str(output), "--arm", arm["pi_arm"]]))
    if commands:
        print("\n".join(commands))


def card_artifacts(run, packet, runner, vote, arm, parse_decision):
    """Confirm matching material and budget for the existing two-call runner."""
    notes_path = run / "final_reader/source_checked.json"
    notes = notes_path.read_bytes()
    if vote["arm"] != arm or vote["reused_first_from"] is not None or json.loads(notes) != vote["quoted_facts"]:
        raise ValueError(f"The vote differs from its matched-run evidence: {run}")
    artifacts = {str(notes_path): digest(notes)}
    expected = dict(packet["files"])
    for stage in ("first", "final"):
        folder = run / stage
        meta_path = folder / "input.json"
        result_path = folder / "result.json"
        events_path = folder / "events.jsonl"
        files = tuple(path.read_bytes() for path in (meta_path, result_path, events_path))
        meta, result = (json.loads(raw) for raw in files[:2])
        inputs = dict(meta["material_sha256"])
        if stage == "final" and inputs.pop("source_checked.json", None) != artifacts[str(notes_path)]:
            raise ValueError(f"The final notes differ from their input receipt: {run}")
        if inputs != expected or meta["pi_revision"] != runner["revision"]:
            raise ValueError(f"The delivered input or runtime differs from the manifest: {run}")
        model = meta["model"]
        budget = (meta["provider"], model["id"], meta["mode"], meta["max_turns"], model["maxTokens"], meta["timeout_seconds"])
        if list(budget) != runner["input_budget"] or result["events_sha256"] != digest(files[2]):
            raise ValueError(f"The run budget or event log differs from its receipt: {run}")
        if stage == "final" and vote["valid_choice"]:
            if result["stop_reasons"] != ["stop"] or parse_decision(result["final_text"], "candidate") != vote["decision"]:
                raise ValueError(f"The final raw response differs from its decision: {run}")
        artifacts.update({str(path): digest(raw) for path, raw in zip((meta_path, result_path, events_path), files, strict=True)})
    return artifacts


def seal(args):
    manifest, manifest_sha = manifest_metadata(args.manifest)
    packets = public_packets(args.manifest, manifest)
    parse_decision = None
    if (any(arm.get("verify_pi_cards") for arm in manifest["arms"].values()) and
            any("unavailable" not in packet for packet in packets.values())):
        cards, _ = verified_runner(args.manifest, manifest["runner"])
        parse_decision = run_path(str(cards))["extract_json"]
    votes = {}
    run_root = args.runs.resolve()
    for ident, packet in packets.items():
        votes[ident] = {}
        for name, arm in manifest["arms"].items():
            if "unavailable" in packet:
                votes[ident][name] = {"status": "unavailable", "label": None, "artifacts": {}}
                continue
            vote_path = vote_location(run_root, ident, name, arm)
            if not vote_path.is_file():
                if not args.allow_missing_votes:
                    raise ValueError(f"Vote missing: {vote_path}")
                votes[ident][name] = {"status": "missing", "label": None, "artifacts": {}}
                continue
            raw = vote_path.read_bytes()
            vote = json.loads(raw)
            valid = at_pointer(vote, arm["valid_pointer"]) if "valid_pointer" in arm else True
            if type(valid) is not bool:
                raise ValueError(f"Vote validity must be boolean: {vote_path}")
            selected = at_pointer(vote, arm["candidate_pointer"]) if valid else None
            if valid and (not isinstance(selected, str) or selected not in packet["patches"]):
                raise ValueError(f"Vote outside the fixed pool: {vote_path}")
            artifacts = {str(vote_path): digest(raw)}
            if arm.get("verify_pi_cards"):
                artifacts.update(card_artifacts(vote_path.parent, packet, manifest["runner"], vote,
                                                arm["pi_arm"], parse_decision))
            votes[ident][name] = {"status": "selected" if valid else "invalid", "label": selected, "artifacts": artifacts}
    write_json(args.output, {"schema_version": 1, "sealed_utc": datetime.now(timezone.utc).isoformat(),
                             "manifest_sha256": manifest_sha, "votes": votes})


def author_json(sources, reference):
    path = relative_path(sources, reference["path"])
    raw = path.read_bytes()
    found = digest(raw)
    if "sha256" in reference and reference["sha256"] != found:
        raise ValueError(f"Author archive changed: {path}")
    return json.loads(raw), found


def score(args):
    manifest, manifest_sha = manifest_metadata(args.manifest)
    lock_bytes = args.seal.read_bytes()
    lock = json.loads(lock_bytes)
    if (digest(lock_bytes) != args.seal_sha256 or lock["schema_version"] != 1 or
            lock["manifest_sha256"] != manifest_sha):
        raise ValueError("The blind seal and manifest do not match")
    packets = public_packets(args.manifest, manifest)
    if set(lock["votes"]) != set(packets):
        raise ValueError("The blind seal must account for each enrolled case")
    for ident, arms in lock["votes"].items():
        if set(arms) != set(manifest["arms"]):
            raise ValueError(f"The blind seal is missing an arm for {ident}")
        for choice in arms.values():
            if choice["label"] is not None and choice["label"] not in packets[ident]["patches"]:
                raise ValueError(f"The blind seal selects outside the pool for {ident}")
            for name, signed in choice["artifacts"].items():
                if digest(Path(name).read_bytes()) != signed:
                    raise ValueError(f"A sealed vote input changed: {name}")

    # All public input and vote checks precede opening the score-source manifest.
    sources = read_json(args.sources)
    ready = {ident for ident, packet in packets.items() if "unavailable" not in packet}
    if not ready <= set(sources["cases"]) <= set(packets):
        raise ValueError("Score sources must account for each available reader in the enrolled cohort")
    results = {}
    for ident, packet in packets.items():
        spec = sources["cases"].get(ident, {})
        unavailable = packet.get("unavailable") or spec.get("unavailable")
        if unavailable:
            results[ident] = {"unavailable": unavailable, "grades": {}, "oracle": None,
                              "choices": {name: {"label": choice["label"], "correct": None}
                                          for name, choice in lock["votes"][ident].items()}}
            results[ident]["choices"]["historical"] = {"label": None, "correct": None}
            continue
        target = spec["author"]
        author, gold_sha = author_json(args.sources, target)
        full_grades = at_pointer(author, target["results_pointer"])
        patches = packet["patches"]
        if set(full_grades) != set(patches.values()):
            raise ValueError(f"Author score entries do not match the fixed patch texts: {ident}")
        by_label = {label: at_pointer(full_grades[patch], target.get("boolean_pointer", ""))
                    for label, patch in patches.items()}
        if not all(type(value) is bool for value in by_label.values()):
            raise ValueError(f"Expected boolean grades for {ident}")
        history_spec = spec["historical"]
        history, history_sha = author_json(args.sources, history_spec)
        index = at_pointer(history, history_spec["index_pointer"])
        history_patches = [at_pointer(item, history_spec["patch_pointer"])
                           for item in at_pointer(history, history_spec["candidates_pointer"])]
        if (len(history_patches) != len(patches) or set(history_patches) != set(patches.values()) or
                type(index) is not int or not 0 <= index < len(history_patches)):
            raise ValueError(f"Historical selection does not match the fixed pool: {ident}")
        inverse = {patch: label for label, patch in patches.items()}
        picks = {name: choice["label"] for name, choice in lock["votes"][ident].items()}
        picks["historical"] = inverse[history_patches[index]]
        results[ident] = {"grades": by_label, "oracle": any(by_label.values()),
                          "author_sha256": gold_sha, "historical_sha256": history_sha,
                          "choices": {name: {"label": label, "correct": by_label.get(label, False)}
                                      for name, label in picks.items()}}
    systems = [*manifest["arms"], "historical"]
    summary = {"tasks": len(results), "patches": sum(len(row["grades"]) for row in results.values()),
               "passing_patches": sum(sum(row["grades"].values()) for row in results.values()),
               "oracle_tasks": sum(row["oracle"] is True for row in results.values()),
               "correct_counts": {name: sum(row["choices"][name]["correct"] is True for row in results.values())
                                  for name in systems}}
    unknown = sum(row["oracle"] is None for row in results.values())
    if unknown:
        summary.update(graded_tasks=len(results) - unknown, unknown_tasks=unknown,
                       unavailable_readers=len(packets) - len(ready))
    write_json(args.output, {"scored_utc": datetime.now(timezone.utc).isoformat(),
                             "blind_seal_sha256": args.seal_sha256, "summary": summary, "cases": results})
    print(json.dumps(summary, ensure_ascii=False))


def sampling_inputs(args):
    catalog, catalog_sha = manifest_metadata(args.catalog)
    seen_raw = args.seen.read_bytes()
    seen = json.loads(seen_raw)
    if not isinstance(seen, list) or not all(isinstance(case, str) for case in seen):
        raise ValueError("Seen IDs must be a JSON array of identifiers")
    return catalog, set(seen), catalog_sha, digest(seen_raw)


def freeze_frame(args):
    catalog, seen, catalog_sha, seen_sha = sampling_inputs(args)
    count = sum(case["id"] not in seen for case in catalog["cases"])
    if not 0 < args.count <= count:
        raise ValueError(f"Requested {args.count} from {count} unseen catalog entries")
    write_json(args.output, {"catalog_sha256": catalog_sha, "seen_sha256": seen_sha, "seed": args.seed,
                             "count": args.count, "eligible_count": count,
                             "order": "SHA-256 of compact UTF-8 JSON [seed, case_id], then case_id"})


def sample_manifest(args):
    catalog, seen, catalog_sha, seen_sha = sampling_inputs(args)
    raw = args.frame.read_bytes()
    lock = json.loads(raw)
    if digest(raw) != args.frame_sha256 or lock["catalog_sha256"] != catalog_sha or lock["seen_sha256"] != seen_sha:
        raise ValueError("Sampling frame, catalog or exclusion list changed")
    eligible = [case for case in catalog["cases"] if case["id"] not in seen]
    if len(eligible) != lock["eligible_count"] or not 0 < lock["count"] <= len(eligible):
        raise ValueError("Sampling frame no longer matches its eligible count")
    def position(case):
        key = json.dumps([lock["seed"], case["id"]], ensure_ascii=False, separators=(",", ":")).encode()
        return digest(key), case["id"]
    selected = sorted(eligible, key=position)[:lock["count"]]
    catalog["cases"] = [{**case, "reader": str(relative_path(args.catalog, case["reader"]))}
                        if "reader" in case else case for case in selected]
    runner = catalog["runner"]
    for name in ("run_cards", "run_pi"):
        runner[name]["path"] = str(relative_path(args.catalog, runner[name]["path"]))
    runner["runtime"] = str(relative_path(args.catalog, runner["runtime"]))
    catalog["sampling_frame_sha256"] = args.frame_sha256
    write_json(args.output, catalog)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    p = sub.add_parser("plan", help="Print exact Pi commands without executing them")
    p.add_argument("manifest", type=Path)
    p.add_argument("runs", type=Path)
    p.set_defaults(fn=plan)
    p = sub.add_parser("seal", help="Lock selection receipts before opening author grades")
    p.add_argument("manifest", type=Path)
    p.add_argument("runs", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--allow-missing-votes", action="store_true")
    p.set_defaults(fn=seal)
    p = sub.add_parser("score", help="Verify the blind seal and then join local author grades")
    p.add_argument("manifest", type=Path)
    p.add_argument("seal", type=Path)
    p.add_argument("seal_sha256")
    p.add_argument("sources", type=Path)
    p.add_argument("output", type=Path)
    p.set_defaults(fn=score)
    p = sub.add_parser("freeze-frame", help="Lock a metadata-only catalog, seen IDs, seed and sample count")
    p.add_argument("catalog", type=Path)
    p.add_argument("seen", type=Path)
    p.add_argument("seed")
    p.add_argument("count", type=int)
    p.add_argument("output", type=Path)
    p.set_defaults(fn=freeze_frame)
    p = sub.add_parser("sample-manifest", help="Select cases from an already locked metadata frame")
    p.add_argument("catalog", type=Path)
    p.add_argument("seen", type=Path)
    p.add_argument("frame", type=Path)
    p.add_argument("frame_sha256")
    p.add_argument("output", type=Path)
    p.set_defaults(fn=sample_manifest)
    args = parser.parse_args()
    try:
        args.fn(args)
    except (TypeError, ValueError, OSError, KeyError, IndexError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
