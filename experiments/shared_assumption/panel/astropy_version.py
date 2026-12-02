"""Retrospective one-issue audit of the published staged-release contract."""

import argparse
import json
import re
from pathlib import Path


def version(text):
    return tuple(map(int, text.split(".")))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("packet", type=Path)
    args = parser.parse_args()
    brief = json.loads((args.packet / "brief.json").read_text())
    materials = json.loads((args.packet / "materials.json").read_text())
    transition = re.search(r"Change the behavior in (\d+\.\d+) by removing this clause", brief["issue"])
    release_index = materials["base_files"]["docs/whatsnew/index.rst"]["lines_from_start"]
    current = [line.strip() for line in release_index if re.fullmatch(r"\s+\d+\.\d+", line)]
    if not transition or len(current) != 1:
        raise ValueError("the contract or release evidence does not select a phase")

    observed = dict(re.findall(r"<output_with_candidate_fix candidate_id=(\d+) exit_code=(\d+)>",
                               materials["archived_execution_report"]))
    phases = {}
    for ident, patch in brief["candidates"].items():
        added = [line[1:].strip() for line in patch.splitlines() if line.startswith("+")]
        removed = [line[1:].strip() for line in patch.splitlines() if line.startswith("-")]
        if "data = data.view(NdarrayMixin)" in removed and "data = data.view(NdarrayMixin)" not in added:
            phases[ident] = "remove"
        elif any("FutureWarning" in line for line in added):
            phases[ident] = "warn"
        else:
            phases[ident] = "unknown"
    phase = "remove" if version(current[0]) >= version(transition[1]) else "warn"
    print(json.dumps({"base_documents_indexed_release": current[0], "issue_transition": transition[1],
                      "archived_test_passing": [i for i, code in observed.items() if code == "0"],
                      "candidate_phase": phases, "contract_phase": phase,
                      "compatible_with_phase": [i for i, value in phases.items() if value == phase]},
                     indent=2))


if __name__ == "__main__":
    main()
