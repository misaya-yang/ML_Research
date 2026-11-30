"""Expose the registered measurement rules and verified theorem inventory as report fields."""
import json
import re
from bank_common import guard
from run_state import save


def calculate():
    prm=guard.prereg();definitions=prm["definitions"]
    atlas_path=guard.RUNS/"analysis/atlas/atlas.json"
    atlas=json.loads(atlas_path.read_text())
    gate_path=guard.RUNS/"analysis/gates/G1.json"
    gate=json.loads(gate_path.read_text())
    assert gate["atlas_sha256"]==guard.sha256_file(atlas_path) and gate["verdict"]
    plan_path=guard.REPO/"WEEKEND_MASTER_PLAN.md"
    proof=guard.REPO/"theory/proofs/resolution_law.md"
    proved=re.findall(r"^## (T\d+)\..*\[PROVED\+CHECKED\]$",proof.read_text(),flags=re.M)
    for name in proved:
        assert (guard.RUNS/"reviews/redteam"/(name+".md")).is_file()
    area=re.search(r"over c in \[([0-9.]+), ([0-9.]+)\]",definitions["signed_area_A"])
    confidence=re.search(r"(\d+)%",definitions["classified_cell"])
    block=re.search(r"root batch of (\d+) roots",definitions["cluster"])
    reduced=re.search(r"if ≥ (\d+) classified: freeze those",plan_path.read_text())
    if not all((area,confidence,block,reduced)):raise ValueError("The report could not resolve a frozen rule")
    reps=sorted({c["n_bootstrap"] for c in atlas["cells"] if c["split"]=="dev"})
    data=dict(prereg_sha256=guard.sha256_file(guard.WS/"PREREG_GATES.json"),plan_sha256=guard.sha256_file(plan_path),
              g1_sha256=guard.sha256_file(gate_path),atlas_sha256=guard.sha256_file(atlas_path),
              proof_sha256=guard.sha256_file(proof),proved_checked=proved,proved_checked_count=len(proved),
              area_low=float(area[1]),area_high=float(area[2]),confidence_percent=int(confidence[1]),
              classification_max_halfwidth=prm["G1"]["ci_halfwidth_max_for_classification"],
              roots_per_cluster=int(block[1]),bootstrap_counts=reps,reduced_g2_minimum_classified=int(reduced[1]))
    save(guard.RUNS/"analysis/reporting/protocol.json",data)
    return data


if __name__=="__main__":calculate()
