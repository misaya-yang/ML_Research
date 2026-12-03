"""Construct both forward worlds with the same top-20 at EVERY target history."""

import argparse
import csv
from fractions import Fraction as F
import gzip
from hashlib import sha256
import json
from pathlib import Path

from scalar_plan import SCALE, down, up, endpoints, f

HERE = Path(__file__).resolve().parent


def payload(row):
    return F(row["b"]), F(row["A"]), {t: (F(c), F(cp)) for t, c, cp in row["children"]}


def cost(b, a, terms, x):
    return sum(f(*terms[t], b, a, w) for t, w in x.items())


def common_row(row, highest):
    b, a, terms = payload(row)
    if a == b:
        x = {}
        left = F(1)
        if not highest and b:
            for t, (c, d) in sorted(terms.items()):
                w = min(left, c / b)
                if w > 0:
                    x[t] = w
                    left -= w
        return b, a, terms, x
    x = {}
    for t, (c, d) in terms.items():
        v = endpoints(c, d, b, a)[3 if highest else 2]
        if v:
            x[t] = v
    scale = min(F(1), 1 / sum(x.values())) if x else F(1)
    return b, a, terms, {t: v * scale for t, v in x.items()}


def head_row(row, mass, sign, ordinary, ordinary_set):
    b, a, terms = payload(row)
    k = 20
    cap = mass / k * F(1023, 1024)
    head = []
    for t in ordinary:
        if t not in terms:
            head.append(t)
        if len(head) == k:
            break
    left = 1 - mass
    items = []
    for t, (c, d) in terms.items():
        peak = (
            (min(cap, d / a) if a else 0) if sign > 0 else (min(cap, c / b) if b else 0)
        )
        reward = sign * f(c, d, b, a, peak)
        if reward > 0:
            items.append((-reward / peak, t, peak))
    x = {}
    for neg, t, peak in sorted(items):
        if left <= 0:
            break
        take = min(peak, left)
        if sign * f(*terms[t], b, a, take) > 0:
            x[t] = take
            left -= take
    fillers = len(ordinary) - k - len(terms)
    assert set(terms) <= ordinary_set and fillers > 0 and 0 <= left / fillers < mass / k
    assert (
        max(x.values(), default=F(0)) < mass / k and mass + left + sum(x.values()) == 1
    )
    # Head IDs and their probabilities are identical for the two signs; the
    # unassigned probability is shared uniformly by ordinary neutral IDs.
    spec = {
        "head": head,
        "per_head": str(mass / k),
        "nonzero_exposed": [(t, str(v)) for t, v in sorted(x.items())],
        "each_other_ordinary_neutral": str(left / fillers),
        "neutral_count": fillers,
    }
    digest = sha256(
        json.dumps(spec, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return cost(b, a, terms, x), digest, head, fillers


def ration(v):
    return [str(F(down(v), SCALE)), str(F(up(v), SCALE))]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    fr = args.root / "results/pro_screen/a1_cross"
    panel = (
        args.root
        / "results/local_runs/duet-partial-identification-goal-20261202/panel.json"
    )
    old = json.loads(panel.read_text())["panels"]["gpt2_native"]["rows"]
    root = sum(F(r["guaranteed"]) - F(1, 20) * F(r["baseline_first"]) for r in old)
    with gzip.open(fr / "vocabulary.tsv.gz", "rt") as src:
        vocab = list(csv.DictReader(src, delimiter="\t"))
    ordinary = sorted(
        int(r["qwen_ids"])
        for r in vocab
        if r["label_kind"] == "bytes" and r["qwen_ids"]
    )
    ordinary_set = set(ordinary)
    private = next(
        int(r["qwen_ids"]) for r in vocab if r["label_kind"] == "qwen_special"
    )
    with gzip.open(HERE / "rows.jsonl.gz", "rt") as src:
        rows = {r["rank"]: r for r in map(json.loads, src) if r["target"] == "qwen"}
    top = json.loads((HERE / "certificates/top.json").read_text())
    plan = next(
        r
        for r in top
        if r["target"] == "qwen" and r["read_rows"] == 192 and r["top_list"] == 20
    )
    minus = plus = root
    selected = []
    for rank, tag, h in plan["constructed_equal_toplist_pair"]["row_choices"]:
        r = rows[rank]
        if tag == "head":
            left_value, hl, ids, n = head_row(r, F(h), -1, ordinary, ordinary_set)
            u, hu, ids2, n2 = head_row(r, F(h), 1, ordinary, ordinary_set)
            assert ids == ids2 and n == n2
            spec = {
                "mode": tag,
                "total_head_mass": h,
                "top_ids": ids,
                "low_world_hash": hl,
                "high_world_hash": hu,
                "ordinary_neutral_count": n,
            }
        else:
            b, a, terms, x = common_row(r, tag == "high")
            left_value = u = cost(b, a, terms, x)
            spec = {
                "mode": "identical " + tag,
                "remaining_mass_on_private": str(1 - sum(x.values())),
            }
        minus += F(up(left_value), SCALE)
        plus += F(down(u), SCALE)
        selected.append({"doc": r["doc"], "u": r["u"], **spec})
    shift = -(minus + plus) / 2
    assert shift >= 0
    chosen = []
    added = F(0)
    with gzip.open(HERE / "certificates/forward_shared_tail.jsonl.gz", "rt") as h:
        tail = sorted(
            map(json.loads, h), key=lambda r: (-r["margin_max"], r["doc"], r["u"])
        )
    assert not {(r["doc"], r["u"]) for r in tail} & {
        (r["doc"], r["u"]) for r in rows.values()
    }
    for r in tail:
        if added >= shift - F(1, 10**12):
            break
        b, a, terms, x = common_row(r, True)
        value = cost(b, a, terms, x)
        if value <= 0:
            continue
        if added + value <= shift:
            alpha = F(1)
        else:
            left_value, h = F(0), F(1)
            for _ in range(52):
                mid = (left_value + h) / 2
                v = cost(b, a, terms, {k: mid * z for k, z in x.items()})
                if v < shift - added:
                    left_value = mid
                else:
                    h = mid
            alpha = (left_value + h) / 2
            value = cost(b, a, terms, {k: alpha * z for k, z in x.items()})
        assert sum(x.values()) <= 1
        added += value
        chosen.append(
            {
                "doc": r["doc"],
                "u": r["u"],
                "rank_in_cached_candidates": r["rank"],
                "alpha": str(alpha),
            }
        )
    assert abs(added - shift) < F(1, 10**10)
    # Unlisted histories use the same private marker in both worlds. No
    # unexamined extrema or aggregate interval is needed to place their margin.
    lo = (minus + added) / 64
    hi = (plus + added) / 64
    eps = F(1, 10**6)
    smoothed_margin = min(-lo, hi) - F(41, 10) * eps
    assert smoothed_margin > F(1, 200)
    receipt = {
        "target": "qwen",
        "top_k": 20,
        "root_contribution_average": ration(root / 64),
        "negative_world_D_upper": str(F(up(lo), SCALE)),
        "positive_world_D_lower": str(F(down(hi), SCALE)),
        "margin": str(F(1, 200)),
        "ordinary_native_ids": len(ordinary),
        "default_private_native_id": private,
        "smooth_both_with_same_uniform_weight": str(eps),
        "positive_probability_worlds_hidden_margin_lower": str(
            F(down(smoothed_margin), SCALE)
        ),
        "selected_rows": selected,
        "identical_adjustable_rows": chosen,
        "all_other_successors": "same point mass on the verified private native token; or its common positive smoothing",
        "root_panel_sha256": sha256(panel.read_bytes()).hexdigest(),
    }
    with args.output.open("x") as output:
        json.dump(receipt, output, indent=2)
        output.write("\n")
    print(len(chosen), float(lo), float(hi), float(smoothed_margin), len(ordinary))


if __name__ == "__main__":
    main()
