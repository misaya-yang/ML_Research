"""Exact query-budget completion probabilities for deterministic-cost attempts."""

import csv
import hashlib
import json
import math
from pathlib import Path
import statistics

from pilot_table import EVENTS, SHAPES, event_masses

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/pro_screen/a1_gpu_confirmation"
CONFIG = Path(__file__).with_name("deadline_protocol.json")
ROUTED = dict(zip(EVENTS, ("pair", "3p2q", "2p3q", "pair")))


def hits(s, attempts):
    if not attempts:
        return 0.
    return 1. if s == 1 else -math.expm1(attempts * math.log1p(-s))


def chance(row, method, budget, learned):
    success = {"pair": row["Z"], "3p2q": row["success_3p2q"], "2p3q": row["success_2p3q"]}
    if method in ("paired", "fixed_3p2q", "fixed_2p3q"):
        shape = {"paired": "pair", "fixed_3p2q": "3p2q", "fixed_2p3q": "2p3q"}[method]
        return hits(success[shape], budget // sum(SHAPES[shape]))
    if budget < 4:
        return hits(success["pair"], budget // 2)
    completed = hits(success["pair"], 2)
    policy = ROUTED if method == "routed" else learned
    for event, shape in policy.items():
        completed += row["mass"][event] * hits(success[shape], (budget-4)//sum(SHAPES[shape]))
    return min(1., completed)


def main():
    config = json.loads(CONFIG.read_text())
    learned = json.loads((OUT/"dev_policy_lock.json").read_text())["policy"]
    with (OUT/"expected_costs.csv").open() as stream:
        rows = []
        for record in csv.DictReader(stream):
            if record["resolution"] != "native":
                continue
            row = {key: float(record[key]) for key in ("Z", "p2", "q2", "success_3p2q", "success_2p3q",
                                                       "route_3p2q_mass", "route_2p3q_mass", "tie_mass")}
            row.update(panel=record["panel"], mass=event_masses(row))
            rows.append(row)
    points, quantiles = [], {}
    for panel in ("unseen_validation", "unseen_train256", "pooled_unseen", "bridge"):
        sample = [row for row in rows if row["panel"] == panel or (panel == "pooled_unseen" and row["panel"] != "bridge")]
        quantiles[panel] = {}
        for method in config["methods"]:
            def completion(budget):
                return statistics.fmean(chance(row, method, budget, learned) for row in sample)
            last = 0.
            for budget in config["budgets"]:
                rate = completion(budget)
                assert 0 <= last <= rate <= 1
                last = rate
                points.append({"panel": panel, "n": len(sample), "method": method, "budget": budget, "completion": rate})
            cutoffs = {}
            for fraction in (.5, .95, .99):
                lo, hi = 0, 2
                while completion(hi) < fraction:
                    lo, hi = hi, 2*hi
                while hi-lo > 1:
                    mid = (lo+hi)//2
                    if completion(mid) >= fraction:
                        hi = mid
                    else:
                        lo = mid
                assert completion(hi-1) < fraction <= completion(hi)
                cutoffs[str(fraction)] = hi
            quantiles[panel][method] = cutoffs
    with (OUT/"deadline_curves.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=points[0])
        writer.writeheader()
        writer.writerows(points)
    receipt = {"protocol_sha256": hashlib.sha256(CONFIG.read_bytes()).hexdigest(), "quantiles": quantiles}
    (OUT/"deadline_quantiles.json").write_text(json.dumps(receipt, indent=2)+"\n")
    print(json.dumps(quantiles["pooled_unseen"]))


if __name__ == "__main__":
    main()
