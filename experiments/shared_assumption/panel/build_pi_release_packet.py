"""Repackage the five untouched 13236 diffs for the same pi runner as 13453."""

import argparse
import hashlib
import json
from pathlib import Path
import re


def digest(content):
    return hashlib.sha256(content).hexdigest()


def build(source, dest):
    brief = json.loads((source / "brief.json").read_text())
    material = json.loads((source / "materials.json").read_text())
    ordered = sorted(brief["candidates"].items(), key=lambda row: digest(row[1].encode()))
    keys = {key: chr(65+i) for i, (key, _) in enumerate(ordered)}
    case = ["# Review packet\n\nThe issue and five complete submitted patches follow. Inspect any supplied base records or archived probes.\n\n",
            "## Reported issue\n\n", brief["issue"], "\n\n## Submitted patches\n\n"]
    for key, patch in ordered:
        assert patch.endswith("\n")
        case.extend([f"### Candidate {keys[key]}\n\n~~~~diff\n", patch, "~~~~\n\n"])
    records = {"CASE.md": "".join(case), "probes/script.py": material["archived_selector_generated_test"]}
    blocks = re.findall(r'<output_with_candidate_fix candidate_id=(\d+) exit_code=(\d+)>(.*?)</output_with_candidate_fix>',
                        material["archived_execution_report"], re.S)
    assert len(blocks) == len(keys)
    records["probes/outputs.txt"] = "\n".join(
        f"Candidate {keys[key]}, exit code {code}\n{text.strip()}\n" for key, code, text in sorted(blocks, key=lambda v: keys[v[0]]))
    for name, record in material["base_files"].items():
        records["base/"+name] = "\n".join(record["lines_from_start"])+"\n"
    reader = dest / "reader"
    reader.mkdir(parents=True, exist_ok=False)
    for name, text in records.items():
        target = reader / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    manifest = {"case": "astropy__astropy-13236", "base_commit": material["base_commit"],
                "candidate_sha256": {keys[k]: digest(p.encode()) for k,p in ordered},
                "files": {k: digest(v.encode()) for k,v in records.items()}}
    (dest/"reader-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    build(args.source, args.dest)
