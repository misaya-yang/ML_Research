"""Join previously archived bounds for the exact same Mistral-24 empirical laws."""

import argparse
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def by_id(rows):
    table = {row["pid"]: row for row in rows}
    assert len(rows) == len(table) == 24
    return table


def check(repo):
    goal = repo / "results/local_runs/icml-goal-20261202"
    laws_file = repo / "results/local_runs/a1-colab-premium-20261202/pilot-accuracy-qwen7b/law_counts.json"
    gate_file = goal / "cost_gate_mistral24.json"
    integer_file = goal / "occupancy_exact/integer_certified_panel.json"
    gate = json.loads(gate_file.read_text())
    integer = json.loads(integer_file.read_text())
    assert digest(laws_file) == integer["sources_sha256"]["law_counts.json"]
    assert gate["k"] == integer["k"] == 8
    laws = by_id(json.loads(laws_file.read_text()))
    uppers = by_id(gate["by_problem"])
    numerators = by_id(integer["per_problem"])
    assert laws.keys() == uppers.keys() == numerators.keys()
    rows = []
    for pid, raw in laws.items():
        cert = numerators[pid]
        stored = uppers[pid]
        weights = raw["counts"]
        n = sum(weights)
        assert n == cert["valid"] == raw["valid"] and len(weights) == stored["labels"]
        assert Counter(weights) == {int(k): v for k, v in cert["multiplicity_of_positive_counts"].items()}
        z = {j: sum(F(w, n) ** j for w in weights) for j in range(1, 9)}
        early = (1 + sum(z[j] for j in range(1, 8))) / z[8]
        assert float(early) == stored["exact_early"]
        recursive = 8 * z[2] * z[4] / z[8]
        cftp_lo, cftp_hi = map(F, cert["E_effective_calls"])
        assert 0 < cftp_lo <= cftp_hi
        # Section 2 of the literal common-uniform gate, j=1, J=2,
        # single source, degree 8, unit price. At most the initial unanimous
        # trial and two stage-one unanimous trials can precede its first pilot.
        pilot_size, main_size = 256 * 8 * 2, 4096 * 2 * 8**2
        assert len(weights) < pilot_size  # pair-count estimate must be positive
        literal_gate_lower = (pilot_size + main_size) * (1 - z[8])**3
        baseline_upper = min(early, recursive, cftp_hi)
        assert literal_gate_lower >= baseline_upper
        # cost_gate.py rounds its rational upper bound upward to 12 decimal
        # places, then converts to binary64 for JSON. Move one binary64 step
        # up to preserve the upper-bound direction after the round trip.
        upper = F(math.nextafter(stored["prefix_upper"], math.inf))
        lower = min(cftp_lo, early, recursive) / upper
        point = min(early, recursive, (cftp_lo + cftp_hi) / 2) / F(cert["unchanged_progressive"])
        assert 0 < lower <= point
        rows.append({"pid": pid, "valid": n, "prefix_upper": str(upper),
                     "baseline_lower": str(min(cftp_lo, early, recursive)),
                     "baseline_over_prefix_lower": str(lower), "point_ratio": float(point),
                     "literal_gate_lower": str(literal_gate_lower),
                     "literal_gate_lower_over_best_baseline_upper": str(literal_gate_lower / baseline_upper)})
    lowers = sorted(F(row["baseline_over_prefix_lower"]) for row in rows)
    boundary = F(2**16, 48 * 857)
    # k=2, U3: at a tie with 2 distinct labels, the next two samples resolve
    # with probability 2/9, or return to the tie with probability 2/9.
    success_from_tie = F(2, 9) / (1 - F(2, 9))
    fast_mass = F(1, 3) + F(2, 3) * success_from_tie
    ax, px, target, s2 = fast_mass / 3, F(1, 3), F(1, 3), F(1, 3)
    dx = px**2 + (1 - px)**2
    coin1, coin2 = ax * dx / px**2, s2 / dx
    fallback = 1 - fast_mass
    assert coin1 * coin2 == ax / target and 1 - coin1 * coin2 == fallback
    # The same two residual draws give insertion envelope 3 when distinct, 6
    # when equal. A threshold can be tuned using the true evaluation law here.
    envelopes = {3: F(2, 3), 6: F(1, 3)}
    scale = math.comb(4, 2) * s2
    local_success = scale * sum(p / h for h, p in envelopes.items())
    thresh_success = max(scale * sum(p for h, p in envelopes.items() if h <= m) / m for m in envelopes)
    assert (local_success, thresh_success) == (F(5, 9), F(4, 9))
    uniform_gate_proof = repo / "experiments/pro_screen/theory_review_20261130/uniform_exact_powering_matched_upper.md"
    return {"source_sha256": {str(p.relative_to(repo)): digest(p) for p in (
                laws_file, gate_file, integer_file, goal / "cost_gate.py", goal / "occupancy_exact/panel.py",
                uniform_gate_proof)},
            "panel": {"k": 8, "tasks": len(rows), "valid_draws": sum(row["valid"] for row in rows),
                      "median_point": median(row["point_ratio"] for row in rows),
                      "point_over_1_5": sum(row["point_ratio"] > 1.5 for row in rows),
                      "median_lower_exact": str(median(lowers)), "median_lower": float(median(lowers)),
                      "middle_lower_pair": [float(x) for x in lowers[11:13]],
                      "certified_strictly_over_1_5": sum(x > F(3, 2) for x in lowers),
                      "literal_gate_lower_over_best_baseline_upper_min": min(
                          float(F(row["literal_gate_lower_over_best_baseline_upper"])) for row in rows)},
            "uniform_family_bound_at_k16": {"ratio": str(boundary), "decimal": float(boundary)},
            "two_label_fast_path_k2_uniform3": {"fast_mass_by_label": str(ax), "fallback_chance": str(fallback),
                 "coin_1": str(coin1), "coin_2": str(coin2), "fallback_acceptance": str(1 - coin1 * coin2),
                 "proposals_per_fallback": str(1 / fallback), "proposals_per_output": "1"},
            "matched_fixed_batch_k2_uniform3_n4": {"local_success": str(local_success),
                 "best_threshold_success": str(thresh_success), "local_calls": str(4 / local_success),
                 "best_threshold_calls": str(4 / thresh_success), "early_and_recursive_calls": "6"},
            "rows": rows}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", type=Path)
    p.add_argument("--out", type=Path, help="Write a new JSON file; default stdout")
    a = p.parse_args()
    text = json.dumps(check(a.repo), indent=2) + "\n"
    if a.out:
        with a.out.open("x") as f:
            f.write(text)
    else:
        print(text, end="")
