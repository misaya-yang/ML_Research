"""Locate format loss in the registered short-reasoning Countdown dev endpoint."""
import argparse
import json
from collections import Counter
from pathlib import Path
from tokenizers import Tokenizer

from bank_common import guard
from countdown_grade import grade
from profiles import load_bank
from run_state import save


def calculate(run):
    m,groups,source=load_bank(run,"dev")
    if m["cell"]!="L3b" or m["purpose"] not in ("atlas","atlas_extension"):
        raise ValueError("This diagnostic is defined for the short-reasoning Countdown dev bank")
    tokenizer_file=Path(m["model_path"])/"tokenizer.json"
    tokenizer=Tokenizer.from_file(str(tokenizer_file))
    eos=set(m["sampler"]["eos"])
    catalog=json.loads(Path(m["problems_file"]).read_text())
    categories=["missing_marker","empty_after_marker","malformed_expression","valid_format_incorrect","success"]
    counters={kind:Counter({key:0 for key in categories}) for kind in ("all","stopped","cap_hit")}
    for pid,rows in groups.items():
        for r in rows:
            if r["kind"] not in ("base","fresh"):continue
            text=tokenizer.decode([i for i in r["gen_ids"] if i not in eos],skip_special_tokens=False)
            marker="Equation:" in text
            tail=text.rsplit("Equation:",1)[-1].strip() if marker else ""
            formatted,correct,answer=grade(tail,catalog[pid]["numbers"],catalog[pid]["target"])
            if (formatted,correct,answer)!=(r["format_ok"],bool(r["correct"]),r["answer"]):
                raise ValueError("Decoded frozen endpoint differs from its recorded answer")
            if not marker:reason="missing_marker"
            elif not tail:reason="empty_after_marker"
            elif not formatted:reason="malformed_expression"
            else:reason="success" if correct else "valid_format_incorrect"
            counters["all"][reason]+=1
            counters["cap_hit" if r["truncated"] else "stopped"][reason]+=1
    total=sum(counters["all"].values())
    assert total==len(groups)*(m["K"]+m["B"])
    out=dict(cell=m["cell"],split="dev",inputs=[source],tokenizer_sha256=guard.sha256_file(tokenizer_file),
             scorer_sha256=guard.sha256_file(guard.WS/"src/countdown_grade.py"),independent_samples=total,
             results=counters,agree_with_recorded_outcomes=total,
             scope="All independent base and fresh outputs, decoded and checked with the original literal "
                   "Equation: delimiter, first expression line, arithmetic syntax and target. Categories "
                   "describe attrition at the frozen endpoint.")
    path=guard.RUNS/("analysis/diagnostics/"+source["run_id"]+"_format.json")
    save(path,out)
    return path


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("run")
    print(calculate(parser.parse_args().run))
