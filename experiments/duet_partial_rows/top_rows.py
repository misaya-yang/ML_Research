"""Produce exactly realizable top-list counterfactuals on already frozen root rows."""

import argparse
import gzip
import json
from pathlib import Path
from fractions import Fraction as F

import numpy as np

from scalar_plan import GAMMA, SCALE, down, up, endpoints, f


def max_choices(row, k, head_mass, sign, exact=False):
    # K neutral IDs each receive head_mass/K, equally in both worlds. All
    # omitted entries are strictly smaller. One unused set of neutral IDs
    # accommodates any unused probability. The assembly does not read logits.
    convert = F if exact else float
    a, b = convert(row["A"]), convert(row["b"])
    head_mass = convert(head_mass)
    cap = head_mass / k * convert(F(1023, 1024))
    left = 1 - head_mass
    neutral = row["vocab_size"] - k - len(row["children"])
    assert neutral * cap >= left
    choices = []
    if exact:
        for t, c, d in row["children"]:
            c, d = F(c), F(d)
            peak = (
                min(cap, d / a)
                if sign > 0 and a
                else (min(cap, c / b) if sign < 0 and b else F(0))
            )
            y = sign * f(c, d, b, a, peak)
            if y > 0:
                choices.append((y / peak, t, peak, c, d))
        choices.sort(key=lambda v: (-v[0], v[1]))
        achieved = F(0)
        for slope, t, peak, c, d in choices:
            if not left:
                break
            take = min(peak, left)
            value = sign * f(c, d, b, a, take)
            if value > 0:
                achieved += value
                left -= take
            # If this prefix has negative payoff, keep its mass available
            # for other coordinates, or leave it with neutral IDs.
        return achieved
    cs, ds, ts = row["cs"], row["ds"], row["ts"]
    peak = (
        (np.minimum(cap, ds / a) if a else np.zeros_like(ds))
        if sign > 0
        else (np.minimum(cap, cs / b) if b else np.zeros_like(cs))
    )
    val = sign * (np.minimum(ds, a * peak) - 1.05 * np.minimum(cs, b * peak))
    mask = val > 0
    if not any(mask):
        return 0.0
    peak = peak[mask]
    cs = cs[mask]
    ds = ds[mask]
    ts = ts[mask]
    val = val[mask]
    rank = np.lexsort((ts, -val / peak))
    ps = peak[rank]
    cumulative = np.cumsum(ps)
    stop = int(np.searchsorted(cumulative, left, side="right"))
    fit = rank[:stop]
    total = float(val[fit].sum())
    left -= float(ps[:stop].sum())
    for i in rank[stop:]:
        if left <= 1e-17:
            break
        take = min(peak[i], left)
        actual = sign * (min(ds[i], a * take) - 1.05 * min(cs[i], b * take))
        if actual > 0:
            total += actual
            left -= take
    return total


def upper_row(row, k):
    # Unseen x has K observed entries >= x. Coordinate ranges at cap 1/(K+1)
    # can only exceed the actual remaining range. Include the aggregate cap
    # in nonreceiving rows. Use rationals, with per-row upward rounding later.
    a, b = F(row["A"]), F(row["b"])
    cap = F(1, k + 1)
    if a == b:
        return GAMMA * min(b, sum(min(F(c), b * cap) for t, c, d in row["children"]))
    total = F(0)
    for t, c, d in row["children"]:
        left_value, u, _, _ = endpoints(F(c), F(d), b, a, cap)
        total += u - left_value
    return min(F(row["margin_max"]) - F(row["margin_min"]) + F(1, 10**12), total)


def observed_pair(rows, k, base_lo, base_hi):
    # Choose a head mass per row, then optionally a shared fixed completed row
    # to place the sign threshold more centrally. Head masses are selected on
    # known root coefficients. Every final pair is re-evaluated with rationals.
    options = []
    grid = [F(i, 32) for i in range(1, 32)]
    for row in rows:
        opts = []
        for j, h in enumerate(grid):
            left_value = -max_choices(row, k, h, -1)
            u = max_choices(row, k, h, 1)
            opts.append((left_value, u, ("head", j)))
        # Both worlds can instead use exactly the same row attaining either
        # global endpoint; this is a valid (then uninformative) top-k return.
        for v, tag in [(row["margin_min"], "low"), (row["margin_max"], "high")]:
            opts.append((v, v, (tag, 0)))
        options.append(opts)
    # Seek, without presuming success, a pair which has a negative and a
    # positive endpoint as far apart from zero as possible. A multiplier
    # chooses between the realizable row options; certify the selected option.
    tail_lo = base_lo - sum(F(r["margin_min"]) for r in rows)
    tail_hi = base_hi - sum(F(r["margin_max"]) for r in rows)

    def at(t):
        chosen = [
            max(opts, key=lambda o: (1 - t) * o[1] - t * o[0]) for opts in options
        ]
        lo = float(tail_lo) + sum(o[0] for o in chosen)
        hi = float(tail_hi) + sum(o[1] for o in chosen)
        return min(-lo, hi), chosen, lo + hi

    candidates = []
    left_value, r = 0.0, 1.0
    for _ in range(27):
        t = (left_value + r) / 2
        candidate = at(t)
        candidates.append(candidate)
        if candidate[2] > 0:
            left_value = t
        else:
            r = t
    for t in (0.0, 0.5, 1.0):
        candidates.append(at(t))
    _, selected, _ = max(candidates, key=lambda x: x[0])
    lo = tail_lo
    hi = tail_hi
    choices = []
    # 1e-12 on shared recorded full-row endpoints is far greater than the
    # measured reconstruction residual; implement the exact endpoint itself.
    for row, opt in zip(rows, selected):
        tag, j = opt[2]
        if tag == "head":
            lo -= F(down(max_choices(row, k, grid[j], -1, True)), SCALE)
            hi += F(down(max_choices(row, k, grid[j], 1, True)), SCALE)
        else:
            a, b = F(row["A"]), F(row["b"])
            cs = [(F(c), F(d)) for _, c, d in row["children"]]
            if a == b:
                val = -GAMMA * min(b, sum(c for c, d in cs)) if tag == "low" else F(0)
            else:
                idx = 0 if tag == "low" else 1
                val = sum(endpoints(c, d, b, a)[idx] for c, d in cs)
            lo += F(up(val), SCALE)
            hi += F(down(val), SCALE)
        choices.append((row["rank"], tag, str(grid[j]) if tag == "head" else None))
    return {
        "negative_world_margin_upper": float(lo / 64),
        "positive_world_margin_lower": float(hi / 64),
        "guaranteed_hidden_two_sided_margin": float(min(-lo, hi) / 64),
        "row_choices": choices,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    with gzip.open(Path(__file__).with_name("rows.jsonl.gz"), "rt") as raw:
        rows = list(map(json.loads, raw))
    for row in rows:
        data = np.array(row["children"])
        row["ts"] = data[:, 0].astype(int)
        row["cs"] = data[:, 1]
        row["ds"] = data[:, 2]
    panels = json.loads(args.panel.read_text())["panels"]
    records = []
    for target, source, prefix in (("qwen", "gpt2", 17), ("gpt2", "qwen", 148)):
        panel = panels[source + "_native"]["rows"]
        lo = sum(F(r["margin_lo"]) for r in panel)
        hi = sum(F(r["margin_hi"]) for r in panel)
        block = sorted(
            (r for r in rows if r["target"] == target), key=lambda r: r["rank"]
        )
        for k in (1, 5, 20, 64, 256):
            caps = [upper_row(r, k) for r in block]
            for n in (prefix, len(block)):
                tail = (
                    hi
                    - lo
                    - sum(F(r["margin_max"]) - F(r["margin_min"]) for r in block[:n])
                )
                outer = (tail + sum(F(up(v), SCALE) for v in caps[:n])) / 64
                pair = observed_pair(block[:n], k, lo, hi) if k == 20 else None
                record = {
                    "target": target,
                    "read_rows": n,
                    "top_list": k,
                    "worst_width_outer": float(outer),
                    "certifies_width_below_0p01": outer < F(1, 100),
                    "constructed_equal_toplist_pair": pair,
                }
                records.append(record)
                print(
                    target,
                    n,
                    k,
                    float(outer),
                    pair["guaranteed_hidden_two_sided_margin"] if pair else None,
                    flush=True,
                )
    with args.out.open("x") as out:
        json.dump(records, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
