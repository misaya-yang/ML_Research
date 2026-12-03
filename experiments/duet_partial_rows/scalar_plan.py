"""Certify scalar-query budgets against the frozen 5% margin in native token IDs."""

import argparse
import csv
from fractions import Fraction as F
from hashlib import sha256
import gzip
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MARGIN = F(1, 200)
GAMMA = F(1, 20)
SCALE = 10**13


def down(x):
    return (x * SCALE).__floor__()


def up(x):
    return (x * SCALE).__ceil__()


def f(c, d, b, a, x):
    return min(d, a * x) - (1 + GAMMA) * min(c, b * x)


def endpoints(c, d, b, a, cap=F(1)):
    old = min(cap, c / b) if b else F(0)
    new = min(cap, d / a) if a else F(0)
    vals = [(f(c, d, b, a, x), x) for x in {F(0), old, new, cap}]
    lo = min(vals)
    hi = min((-v, x) for v, x in vals)
    return lo[0], -hi[0], lo[1], hi[1]


def features(row):
    b, a = map(F, (row["b"], row["A"]))
    cs = [(t, F(c), F(d)) for t, c, d in row["children"]]
    if a == b:
        assert all(c == d for _, c, d in cs)
        total = sum(c for _, c, _ in cs)
        discount = GAMMA * max(0, total - b)
        weights = [(GAMMA * c, t) for t, c, d in cs]
        widths = [
            (GAMMA * c * min(F(1), b / total) if total else F(0), t) for t, c, d in cs
        ]
        lo = -GAMMA * min(total, b)
        return {
            "weights": weights,
            "cost": discount,
            "lo": lo,
            "hi": F(0),
            "box": widths,
            "boxlo": lo,
            "boxhi": F(0),
            "rounding_loss": F(0),
        }
    widths = []
    lo = hi = need_min = need_max = F(0)
    box = []
    for t, c, d in cs:
        bottom, top, x, y = endpoints(c, d, b, a)
        lo += bottom
        hi += top
        widths.append((top - bottom, t))
        need_min += x
        need_max += y
        box.append((t, c, d, max(x, y)))
    factor = 1 / max(F(1), sum(x for t, c, d, x in box))
    boxlo = boxhi = F(0)
    boxwidth = []
    for t, c, d, x in box:
        bottom, top, _, _ = endpoints(c, d, b, a, x * factor)
        boxlo += bottom
        boxhi += top
        boxwidth.append((top - bottom, t))
    return {
        "weights": widths,
        "cost": F(0),
        "lo": lo,
        "hi": hi,
        "box": boxwidth,
        "boxlo": boxlo,
        "boxhi": boxhi,
        "rounding_loss": (a + (1 + GAMMA) * b)
        * (max(0, need_min - 1) + max(0, need_max - 1)),
    }


def dynamic(regular, groups, limit, lower):
    rounding = down if lower else up
    penalties = up if lower else down
    curve = np.zeros(limit + 1, dtype=np.int64)
    top = [rounding(x[0]) for x in regular[:limit]]
    curve[1 : len(top) + 1] = np.cumsum(top, dtype=np.int64)
    curve[len(top) + 1 :] = curve[len(top)]
    saved = [curve]
    bands = []
    for cost, items in groups:
        w = [rounding(x[0]) for x in items[:limit]]
        band = np.maximum(0, np.r_[0, np.cumsum(w, dtype=np.int64)] - penalties(cost))
        better = curve.copy()
        for q, v in enumerate(band[1:], 1):
            if v:
                np.maximum(better[q:], curve[:-q] + v, out=better[q:])
        curve = better
        bands.append(band)
        saved.append(curve)
    return curve, bands, saved


def first(values, boundary):
    # A strict decrease below twice the margin is required.
    return next((i for i, v in enumerate(values) if int(v) > boundary), None)


def signature(path):
    return sha256(path.read_bytes()).hexdigest()


def hard_lower(weights, need):
    weights.sort(reverse=True)
    total = 0
    for k, (w, _) in enumerate(weights, 1):
        total += up(w)
        if total > need * SCALE:
            return k
    return None


def solve(target, rows, panel):
    scale = 64
    base_lo = sum(F(r["margin_lo"]) for r in panel["rows"])
    base_hi = sum(F(r["margin_hi"]) for r in panel["rows"])
    tail_lo = base_lo - sum(F(r["margin_min"]) for r in rows)
    tail_hi = base_hi - sum(F(r["margin_max"]) for r in rows)
    rounding_loss = F(0)
    regular = []
    groups = []
    boxtotal = []
    max_error = F(0)
    lo, hi = tail_lo, tail_hi
    boxlo, boxhi = lo, hi
    for row in rows:
        v = features(row)
        rounding_loss += v["rounding_loss"]
        key = (row["doc"], row["u"])
        lo += v["lo"]
        hi += v["hi"]
        boxlo += v["boxlo"]
        boxhi += v["boxhi"]
        max_error = max(
            max_error, abs(v["hi"] - v["lo"] - F(row["frozen_full_row_width"]))
        )
        items = sorted(
            [(w, key + (t,)) for w, t in v["weights"] if w], key=lambda x: (-x[0], x[1])
        )
        if v["cost"]:
            groups.append((v["cost"], items))
        else:
            regular.extend(items)
        boxtotal.extend((w, key + (t,)) for w, t in v["box"] if w)
    assert max_error < F(1, 10**11)
    regular.sort(key=lambda x: (-x[0], x[1]))
    need = hi - lo - 2 * MARGIN * scale
    n = len(regular) + sum(len(items) for _, items in groups)
    limit = 16
    while True:
        limit = min(limit, n)
        lower, bands, prior = dynamic(regular, groups, limit, True)
        actual = first(lower, need * SCALE)
        if actual is not None:
            break
        if limit == n:
            raise ValueError("These rows cannot attain the requested width")
        limit *= 2
    upper, _, _ = dynamic(regular, groups, actual, False)
    necessary = first(upper, (need - rounding_loss) * SCALE)
    assert necessary == actual
    remaining = actual
    chosen = []
    for idx in reversed(range(len(groups))):
        possibilities = [
            k
            for k in range(min(remaining, len(bands[idx]) - 1) + 1)
            if prior[idx][remaining - k] + bands[idx][k] == prior[idx + 1][remaining]
        ]
        q = min(possibilities)
        chosen.extend(groups[idx][1][:q])
        remaining -= q
    chosen.extend(regular[:remaining])
    assert len(chosen) == actual
    # Hard rectangular subfamily of exposed coordinates. In the larger budget
    # relaxation, each probe outside the known rows may even reveal that entire
    # row. The unextracted rows are bounded by the frozen rank-192 width.
    box_need = boxhi - boxlo - 2 * MARGIN * scale
    assert boxlo <= -MARGIN * scale and boxhi >= MARGIN * scale
    restricted = hard_lower(boxtotal.copy(), box_need)
    tail_width = tail_hi - tail_lo
    cap = F(rows[-1]["frozen_full_row_width"]) + F(1, 10**12)
    pieces = int(tail_width // cap)
    optimistic = boxtotal + [(cap, (-1, i, -1)) for i in range(pieces)]
    optimistic.append((tail_width - pieces * cap, (-1, pieces, -1)))
    unrestricted = hard_lower(optimistic, box_need)
    # Every selected coordinate is in a row with at least this many neutral IDs.
    neutral_min = min(row["vocab_size"] - len(row["children"]) for row in rows)
    assert neutral_min > actual + 1
    return {
        "direction_target": target,
        "total_panel_interval": [float(lo / scale), float(hi / scale)],
        "rectangular_panel_interval": [float(boxlo / scale), float(boxhi / scale)],
        "candidate_rows": len(rows),
        "exposed_coordinates": n,
        "oversupplied_nonrecipient_rows": len(groups),
        "min_named_calls_for_width_less_than_0p01_within_candidate_rows": actual,
        "worst_width_upper_at_chosen_budget": float(
            (hi - lo - F(int(lower[actual]), SCALE)) / scale
        ),
        "worst_width_lower_at_previous_budget": float(
            (hi - lo - F(int(upper[actual - 1]), SCALE) - rounding_loss) / scale
        ),
        "minimum_named_calls_for_correct_sign_lower_restricted": restricted,
        "minimum_named_calls_for_correct_sign_lower_even_if_outside_rows_allowed": unrestricted,
        "sufficient_for_correct_sign_with_margin": actual,
        "max_abs_row_width_reconstruction_error": float(max_error),
        "stored_float_feasibility_correction_to_panel_width": float(
            rounding_loss / scale
        ),
        "min_neutral_labels_in_candidate_rows": neutral_min,
    }, [coord for _, coord in chosen]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    with gzip.open(HERE / "rows.jsonl.gz", "rt") as f:
        rows = list(map(json.loads, f))
    panel = json.loads(args.panel.read_text())
    out = []
    plans = []
    for target, src in (("qwen", "gpt2"), ("gpt2", "qwen")):
        selected = sorted(
            (r for r in rows if r["target"] == target), key=lambda r: r["rank"]
        )
        stats, plan = solve(target, selected, panel["panels"][src + "_native"])
        plans.extend((target, *v) for v in plan)
        out.append(stats)
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "named_plan.tsv").open("x", newline="") as f:
        wr = csv.writer(f, delimiter="\t", lineterminator="\n")
        wr.writerow(("target", "doc", "parent_native_id", "next_native_id"))
        wr.writerows(plans)
    with (args.out / "named.json").open("x") as f:
        json.dump(
            {
                "coefficient_sha256": signature(HERE / "rows.jsonl.gz"),
                "source_panel_sha256": signature(args.panel),
                "solver_grid_scale": SCALE,
                "directions": out,
            },
            f,
            indent=2,
        )
        f.write("\n")
    print(out)


if __name__ == "__main__":
    main()
