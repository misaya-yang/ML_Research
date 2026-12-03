"""Tiny exact counterexample for lifting next-token scores to answer scores."""

import argparse
from fractions import Fraction as F
import json
from pathlib import Path


def audit(k):
    p = {"A": F(2 * k, 2 * k + 1), "B": F(1, 2 * k + 1), "C": F(0)}
    rows = []
    for secret in (0, k - 1):
        for a in (F(1, 4), F(1, 2)):
            q = {"A": F(0), "B": F(0), "C": F(0)}
            for j in range(k):
                at_slot = a if j == secret else F(0)
                next_token = {"A": at_slot, "B": F(1, 2), "C": F(1, 2) - at_slot}
                assert sum(next_token.values()) == 1
                for name, mass in next_token.items():
                    q[name] += mass / k
            products = {label: p[label] * q[label] for label in p}
            z = sum(products.values())
            assert products["A"] / z == (F(1, 2) if a == F(1, 4) else F(2, 3))
            final_A = F(5, 6) * F(3, 5) + F(a == F(1, 2), 6)
            assert final_A == products["A"] / z
            rows.append(
                {
                    "secret_for_verifier": secret,
                    "at_secret_A": str(a),
                    "marginal_q_A": str(q["A"]),
                    "product_A": str(products["A"] / z),
                    "unscored_pair_expected_total_draws": str(2 / z),
                }
            )
    # On an all-ordinary transcript, stop after m distinct slots. Before
    # touching the secret, both worlds have exactly the same observation law.
    for m in range(k + 1):
        mean_reads = F(sum(min(rank, m) for rank in range(1, k + 1)), k)
        exact = F(m * (2 * k - m + 1), 2 * k)
        assert mean_reads == exact
        assert exact >= F(k + 1, 2) * F(m, k)
    return {
        "K": k,
        "rows": rows,
        "average_informative_visits_lower": str(F(k + 1, 12)),
        "complete_scan_mean_slots": str(F(k + 1, 2)),
        "optimal_cheap_score_mean_visits": str(F(1, 6) * F(k + 1, 2)),
        "q_sample_only_lower": str(F(2 * k, 3)),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    path = parser.parse_args().output
    result = [audit(k) for k in (2, 8, 32)]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as file:
        json.dump(result, file, indent=2)
        file.write("\n")
    print([(r["K"], r["average_informative_visits_lower"]) for r in result])
