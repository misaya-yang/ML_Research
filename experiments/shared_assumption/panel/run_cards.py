"""Compare evidence extraction strategies in two native pi calls."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve().parent
RUN_PI = HERE.parent / "agent_runs/run_pi.py"
EXTRACT = """Identify at most two facts that settle what this issue requires.
Return one JSON object immediately, with first field "facts", an array. For each
fact give "file" (exact supplied path), "quote" (a verbatim, contiguous excerpt
from that file), and "rule" (one sentence saying what follows and when it
applies). Quote only a source that actually supports your conclusion. The next
reviewer will check the quote against its source. If an issue has two possible
interpretations, look for a fact that distinguishes them. You may return an
empty array. No prose before or after the JSON."""
ACTIVE_EXTRACT = """Use active verification across the supplied candidate pool.
Identify plausible competing patches and make predictions for a specific input,
contract, or version on which they differ. Choose the available observation
whose alternatives would most change your choice. Look it up in the supplied
materials, including the repository, issue, or recorded execution. Check that
the observation applies to this case before using it. In each rule, state the
prediction resolved by the observation and which candidates it constrains.

""" + EXTRACT
DECIDE = """The full candidate pool and the same public materials are supplied.
An earlier reader also produced the source_checked.json notes. Their excerpts
match the cited files; judge whether their interpretations are correct. Apply
the issue's requirements to each plausible candidate and account for any
generated test that assumes the wrong behavior. Submit your final choice now.
Return just one JSON object, first field "candidate" containing one of {labels}; include a short "evidence" and one-sentence "reason". No preamble."""


def extract_json(text, key):
    decoder = json.JSONDecoder()
    for i, c in enumerate(text):
        if c == "{":
            try:
                value, _ = decoder.raw_decode(text[i:])
            except ValueError:
                continue
            if isinstance(value, dict) and key in value:
                return value
    return {}


def facts_from_response(text):
    records = extract_json(text, "facts").get("facts")
    if isinstance(records, list):
        return records
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char == "[":
            try:
                value, _ = decoder.raw_decode(text[index:])
            except ValueError:
                continue
            if isinstance(value, list) and all(isinstance(item, dict) and "quote" in item for item in value):
                return value
    return []


def single_call(runtime, reader, prompt, output):
    return subprocess.run([sys.executable, "-B", str(RUN_PI), str(runtime), str(reader), str(prompt),
                           str(output), "--mode", "inline", "--max-output-tokens", "4096", "--timeout", "200"]).returncode


def main():
    p = argparse.ArgumentParser()
    p.add_argument("runtime", type=Path)
    p.add_argument("reader", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--arm", choices=["free", "source_first", "active"], required=True)
    p.add_argument("--reuse-first", type=Path, help="Use an identical archived extraction when repairing its parser")
    args = p.parse_args()
    case = (args.reader/"CASE.md").read_text()
    issue_section, _, candidates = case.partition("\n## Submitted patches\n")
    labels = re.findall(r"^### Candidate ([A-Z]+)$", candidates, re.M)
    if not labels or len(labels) != len(set(labels)):
        p.error("CASE.md must list distinct candidate labels in Submitted patches")
    label_text = "A, B, C,\nD or E" if labels == list("ABCDE") else ", ".join(labels)
    extract = ACTIVE_EXTRACT if args.arm == "active" else EXTRACT
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    first = out/"first_reader"
    if args.arm == "source_first":
        first.mkdir()
        issue = issue_section.split("## Reported issue\n", 1)[1]
        (first/"ISSUE.md").write_text(issue.strip()+"\n")
        shutil.copytree(args.reader/"base", first/"base")
    else:
        shutil.copytree(args.reader, first)
    (out/"extract.txt").write_text(extract)
    if args.reuse_first:
        import hashlib
        old = args.reuse_first
        assert (old/"extract.txt").read_text() == extract
        original = json.loads((old/"first/input.json").read_text())
        assert original["material_sha256"] == {p.relative_to(first).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                                               for p in first.rglob("*") if p.is_file()}
        proposal = json.loads((old/"first/result.json").read_text())
        assert proposal["stop_reasons"] == ["stop"]
        code = proposal["exit_code"]
    else:
        code = single_call(args.runtime, first, out/"extract.txt", out/"first")
        proposal = json.loads((out/"first/result.json").read_text())
    records = facts_from_response(proposal["final_text"])
    permitted = {p.relative_to(first).as_posix(): p.read_text() for p in first.rglob("*") if p.is_file()}
    accepted = []
    for record in records[:2]:
        if not isinstance(record, dict):
            continue
        file, quote, rule = (record.get(k) for k in ("file", "quote", "rule"))
        if all(isinstance(s, str) for s in (file, quote, rule)) and file in permitted:
            if len(quote.strip()) >= 8 and quote in permitted[file]:
                accepted.append({"file": file, "quote": quote, "rule": rule})
    second = out/"final_reader"
    shutil.copytree(args.reader, second)
    (second/"source_checked.json").write_text(json.dumps(accepted, indent=2)+"\n")
    (out/"decide.txt").write_text(DECIDE.format(labels=label_text))
    final_code = single_call(args.runtime, second, out/"decide.txt", out/"final")
    decision = json.loads((out/"final/result.json").read_text())
    parsed = extract_json(decision["final_text"], "candidate")
    valid = final_code == 0 and parsed.get("candidate") in labels
    result = {"arm": args.arm, "stage_one_cli": code, "reused_first_from": str(args.reuse_first) if args.reuse_first else None,
              "quoted_facts": accepted,
              "stage_two_cli": final_code, "valid_choice": valid, "decision": parsed}
    (out/"locked.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps({"arm": args.arm, "verified_quotes": len(accepted), "candidate": parsed.get("candidate"),
                      "valid": valid}, ensure_ascii=False))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
