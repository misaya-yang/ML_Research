"""Development-only allocation table for the two failed-pair pilot.

The primary method stays locked. This supplementary comparator learns four
decisions on the original 64 articles before any new article scores are inspected.
"""

import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "experiments/pro_screen/product_batch"))
from asymmetric import one
from sampler import _REJECT, sample_block

EVENTS = ("neither", "q_only", "p_only", "both")
SHAPES = {"pair": (1, 1), "3p2q": (3, 2), "2p3q": (2, 3)}
OUT = ROOT / "results/pro_screen/a1_gpu_confirmation"


def event_masses(row, both=None):
    # In the old saved table G=sum(p^2 q^2) is recoverable from s_q and the q-only event.
    z, pp, qq = row["Z"], row["p2"], row["q2"]
    if both is None:
        two_k = row["success_2p3q"] / z - 3 + qq + 3*z
        g = (row["route_3p2q_mass"] - qq + two_k + pp*qq) / 2
        both = pp*qq - g
    mass = {"neither": row["tie_mass"] - both, "q_only": row["route_3p2q_mass"],
            "p_only": row["route_2p3q_mass"], "both": both}
    if min(mass.values()) < -1e-12 or abs(sum(mass.values()) - (1-z)**2) > 1e-12:
        raise ValueError("Failed pilot mass does not match its four possible events")
    return {name: max(0, value) for name, value in mass.items()}


def block_costs(row):
    return {"pair": row["paired"], "3p2q": row["fixed_3p2q"], "2p3q": row["fixed_2p3q"]}


def table_costs(row, mass, policy):
    each = 2 - row["Z"]
    p_cost = q_cost = each
    costs = block_costs(row)
    for event, action in policy.items():
        n, m = SHAPES[action]
        contribution = mass[event] * costs[action] / (n+m)
        p_cost += n * contribution
        q_cost += m * contribution
    return p_cost, q_cost


def sample_with_table(draw_p, draw_q, rng, policy):
    first = one(draw_p), one(draw_q)
    if first[0] == first[1]:
        return first[0], 1, 1
    second = one(draw_p), one(draw_q)
    if second[0] == second[1]:
        return second[0], 2, 2
    event = EVENTS[2*int(first[0] == second[0]) + int(first[1] == second[1])]
    n, m = SHAPES[policy[event]]
    p_calls = q_calls = 2
    while True:
        label = sample_block(draw_p, draw_q, rng, n, m)
        p_calls += n
        q_calls += m
        if label is not _REJECT:
            return label, p_calls, q_calls


def fit():
    path = ROOT / "results/pro_screen/asymmetric/expected_costs.csv"
    with path.open() as file:
        source = [r for r in csv.DictReader(file) if r["panel"] == "cross_native"]
    keys = ("Z", "p2", "q2", "success_2p3q", "route_3p2q_mass", "route_2p3q_mass",
            "tie_mass", "paired", "fixed_3p2q", "fixed_2p3q", "routed")
    rows = [{key: float(r[key]) for key in keys} for r in source]
    assert len(rows) == 64
    contributions = {event: {a: 0. for a in SHAPES} for event in EVENTS}
    original = dict(zip(EVENTS, ("pair", "3p2q", "2p3q", "pair")))
    for row in rows:
        mass = event_masses(row)
        costs = block_costs(row)
        assert math.isclose(sum(table_costs(row, mass, original)), row["routed"], rel_tol=1e-12)
        for event in EVENTS:
            for action in SHAPES:
                contributions[event][action] += mass[event]*costs[action]/len(rows)
    policy = {event: min(contributions[event], key=contributions[event].get) for event in EVENTS}
    # The mean loss is linear in the action choices, so four marginal minima
    # give the exact optimum over the 81 tables, including fixed-direction ties.
    pilot = sum(2*(2-r["Z"]) for r in rows)/len(rows)
    loss = pilot + sum(contributions[e][a] for e,a in policy.items())
    best = min(pilot+sum(contributions[e][a] for e,a in zip(EVENTS, actions))
               for actions in itertools.product(SHAPES, repeat=4))
    assert math.isclose(loss, best, rel_tol=1e-12)
    receipt = {"training": "Original 64 native-token articles only, equal document weights",
               "learning_rule": "Minimize exact expected total labels after the same two-pair pilot within the 3^4 tables; ties use pair, then 3p2q, then 2p3q. No holdout outcomes, gold labels or model forward outputs enter policy selection. Compare unaltered on each new article panel to independent pairs, previously preferred fixed 3p2q, and the already locked repeated-label rule.",
               "development_table_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
               "new_panel_lock_sha256": hashlib.sha256((OUT/"panel_lock.json").read_bytes()).hexdigest(),
               "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "events": list(EVENTS), "shapes": SHAPES, "policy": policy,
               "development_mean_queries": loss, "contributions_excluding_pilot": contributions}
    dest = OUT / "dev_policy_lock.json"
    content = json.dumps(receipt, indent=2) + "\n"
    if dest.exists() and dest.read_text() != content:
        raise ValueError("Development policy lock changed")
    dest.write_text(content)
    print(policy, loss)


if __name__ == "__main__":
    fit()
