"""Select native GPT-2 parent rows for a guaranteed top-20 width criterion."""

import argparse
import csv
from fractions import Fraction as F
import gzip
from hashlib import sha256
import json
from pathlib import Path

from scalar_plan import SCALE, down
from top_rows import upper_row


def solve(panel, out, log_error=F(0)):
    if not 0 <= log_error < F(1, 2):
        raise ValueError(
            "The absolute per-token log-probability error must be in [0,1/2)"
        )
    here = Path(__file__).resolve().parent
    src = here / "reverse_top32_candidates.jsonl.gz"
    with gzip.open(src, "rt") as f:
        rows = list(map(json.loads, f))
    assert len(rows) == 64 * 32 and len({(r["doc"], r["u"]) for r in rows}) == len(rows)
    docs = json.loads(panel.read_text())["panels"]["qwen_native"]["rows"]
    start = sum(F(r["margin_hi"]) - F(r["margin_lo"]) for r in docs)
    candidates = []
    for row in rows:
        base = F(row["frozen_full_row_width"])
        # Deliberately reserve 1e-12 per row before rounding down the reduction.
        a, b = F(row["A"]), F(row["b"])
        lip = F(1, 20) * b if a == b else max(a, F(21, 20) * b)
        # Both originals lie within log_error of the same reported log p.
        # The visible coordinates have l1 discrepancy at most exp(2e)-1.
        visible = lip * 2 * log_error / (1 - 2 * log_error)
        gain = max(0, down(base - upper_row(row, 20) - visible - F(1, 10**12)))
        candidates.append((gain, row["rank"], row["doc"], row["u"]))

    def prefix(order):
        used = []
        acc = 0
        for entry in order:
            used.append(entry)
            acc += entry[0]
            if (start - F(acc, SCALE)) / 64 < F(1, 100):
                return len(used), float((start - F(acc, SCALE)) / 64), used
        return None, float((start - F(acc, SCALE)) / 64), used

    old_n, old_width, _ = prefix(candidates)
    new_n, new_width, order = prefix(
        sorted(candidates, key=lambda c: (-c[0], c[2], c[3]))
    )
    out.mkdir(parents=True, exist_ok=True)
    with (out / "top20_reverse_plan.tsv").open("x", newline="") as dest:
        w = csv.writer(dest, delimiter="\t", lineterminator="\n")
        w.writerow(
            (
                "query_no",
                "cached_full_width_rank",
                "doc",
                "parent_native_id",
                "width_reduction_lower_by_1e13",
            )
        )
        for i, (gain, rank, doc, token) in enumerate(order, 1):
            w.writerow((i, rank, doc, token, gain))
    stats = {
        "target": "gpt2",
        "candidate_input_sha256": sha256(src.read_bytes()).hexdigest(),
        "candidate_rows": len(rows),
        "observation": "20 largest unrenormalized native probabilities plus IDs",
        "old_full_width_order_sufficient_queries": old_n,
        "old_upper_width": old_width,
        "top20_gain_order_sufficient_queries": new_n,
        "new_upper_width": new_width,
        "scored_outputs_observed": 0,
        "minimum": False,
        "meaning": "Counts from computable upper bounds; the true optimal top-20 query count may be lower.",
    }
    if log_error:
        stats["certified_abs_logp_error_per_reported_id"] = str(log_error)
    with (out / "top20_reverse.json").open("x") as f:
        json.dump(stats, f, indent=2)
        f.write("\n")
    return stats


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("panel", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--log-error", type=F, default=F(0))
    a = p.parse_args()
    print(solve(a.panel, a.out, a.log_error))
