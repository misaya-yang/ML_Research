"""Score locked Astropy choices against an archived, exact-patch score table."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re


def digest(data):
    return sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path, help="parent of reader/ and reader-manifest.json")
    parser.add_argument("labels", type=Path, help="public 09_solution_ensemble.json")
    parser.add_argument("free", help="locked free-agent choice, A–E")
    parser.add_argument("directed", help="locked directed-agent choice, A–E")
    args = parser.parse_args()

    manifest = json.loads((args.packet / "reader-manifest.json").read_bytes())
    case = (args.packet / "reader/CASE.md").read_bytes()
    if digest(case) != manifest["files"]["CASE.md"]:
        raise ValueError("Reader packet differs from its frozen manifest")
    options = dict(re.findall(
        r"^### Candidate ([A-E])\n\n~~~~diff\n(.*?)^~~~~\n", case.decode(), re.M | re.S
    ))
    if len(options) != 5:
        raise ValueError("Incomplete reader candidate pool")
    if {alias: digest(patch.encode()) for alias, patch in options.items()} != manifest["candidate_sha256"]:
        raise ValueError("Candidate text differs from the original patches")

    source = args.labels.read_bytes()
    published = json.loads(source)["patch_to_results"]
    if set(published) != set(options.values()) or any(type(value) is not bool for value in published.values()):
        raise ValueError("Published scores do not match exactly the five reader patches")
    outcomes = {alias: published[patch] for alias, patch in options.items()}
    choices = {"free": args.free, "directed": args.directed}
    if not set(choices.values()) <= outcomes.keys():
        parser.error("Each answer must be one of A, B, C, D, E")
    print(json.dumps({
        "case": manifest["case"],
        "case_sha256": digest(case),
        "published_labels_sha256": digest(source),
        "pool_size": len(outcomes),
        "passing_in_pool": sum(outcomes.values()),
        "oracle": int(any(outcomes.values())),
        "choices": {
            arm: {"candidate": alias, "correct": outcomes[alias]}
            for arm, alias in choices.items()
        },
        "directed_minus_free": int(outcomes[args.directed]) - int(outcomes[args.free]),
    }, indent=2))


if __name__ == "__main__":
    main()
