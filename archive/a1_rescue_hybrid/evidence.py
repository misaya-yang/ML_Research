"""Reproduce the locked three-state posterior and first-collision ceilings. CPU only."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from functools import lru_cache
import hashlib
import json
from math import comb
from pathlib import Path
from secrets import randbits
from statistics import median
from tempfile import mkdtemp


POOL = Path.home() / "a1_pools/pools/qwen2.5-7b-instruct-4bit"


class Bits:
    """Generate fresh random bits, or replay the already recorded tape."""

    def __init__(self, replay=None):
        self.replay = None if replay is None else iter(replay)
        self.used = []

    def bit(self):
        b = randbits(1) if self.replay is None else int(next(self.replay))
        self.used.append(str(b))
        return b

    def uniform(self, upper):
        while True:
            x = 0
            for _ in range((upper - 1).bit_length()):
                x = 2 * x + self.bit()
            if x < upper:
                return x

    def coin_sqrt_half(self):
        # Compare the nested dyadic interval for U to 1/sqrt(2), using integers.
        a, n = 0, 1
        while True:
            a, n = 2 * a + self.bit(), 2 * n
            if 2 * (a + 1) ** 2 <= n * n:
                return True
            if 2 * a * a >= n * n:
                return False


def direct_draw(bits):
    x = bits.uniform(28)
    return 0 if x < 3 else 1 if x < 19 else 2


def shard_draw(side, bits):
    # Central tickets receive an extra sqrt(2)/2 acceptance probability.
    L, M, R = (3, 8, 3) if side == "p" else (1, 4, 3)
    while True:
        x = bits.uniform(L + M + R)
        if x < L:
            return 0
        if x >= L + M:
            return 2
        if bits.coin_sqrt_half():
            return 1


def bayes_demo(out, tape):
    import sympy as s

    t = s.sqrt(2)
    prior = [s.Rational(1, 4), s.Rational(1, 2), s.Rational(1, 4)]
    theta = [s.Rational(1, 4), s.Rational(1, 2), s.Rational(3, 4)]
    full = [f * x**2 * (1 - x) for f, x in zip(prior, theta)]
    p0 = [s.sqrt(f) * x * (1 - x) for f, x in zip(prior, theta)]
    q0 = [s.sqrt(f) * x for f, x in zip(prior, theta)]

    def norm(a):
        total = sum(a)
        return [s.simplify(x / total) for x in a]

    p, q, target = map(norm, (p0, q0, full))
    z = s.simplify(sum(x * y for x, y in zip(p, q)))
    assert all(
        s.simplify(a * b - c) == 0 for a, b, c in zip(p0, q0, full)
    ) and target == [s.Rational(3, 28), s.Rational(4, 7), s.Rational(9, 28)]

    def expr(v):
        return {"exact": str(s.radsimp(s.simplify(v))), "decimal": float(v)}

    directions = {}
    for name, proposal, test, anchor in [("p_to_q", p, q, 2), ("q_to_p", q, p, 1)]:
        a = [s.simplify(x / test[anchor]) for x in test]
        rate = s.simplify(sum(w * x for w, x in zip(proposal, a)))
        assert all(
            s.simplify(v * w / rate - g) == 0 for v, w, g in zip(proposal, a, target)
        )
        touch = [s.simplify(x / (x + rate - x * u)) for x, u in zip(proposal, a)]
        directions[name] = {
            "anchor": str(theta[anchor]),
            "acceptance": expr(rate),
            "proposals_per_output": expr(1 / rate),
            "first_touch_probabilities": [expr(v) for v in touch],
            "mean_distinct_score_reads_given_free_envelope": expr(sum(touch)),
            "mean_first_output_reads_buying_anchor": expr(
                1 + sum(x for j, x in enumerate(touch) if j != anchor)
            ),
        }
    dest = out / "bayes.json"
    earlier = json.loads(tape.read_text())["exact_stream_demo"] if tape else None
    demo = {}
    for side in ("p", "q", "posterior"):
        stream = Bits(None if earlier is None else earlier[side]["bit_tape"])
        outputs = [
            direct_draw(stream) if side == "posterior" else shard_draw(side, stream)
            for _ in range(12)
        ]
        demo[side] = {
            "state_indices_zero_based": outputs,
            "bit_tape": "".join(stream.used),
        }
    if earlier is not None:
        assert earlier == demo
    score_ratios = {}
    for n in (1, 2):
        seq = []
        for successes in range(n + 1):
            weights = [
                s.sqrt(f) * x**successes * (1 - x) ** (n - successes)
                for f, x in zip(prior, theta)
            ]
            v = s.simplify(weights[0] / weights[1])
            assert s.simplify(v - 3 ** (n - successes) / (2**n * t)) == 0
            seq.append(str(v))
        assert len(seq) == len(set(seq))
        score_ratios[str(n)] = seq
    result = {
        "theta": list(map(str, theta)),
        "prior": list(map(str, prior)),
        "ordered_data": [[1, 0], [1]],
        "likelihood_evidence": str(sum(full)),
        "canonical_shard_scores_p": list(map(str, p0)),
        "canonical_shard_scores_q": list(map(str, q0)),
        "p": [expr(x) for x in p],
        "q": [expr(x) for x in q],
        "pi": list(map(str, target)),
        "Z": expr(z),
        "independent_pair_rejection_queries": expr(2 / z),
        "directions": directions,
        "mean_theta": str(sum(y * x for y, x in zip(target, theta))),
        "two_scores_identify_success_count_per_size": score_ratios,
        "exact_stream_demo": demo,
        "meaning": "Fresh fair bits driving exact source generators. Saved tapes replay these calls; they do not define any source distribution.",
    }
    with dest.open("x") as file:
        file.write(json.dumps(result, indent=2) + "\n")


def snapshot(path, visitor=None):
    """Read only complete lines ending before the opening size. Fingerprint that prefix."""
    import os

    h = hashlib.sha256()
    parsed = 0
    rows = 0
    partial = 0
    sizes = Counter()
    idx = defaultdict(set)
    with path.open("rb") as f:
        st = os.fstat(f.fileno())
        boundary = st.st_size
        while parsed < boundary:
            line = f.readline(boundary - parsed)
            parsed += len(line)
            if not line.endswith(b"\n"):
                partial = len(line)
                break
            h.update(line)
            r = json.loads(line)
            i = r["pid"]
            j = r["sample_idx"]
            if type(j) is not int or j in idx[i]:
                raise ValueError(f"duplicate/invalid key {path.name}: {i}, {j}")
            idx[i].add(j)
            rows += 1
            sizes[i] += 1
            if visitor is not None:
                visitor(r)
    return {
        "name": path.name,
        "opening_size": boundary,
        "complete_bytes": parsed - partial,
        "tail_partial_bytes": partial,
        "open_mtime_utc": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(),
        "prefix_sha256": h.hexdigest(),
        "rows": rows,
        "questions": len(sizes),
        "count_histogram": dict(sorted(Counter(sizes.values()).items())),
    }, idx


@lru_cache(None)
def moments_ceiling(weights, k):
    # Number of ordered tapes with no k-fold label in the first n draws.
    # Each original valid draw is one of N equiprobable tickets.
    N = sum(weights)
    u = [1]
    for w in weights:
        v = [0] * (len(u) + k - 1)
        for n, x in enumerate(u):
            for j in range(k):
                v[n + j] += x * comb(n + j, j) * w**j
        u = v
    series = 0
    for x in u:
        series = N * series + x
    ej = Fraction(series, N ** (len(u) - 1))
    powers = {j: sum(x**j for x in weights) for j in range(1, k + 1)}
    er = Fraction(N**k + sum(N ** (k - j) * powers[j] for j in range(1, k)), powers[k])
    return er, ej, er / ej


def process(name, depth, expected_ids, out):
    raw = POOL / (name + ".jsonl")
    sc = POOL / (name + ".scored.jsonl")
    summary = POOL / (name + ".summary.json")
    if not raw.is_file():
        return {"name": name, "planned_depth": depth, "available": False}
    gold_ok = Counter()
    labels = defaultdict(Counter)
    fields = {}
    record = (
        json.loads(summary.read_text()) if summary.exists() and sc.exists() else None
    )

    def raw_visit(r):
        if record is not None:
            fields[(r["pid"], r["sample_idx"])] = (r["n_tokens"], r["finish_reason"])

    rr, ids = snapshot(raw, raw_visit)
    assert set(ids) <= expected_ids and all(
        all(0 <= v < depth for v in a) for a in ids.values()
    )
    completed = sum(v == set(range(depth)) for v in ids.values())
    info = {
        "name": name,
        "planned_tasks": len(expected_ids),
        "planned_depth": depth,
        "verified_equal_depth_tasks": completed,
        "raw": rr,
        "scored_summary_available": record is not None,
    }
    if completed != len(expected_ids) or record is None:
        return info

    def scored_visit(r):
        key = (r["pid"], r["sample_idx"])
        assert fields[key] == (r["n_tokens"], r["finish_reason"])
        gold_ok[r["pid"]] += r["correct"]
        labels[r["pid"]][r["extracted_answer"]] += 1

    sr, ids2 = snapshot(sc, scored_visit)
    assert ids == ids2 and record["rows"] == sr["rows"] == len(expected_ids) * depth
    assert all(
        record["per_problem"][i] == dict(n=depth, correct=gold_ok[i], no_boxed=c[None])
        for i, c in labels.items()
    )
    null = sum(c[None] for c in labels.values())
    empty = sum(c[""] for c in labels.values())
    rows = []
    for pid, c in sorted(labels.items()):
        w = tuple(sorted(n for s, n in c.items() if s not in (None, "")))
        assert w
        values = {}
        for k in range(2, 9):
            er, ej, ratio = moments_ceiling(w, k)
            values[str(k)] = {
                "early": float(er),
                "EJ": float(ej),
                "ceiling": float(ratio),
                "threshold_sign": (ratio > Fraction(3, 2)) - (ratio < Fraction(3, 2)),
            }
        rows.append({"pid": pid, "valid": sum(w), "counts": w, "k": values})
    all_k = {}
    for k in range(2, 9):
        exact = sorted(moments_ceiling(r["counts"], k)[2] for r in rows)
        q = Fraction(3, 2)
        med = median(exact)
        all_k[str(k)] = {
            "n": len(exact),
            "median": float(med),
            "median_exact": str(med),
            "below_1p5": sum(v < q for v in exact),
            "equal_1p5": sum(v == q for v in exact),
            "above_1p5": sum(v > q for v in exact),
            "median_below_1p5": med < q,
        }
    info.update(
        scored=sr,
        summary_sha256=hashlib.sha256(summary.read_bytes()).hexdigest(),
        valid_labels=sr["rows"] - null - empty,
        null_boxed=null,
        empty_boxed=empty,
        correct_rows=sum(gold_ok.values()),
        k=all_k,
    )
    with (out / (name + "_per_problem.json")).open("x") as file:
        file.write(json.dumps(rows, indent=1) + "\n")
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--out",
        type=Path,
        help="fresh destination; a new temporary directory by default",
    )
    p.add_argument(
        "--replay-bayes", type=Path, help="use the bits archived in this bayes.json"
    )
    p.add_argument(
        "--part", choices=["all", "bayes", "m4", "math", "aime"], default="all"
    )
    args = p.parse_args()
    out = args.out if args.out else Path(mkdtemp(prefix="a1-access-evidence-"))
    out.mkdir(parents=True, exist_ok=True)
    print(out)
    if args.part in ("bayes", "all"):
        bayes_demo(out, args.replay_bayes)
    if args.part in ("m4", "all", "aime", "math"):
        assert moments_ceiling((1, 1), 2) == (4, Fraction(5, 2), Fraction(8, 5))
        assert all(moments_ceiling((19,), k) == (k, k, 1) for k in range(2, 9))
        cfg = Path.home() / "a1_pools/data"
        items = (
            []
            if args.part == "math"
            else [("aime60", 256, "aime60"), ("aime60_n64", 64, "aime60")]
        )
        if args.part != "aime":
            items.insert(0, ("math500", 64, "math500"))
        for name, depth, src in items:
            expected = {
                r["id"] for r in json.loads((cfg / (src + ".json")).read_text())
            }
            assert len(expected) == (500 if src == "math500" else 60)
            report = process(name, depth, expected, out)
            report["inspected_utc"] = datetime.now(timezone.utc).isoformat()
            with (out / (name + "_receipt.json")).open("x") as file:
                file.write(json.dumps(report, indent=2) + "\n")
            print(
                name,
                report.get("verified_equal_depth_tasks"),
                report.get("raw", {}).get("rows"),
                {k: v["median"] for k, v in report.get("k", {}).items()},
            )


if __name__ == "__main__":
    main()
