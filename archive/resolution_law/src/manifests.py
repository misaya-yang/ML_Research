"""Create immutable manifests from benchmark IDs and dev-only calibration receipts."""
import argparse
import json
from pathlib import Path
from statistics import median

from bank_common import digest, guard
from grading import grader_hash
from run_state import ledger, now

WS = guard.WS
MODELS = guard.REPO / "results/local_runs/ancestry-budget-20261125/models"
MATH_SYSTEM = r"Please reason step by step, and put your final answer within \boxed{}."
CD_RULE = "Use each listed number exactly once, using +, -, *, / and parentheses, to make the target."
CD_EXAMPLES = [
    {"role": "user", "content": "Target: 89\nNumbers: [57, 43, 11]"},
    {"role": "assistant", "content": "Equation: 43+57-11"},
    {"role": "user", "content": "Target: 81\nNumbers: [25, 14, 70]"},
    {"role": "assistant", "content": "Equation: 70+25-14"},
]
CONFIG = {
    "L1": ("QM15", 0.7, 1024, 4, 8, [.15,.35,.6,.85]),
    "L2": ("Q3", 0.6, 4096, 4, 6, [.15,.4,.7]),
    "L3": ("QM15", 1.0, 32, 8, 8, [1,2,4,7]),
    "L3b": ("QM15", 0.7, 384, 4, 8, [.15,.35,.6,.85]),
    "L4": ("Q3", 0.7, 512, 4, 8, [.15,.35,.6,.85]),
    "L5": ("Q3", 0.7, 1024, 4, 8, [.15,.35,.6,.85]),
}
NAMES = {"QM15": "qmath-4bit", "Q3": "qwen3-1.7b-4bit"}


def write_manifest(name, data):
    path = WS / "manifests" / (name + ".json")
    if path.exists():
        old = json.loads(path.read_text())
        if {k:v for k,v in old.items() if k != "created_utc"} != data:
            raise ValueError(f"Existing manifest differs: {path}")
    else:
        with path.open("x") as f:
            json.dump(dict(data,created_utc=now()), f, indent=2, allow_nan=False)
            f.write("\n")
    sha = guard.sha256_file(path)
    if sha not in guard.LEDGER.read_text():
        ledger(name + " · FROZEN", [f"manifest: {path.relative_to(guard.REPO)} sha256 {sha}",
               "purpose: " + data["purpose"], "expected rows: " + str(data["expect_rows"])])
    return path


def calibration(cell, model):
    run = f"B_cal_{cell}_{model}_dev_v1"
    rows = guard.load_sealed_rows(run)
    guard.assert_split(rows, "dev")
    if not rows or any(r["purpose"] != "calibration" or r["kind"] != "fresh" or r["cell"] != cell for r in rows):
        raise ValueError(run)
    return rows


def choose_cd():
    for model in ("QM15", "Q3"):
        rows = calibration("L3", model)
        if sum(r["format_ok"] for r in rows)/len(rows) >= .9:
            return model
    raise ValueError("Neither predeclared Countdown model reached the dev format requirement")


def make_llm(cell, split, purpose, variant=None):
    name, temp, cap, b, k, grid = CONFIG[cell]
    data = json.loads((WS / "splits.json").read_text())
    ids = data["cells"][cell][split]
    inputs = []
    if purpose == "calibration":
        assert split == "dev"
        name = variant or name
        n = 32 if cell == "L3" else 16
        ids = ids[:n]
        b, k, depths = 0, (4 if cell != "L2" else 2), []
        label = f"B_cal_{cell}_{name}_dev_v1"
    else:
        if cell in ("L3","L3b"):
            name = choose_cd()
            inputs.append("B_cal_L3_QM15_dev_v1")
            if name == "Q3":
                inputs.append("B_cal_L3_Q3_dev_v1")
        if cell == "L3":
            depths = grid
        else:
            rows = calibration(cell, name)
            inputs.append(f"B_cal_{cell}_{name}_dev_v1")
            length = median(r["gen_len"] for r in rows)
            depths = [max(1,min(cap-1,round(f*length))) for f in grid]
            assert len(set(depths)) == len(grid)
        if purpose == "gate_smoke":
            assert split == "dev" and cell in ("L1","L3")
            ids = ids[:guard.prereg()["minimums"][cell+"_dev_problems"]]
            label = f"G0_{cell}_dev_v1"
        else:
            label = f"{cell}_bank_{split}_v1"
    model = MODELS / NAMES[name]
    index = model / "model.safetensors.index.json"
    pool = "MBPP" if cell=="L4" else "countdown" if cell in ("L3","L3b") else "math"
    problems_file = guard.RUNS / f"archives/{pool}_problems.json"
    system = MATH_SYSTEM
    if cell == "L3":
        system = CD_RULE + " Reply with the arithmetic expression only."
    elif cell == "L3b":
        system = CD_RULE + " Reason briefly, then put your final arithmetic expression on a line beginning with Equation:."
    elif cell=="L4":
        system="Return only the complete Python solution in one fenced python code block. Use the function name and argument order in the public test. Do not include tests."
    prompt = dict(system=system, examples=CD_EXAMPLES if cell == "L3" else [],
                  assistant_prefill="Equation: " if cell == "L3" else "", thinking=cell == "L2")
    config = json.loads((model/"config.json").read_text())
    eos = config["eos_token_id"]
    sampler = dict(temperature=temp, top_p=.95, eos=eos if isinstance(eos,list) else [eos],
                   distribution="mlx-lm apply_top_p(logprobs, top_p) then categorical(logits/temperature)",
                   tokenizer_sha=guard.sha256_file(model/"tokenizer.json"),
                   template_config_sha=guard.sha256_file(model/"tokenizer_config.json"))
    model_sha = guard.sha256_file(index)
    count = k+b+b*k*len(depths)
    selected_grader=grader_hash
    if cell=="L4":
        from mbpp_grade import grader_hash as selected_grader
    manifest = dict(cell=cell, split=split, purpose=purpose, problem_ids=ids, problem_ids_sha=digest(ids),
        splits_sha256=guard.sha256_file(WS/"splits.json"), model_path=str(model), model_index=str(index),
        model_sha=model_sha, model=name, sampler=sampler, prompt=prompt, cap=cap, B=b, K=k, depths=depths,
        sampler_hash=digest(dict(model_sha=model_sha,sampler=sampler,prompt=prompt,cap=cap)),
        seeds_rule="SHA256(JSON([run_id,problem_id,kind,base,tau,lane]))[:64 bits] >> 1; independently keyed MLX draw per token",
        rows_per_problem=count, expect_rows=len(ids)*count, grader="macOS MBPP sandbox ten-second assertions" if cell=="L4" else "math-verify 0.9.0 / canonical Countdown",
        grader_sha=selected_grader(), problems_file=str(problems_file), problems_sha=guard.sha256_file(problems_file),
        max_batch=24 if cell == "L2" else 96, block_size=16 if purpose=="calibration" else 8,
        request_window=160, calibration_inputs=[dict(run_id=s,rows_sha256=guard.require_sealed(s)[0]["rows_sha256"]) for s in inputs])
    return write_manifest(label, manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("purpose", choices=["calibration", "gate_smoke", "atlas"])
    parser.add_argument("--cell", required=True, choices=list(CONFIG))
    parser.add_argument("--split", choices=["dev","test"], default="dev")
    parser.add_argument("--model", choices=list(NAMES))
    a = parser.parse_args()
    print(make_llm(a.cell,a.split,a.purpose,a.model))
