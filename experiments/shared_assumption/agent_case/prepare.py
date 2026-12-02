"""Prepare the common, ungraded Astropy reader directory from public records."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
from string import ascii_uppercase
from urllib.request import urlopen


BASE = "19cc80471739bcb67b7e8099246b391c355023ee"
INSTANCE = "astropy__astropy-13453"
ASTROPY = f"https://raw.githubusercontent.com/astropy/astropy/{BASE}/"
TRAJECTORY = (
    "https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/"
    "592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/"
    "20250126_codemonkeys/trajs/astropy__astropy-13453/"
    "10_selection_state_machine_with_ensembled_solutions/0.json"
)
BENCHMARK = (
    "https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/"
    "c104f840cc67f8b6eec6f759ebc8b2693d585d4a"
)
BASE_PATHS = (
    "LICENSE.rst",
    "docs/io/ascii/write.rst",
    "astropy/io/ascii/html.py",
    "astropy/io/ascii/core.py",
    "astropy/io/ascii/ui.py",
    "astropy/io/ascii/tests/test_html.py",
    "astropy/io/ascii/tests/test_write.py",
    "astropy/table/column.py",
    "astropy/table/pprint.py",
    "astropy/utils/data_info.py",
)


def digest(data):
    return sha256(data).hexdigest()


def one_issue_copy(text):
    # The benchmark repeats the entire issue. Assert equality before removing it.
    normalized = text.replace("\r\n", "\n")
    title = normalized.splitlines()[0]
    prefix, first, second = normalized.split(title)
    if prefix or first.strip() != second.strip():
        raise ValueError("The benchmark copies of the issue differ")
    return title + "\n" + first.strip() + "\n"


def base_source(source_dir, path):
    with urlopen(ASTROPY + path, timeout=25) as response:
        content = response.read()
    snapshot = source_dir / ("base_" + path.replace("/", "--"))
    if snapshot.is_file() and snapshot.read_bytes() != content:
        raise ValueError(f"Base checkout differs from archived snapshot: {path}")
    return path, content


def output_text(observations):
    parts = []
    for name, result in observations:
        if set(result) != {"stdout", "exit_code", "timed_out"}:
            raise ValueError(f"Unexpected execution fields for {name}")
        parts.extend([
            f"## {name} (exit_code={result['exit_code']}, timed_out={result['timed_out']})",
            result["stdout"],
        ])
    return "\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_records", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    row_source = args.public_records / "benchmark_row.json"
    trace_source = args.public_records / "ensemble_selector.json"
    row = json.loads(row_source.read_bytes())
    trace = json.loads(trace_source.read_bytes())
    if (row["instance_id"], row["base_commit"]) != (INSTANCE, BASE):
        raise ValueError("Unexpected benchmark case or revision")

    issue = one_issue_copy(row["problem_statement"])
    prompt_issue = re.search(r"\n<issue>\n(.*?)\n</issue>", trace["messages"][1]["content"], re.S)[1]
    if one_issue_copy(prompt_issue.strip()) != issue:
        raise ValueError("Trajectory and benchmark disagree on the issue")
    candidates = trace["candidates"]
    patch_hashes = [digest(c["patch"].encode()) for c in candidates]
    if len(set(patch_hashes)) != 5 or len(candidates) != 5:
        raise ValueError("Expected five distinct candidate patches")
    order = sorted(range(len(candidates)), key=patch_hashes.__getitem__)
    aliases = [(ascii_uppercase[i], pos) for i, pos in enumerate(order)]

    scripts = trace["generated_tests"]
    original = trace["original_codebase_outputs"]
    edited = trace["edited_codebase_outputs"]
    if len(scripts) != 3 or len(original) != len(scripts) or len(edited) != len(scripts):
        raise ValueError("Incomplete historical test rounds")
    if any(len(items) != len(candidates) for items in edited):
        raise ValueError("Incomplete candidate execution results")

    files = {}
    menu = """# Review packet

The original issue and all five submitted patches follow. Candidate tags are
local identifiers. The `base/` directory contains the unmodified source,
documentation and existing tests at the issue's base revision. The `probes/`
directory contains three previously generated scripts and their recorded
outputs on the original tree and each candidate. You can inspect any of them.

"""
    case = [menu, "## Reported issue\n\n", issue, "\n## Submitted patches\n\n"]
    for alias, pos in aliases:
        patch = candidates[pos]["patch"]
        if not patch.endswith("\n") or "\n~~~~" in patch:
            raise ValueError("Unexpected patch framing")
        case.extend([f"### Candidate {alias}\n\n~~~~diff\n", patch, "~~~~\n\n"])
    files["CASE.md"] = "".join(case).encode()

    for i, script in enumerate(scripts):
        stem = f"probes/round-{i + 1}"
        files[stem + ".py"] = script.encode()
        observed = [("Original", original[i])]
        observed.extend((alias, edited[i][pos]) for alias, pos in aliases)
        files[stem + "-outputs.txt"] = output_text(observed).encode()

    with ThreadPoolExecutor(max_workers=5) as pool:
        sources = pool.map(lambda path: base_source(args.public_records, path), BASE_PATHS)
        for path, data in sources:
            files["base/" + path] = data
    embedded_html = re.search(
        r'<file path="astropy/io/ascii/html.py">\n(.*?)\n</file>',
        trace["messages"][1]["content"], re.S,
    )[1]
    if files["base/astropy/io/ascii/html.py"] != embedded_html.encode():
        raise ValueError("Trajectory's embedded HTML writer differs from base checkout")

    args.output.mkdir(parents=True, exist_ok=True)
    reader = args.output / "reader"
    manifest_path = args.output / "reader-manifest.json"
    if reader.exists() or manifest_path.exists():
        raise FileExistsError("Use a new output directory for each packet")
    reader.mkdir()
    for path, content in files.items():
        destination = reader / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
    manifest = {
        "case": INSTANCE, "base_commit": BASE, "base_source_prefix": ASTROPY,
        "trajectory_url": TRAJECTORY, "trajectory_sha256": digest(trace_source.read_bytes()),
        "issue_source_url": BENCHMARK, "benchmark_row_sha256": digest(row_source.read_bytes()),
        "candidate_sha256": {alias: patch_hashes[pos] for alias, pos in aliases},
        "files": {path: digest(files[path]) for path in sorted(files)},
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
