"""Dev-only capability diagnostic using the pinned benchmark's own public solutions."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from bank_common import guard
from mbpp_grade import grade,grader_hash,prepare


if __name__=="__main__":
    prepare()
    splits=json.loads((guard.WS/"splits.json").read_text())
    source=guard.RUNS/"archives/MBPP_problems.json"
    assert guard.sha256_file(source)==splits["source_sha256"][str(source)]
    problems=json.loads(source.read_text())
    with (Path(os.environ["RL_RUN_DIR"])/"rows.jsonl").open("x") as f:
        for pid in splits["cells"]["L4"]["dev"]:
            problem=problems[pid]
            try:
                _,passed,parts=grade(problem["code"],problem)
                status="scored"
            except RuntimeError as exc:
                passed,parts,status=None,str(exc),"infra_error"
            f.write(json.dumps(dict(problem_id=pid,split="dev",purpose="public_reference_diagnostic",
                   grader_sha=grader_hash(),status=status,all_passed=passed,assertions=parts))+"\n")
