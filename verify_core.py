"""Recompute the headline checks from retained receipts, not new inference."""
from collections import Counter
from fractions import Fraction
import gzip
import importlib.util
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent


def read(path):
    path = ROOT / path
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as f:
        return json.load(f)


agent = read("archive/dead_directions/shared_assumption/official-score-receipt.json")
pools, counts, passes = Counter(), Counter(), 0
for case in agent["cases"]:
    labels = case["patch_to_grade_by_alias"]
    n = sum(labels.values())
    passes += n
    pools["all_right" if n == len(labels) else "all_wrong" if n == 0 else "mixed"] += 1
    for arm, entry in case["scores"].items():
        assert labels[entry["label"]] == entry["pass"], (case["case"], arm)
        counts[arm] += labels[entry["label"]]
assert len(agent["cases"]) == 4 and passes == 9 and pools == {"all_right": 1, "all_wrong": 2, "mixed": 1}
assert dict(counts) == agent["summary"]["correct_counts"]
print("Agent: 4 tasks, 9/20 passing candidates, 2 tasks with no passing candidate:", dict(counts))

ast = "archive/dead_directions/agent_correctness/paired_ceiling/format-tests-13453"
observations = read(ast + "/runs.json.gz")["observations"]
forms = {arm: [sum(t["exit"] == 0 for t in observations[str(i)][arm]) for i in range(5)] for arm in ("callable", "string")}
score = read(ast + "/scores.json")
assert {i for i,v in score["official_correct"].items() if v} == {"0", "4"} and score["shortest_submission"] == "0"
assert forms == {"callable": [9]*5, "string": [9, 0, 0, 0, 9]}
print("Astropy #13453:", forms, "passing shortest candidate already picked")

a1 = read("archive/a1_rescue_hybrid/receipts/a1-recursive-control-20261202/audit.json")
spec = importlib.util.spec_from_file_location("a1_recursion_audit", ROOT / "archive/a1_rescue_hybrid/receipts/a1-recursive-control-20261202/a1_recursion_audit.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)
assert replay.read(ROOT) == a1
exact = read("archive/a1_rescue_hybrid/receipts/a1-exact-receipt-crosscheck-20261202/results.json")
lower = [Fraction(r["baseline_over_prefix_lower"]) for r in exact["rows"]]
assert median(lower) == Fraction(exact["panel"]["median_lower_exact"])
assert sum(r > Fraction(3, 2) for r in lower) == 13
ratios = [x["strengthened_ratio"] for x in a1["rows"]]
assert len(ratios) == 24 and median(ratios) == a1["summary"]["new_median"] and sum(r > 1.5 for r in ratios) == 20
assert all(Fraction(x["recursive_mean_valid_draws"]) > 0 for x in a1["rows"])
eval_path = "archive/a1_rescue_evaluation"
aime = read(eval_path + "/phase0/data/phase0_summary.json")
concentration = read(eval_path + "/phase1/data/phase1_final.json")
assert aime["N"] == 60 and aime["gate"]["verdict"] == "PASS"
assert all(concentration["by_k"][k]["pr_v2"]["acc"] < concentration["by_k"][k]["topmass_rule"]["acc"] for k in ("4", "5"))
print(f"A1: {len(ratios)} development distributions; {median(ratios):.5f} median call ratio, 20/24 >1.5; 60 AIME; top-mass rule better")

e6 = read("archive/dead_directions/diffusion_audit/e6_summary.json")
delta, low, high = e6["paired"]["mdg_win+bank vs reweight_bank+iid_N"]["dTV"]
assert e6["units"] == 128 and 0 < delta and low < 0 < high
print(f"E6: 128 units, paired TV delta {delta:+.5f} [{low:+.5f}, {high:+.5f}]")
