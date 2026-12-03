"""Score supplied native successor observations against the frozen K=2 panel."""

import argparse
from decimal import Decimal, localcontext, ROUND_FLOOR, ROUND_CEILING
from fractions import Fraction as F
from hashlib import sha256
import gzip
import json
from pathlib import Path

from partial_bounds import extreme

HERE = Path(__file__).resolve().parent
SLACK = F(1, 10**11)  # panel-scale reserve for frozen binary64 row reconstruction


def probability_interval(entry):
    if "probability" in entry:
        x = F(str(entry["probability"]))
        lo, hi = x, x
    elif "probability_interval" in entry:
        lo, hi = (F(str(x)) for x in entry["probability_interval"])
    else:
        center = Decimal(str(entry["logp"]))
        error = Decimal(str(entry["abs_logp_error"]))
        if not (center.is_finite() and error.is_finite() and error >= 0):
            raise ValueError("Need a finite log probability and a nonnegative bound")
        with localcontext() as ctx:
            ctx.prec = 80
            ctx.rounding = ROUND_FLOOR
            lo_arg = center - error
            ctx.rounding = ROUND_CEILING
            hi_arg = center + error
            lo = max(F(0), F(lo_arg.exp().next_minus()))
            hi = min(F(1), F(hi_arg.exp().next_plus()))
    if not 0 <= lo <= hi <= 1:
        raise ValueError("Probability enclosure outside simplex")
    return lo, hi


def score(root, target, records, margin=F(1, 200)):
    frozen = root / "results/pro_screen/a1_cross"
    lock = json.loads((frozen / "frozen_inputs.json").read_text())
    panel = (
        root / "results/local_runs/duet-partial-identification-goal-20261202/panel.json"
    )
    src, side = ("qwen", "p") if target == "gpt2" else ("gpt2", "q")
    identity = lock["per_source"][side]["source"]
    docs = json.loads(panel.read_text())["panels"][src + "_native"]["rows"]
    low = sum(F(r["margin_lo"]) for r in docs)
    high = sum(F(r["margin_hi"]) for r in docs)
    catalog = {}
    for file in (HERE / "rows.jsonl.gz", HERE / "reverse_top32_candidates.jsonl.gz"):
        with gzip.open(file, "rt") as stream:
            for r in map(json.loads, stream):
                if r["target"] == target:
                    catalog[(r["doc"], r["u"])] = r
    observed = {}
    for rec in records:
        key = (rec["doc"], rec["parent_native_id"])
        row = catalog.get(key)
        if (
            row is None
            or rec["source"] != identity
            or rec["history_sha256"] != row["appended_native_ids_sha256"]
        ):
            raise ValueError(
                "Unknown row or mismatched model, revision, or native prefix hash"
            )
        if rec["mode"] not in ("top", "named") or not rec["entries"]:
            raise ValueError("Invalid observation mode")
        entries = {}
        for e in rec["entries"]:
            t = e["id"]
            if type(t) is not int or not 0 <= t < row["vocab_size"] or t in entries:
                raise ValueError("Invalid or duplicate token ID")
            entries[t] = probability_interval(e)
        bounds, ranked = observed.get(key, ({}, []))
        if rec["mode"] == "top":
            if rec["top_k"] != len(entries):
                raise ValueError("Incomplete top list")
            ranked.append((set(entries), min(hi for lo, hi in entries.values())))
        for t, (left_value, h) in entries.items():
            old = bounds.get(t, (F(0), F(1)))
            if max(old[0], left_value) > min(old[1], h):
                raise ValueError("Repeated measurements disagree")
            bounds[t] = (max(old[0], left_value), min(old[1], h))
        observed[key] = (bounds, ranked)
    reports = []
    for (doc, u), (bounds, ranked) in sorted(observed.items()):
        row = catalog[(doc, u)]
        cap = min((v for ids, v in ranked), default=F(1))
        for t, (low_t, high_t) in list(bounds.items()):
            upper_t = min([high_t] + [v for ids, v in ranked if t not in ids])
            if low_t > upper_t:
                raise ValueError("Named value contradicts a top list")
            bounds[t] = (low_t, upper_t)
        coeff = {
            "vocab": row["vocab_size"],
            "A": F(row["A"]),
            "b": F(row["b"]),
            "kappa": F(21, 20),
            "coeff": {t: (F(c), F(d)) for t, c, d in row["children"]},
        }
        known = {
            t: left_value for t, (left_value, h) in bounds.items() if left_value == h
        }
        ranges = {t: v for t, v in bounds.items() if t not in known}
        # If another response also listed this tail ID by name, its coordinates
        # can be stricter than the global cap; impose all top-list constraints.
        lower = -extreme(coeff, known, cap, -1, bounded=ranges)[1]
        upper = extreme(coeff, known, cap, 1, bounded=ranges)[1]
        low += lower - F(row["margin_min"])
        high += upper - F(row["margin_max"])
        reports.append(
            {
                "doc": doc,
                "parent_native_id": u,
                "entries": len(bounds),
                "outer": [float(lower), float(upper)],
            }
        )
    low = low / 64 - SLACK
    high = high / 64 + SLACK
    unconditional = "positive" if low > 0 else "negative" if high < 0 else "unresolved"
    can_minus = low <= -margin
    can_plus = high >= margin
    qualified = (
        "unresolved"
        if can_minus and can_plus
        else "negative"
        if can_minus
        else "positive"
        if can_plus
        else "bounds_exclude_promised_margin"
    )
    return {
        "source": identity,
        "panel_sha256": sha256(panel.read_bytes()).hexdigest(),
        "observed_rows": len(observed),
        "observed_entries": sum(len(b) for b, c in observed.values()),
        "panel_outer": [float(low), float(high)],
        "unconditional_verdict": unconditional,
        "margin": str(margin),
        "conditional_verdict": qualified,
        "numeric_slack_in_each_panel_direction": str(SLACK),
        "rows": reports,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("target", choices=("qwen", "gpt2"))
    p.add_argument("observations", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    src = args.observations.read_bytes()
    result = score(
        args.root, args.target, [json.loads(s) for s in src.splitlines() if s.strip()]
    )
    result["observation_file_sha256"] = sha256(src).hexdigest()
    with args.output.open("x") as file:
        json.dump(result, file, indent=2)
        file.write("\n")
    print(
        result["observed_rows"],
        result["panel_outer"],
        result["unconditional_verdict"],
        result["conditional_verdict"],
    )
