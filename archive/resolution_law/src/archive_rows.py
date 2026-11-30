"""Ingest fixed public archive observations into new weekend CPU seals."""
import argparse
import json
import os
from pathlib import Path
import re

from bank_common import guard


def thought():
    root = guard.RUNS/"archives/thought_anchors"
    source = json.loads((root/"source.json").read_text())
    for name,sha in sorted(source["files"].items()):
        if guard.sha256_file(root/name)!=sha:
            raise ValueError(f"Source mismatch: {name}")
        path=Path(name)
        if path.name!="chunks_labeled.json":
            continue
        base = json.loads((root/path.parent/"base_solution.json").read_text())
        chunks = sorted(json.loads((root/path).read_text()), key=lambda c:c["chunk_idx"])
        assert [c["chunk_idx"] for c in chunks]==list(range(len(chunks)))
        assert all(0<=c["accuracy"]<=1 for c in chunks)
        outcome=base["is_correct"]
        assert outcome == (path.parts[2]=="correct_base_solution")
        yield dict(model=path.parts[0],problem_id=path.parts[3],kind="archive",split="archive",
                   correct=int(outcome),accuracy=[c["accuracy"] for c in chunks],
                   chunk_chars=[len(c["chunk"]) for c in chunks],prompt_sha=__import__("hashlib").sha256(base["prompt"].encode()).hexdigest(),
                   archive_member=name,archive_sha=sha,revision=source["revision"])


def prefix_files():
    root=guard.REPO/"results/local_runs/restart-live-20261125"
    return sorted([*root.glob("external_aime/_rm*pct_full_x3.jsonl"),
                   *root.glob("external_multi/*/_rm25pct_full_x1.jsonl"),
                   *root.glob("external_ministral_transfer/*/_rm25pct_full_x1.jsonl")])


def prefix():
    for path in prefix_files():
        sha=guard.sha256_file(path)
        removed=int(re.search(r"_rm(\d+)pct",path.name).group(1))
        with path.open() as f:
            for line in f:
                r=json.loads(line)
                assert len(r["all_answers"])==len(r["regen_answers"])
                yield dict(model=r["model_name"],dataset=r["dataset"],problem_id=str(r["problem_num"]),
                           split="archive",kind="descriptive_realized_length",removed_percent=removed,
                           gold=r["gold_answer"],all_answers=r["all_answers"],regen_answers=r["regen_answers"],
                           archive_member=str(path.relative_to(guard.REPO)),archive_sha=sha)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("archive",choices=["thought","prefix"])
    a=p.parse_args()
    with (Path(os.environ["RL_RUN_DIR"])/"rows.jsonl").open("w") as out:
        for row in thought() if a.archive=="thought" else prefix():
            out.write(json.dumps(row,separators=(",",":"),allow_nan=False)+"\n")
