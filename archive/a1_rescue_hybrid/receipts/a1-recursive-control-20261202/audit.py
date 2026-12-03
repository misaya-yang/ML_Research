"""Read the reported 24-task evidence and strengthen only the published numerator."""

from argparse import ArgumentParser
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
from statistics import median


def read(root):
    original = root / "results/a1_colab"
    counts = (
        root
        / "results/local_runs/a1-colab-premium-20261202/pilot-accuracy-qwen7b/law_counts.json"
    )
    cert = original / "analysis/occupancy_exact/integer_certified_panel.json"
    saved = json.loads(cert.read_text())
    digest = sha256(counts.read_bytes()).hexdigest()
    assert digest == saved["sources_sha256"][counts.name]
    laws = {d["pid"]: d for d in json.loads(counts.read_text())}
    rows = []
    for d in saved["per_problem"]:
        w = laws[d["pid"]]["counts"]
        n = sum(w)
        z = {j: sum(F(x, n) ** j for x in w) for j in range(1, 9)}
        rec = 8 * z[2] * z[4] / z[8]
        direct = (1 + sum(z[j] for j in range(1, 8))) / z[8]
        assert abs(float(direct) / d["unchanged_rejection"] - 1) < 1e-10
        c_lo, c_hi = map(F, d["E_effective_calls"])
        lo, hi = map(float, (min(c_lo, direct), min(c_hi, direct)))
        den = d["unchanged_progressive"]
        old = (lo + hi) / (2 * den)
        assert abs(old / d["R_midpoint"] - 1) < 1e-10
        lower, upper = d["ratio_numerical95_with_tail"]
        new = (min(float(rec), (lo + hi) / 2)) / den
        new_lo = lower * min(float(rec), lo) / lo
        new_hi = upper * min(float(rec), hi) / hi
        rows.append(
            {
                "pid": d["pid"],
                "recursive_mean_valid_draws": str(rec),
                "original_ratio": old,
                "strengthened_ratio": new,
                "propagated_pointwise_numeric_bounds": [new_lo, new_hi],
            }
        )
    assert len(rows) == len(laws) == 24
    return {
        "source_hashes": {
            str(counts.name): digest,
            str(cert.name): sha256(cert.read_bytes()).hexdigest(),
        },
        "summary": {
            "original_median": median(r["original_ratio"] for r in rows),
            "new_median": median(r["strengthened_ratio"] for r in rows),
            "over_1p5_point": sum(r["strengthened_ratio"] >= 1.5 for r in rows),
            "over_1p5_lower": sum(
                r["propagated_pointwise_numeric_bounds"][0] >= 1.5 for r in rows
            ),
            "over_1p5_upper": sum(
                r["propagated_pointwise_numeric_bounds"][1] >= 1.5 for r in rows
            ),
            "less_than_one": [r["pid"] for r in rows if r["strengthened_ratio"] < 1],
        },
        "rows": rows,
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    d = read(a.root)
    with a.output.open("x") as out:
        json.dump(d, out, indent=2)
        out.write("\n")
    print(d["summary"])
