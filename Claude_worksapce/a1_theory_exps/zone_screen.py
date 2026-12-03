"""Advantage-zone screen over exp5 answer shards. CPU only, no model calls.

Gate is the one frozen in experiments/a1_fractional/screen.py and used by the 16:05 UTC readout
(results/local_runs/next-claim-gates-20261203/wald_answer_gate.py): on the empirical answer law with
'<none>' dropped, raw top1 <= .30, raw top2 <= .40, alpha=2.75 powered top2 >= .80.
"Stable" means the gate also holds on each of the two disjoint halves (first/second half of the sorted
sample indices). Cost replay copies wald_answer_gate.py: the empirical law is the oracle, CAP 16384 draws
per output, speedup = min(two_stage, rejection) mean draws / wald mean draws, only when nothing censored.

Usage:
  python zone_screen.py --pools DIR [DIR ...] --out OUT.json [--cost] [--reps 128]
Each DIR is a .../pools root that contains <model>/<dataset>/<hash>.b<k>.jsonl.gz (or a deeper path).
The same (pid, block) seen twice must be row-identical; otherwise the script stops.
"""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
import random
import re
import statistics
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments/a1_fractional"))
sys.path.insert(0, str(HERE))
from screen import metrics, good  # noqa: E402  frozen gate
from answer_label import normalize, NONE  # noqa: E402

SHARD = re.compile(r"(?P<model>[^/]+)/(?P<dataset>[^/]+)/(?P<hash>[a-f0-9]{20})\.b(?P<block>\d+)\.jsonl\.gz$")
ALPHA = "11/4"
CAP = 16384
METHODS = ("wald", "two_stage", "rejection")


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return [None, None]
    p = k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    rad = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [max(0.0, mid - rad), min(1.0, mid + rad)]


def boot_median(values, seed, draws=4000):
    """Percentile bootstrap over questions for the median per-question speedup."""
    rng = random.Random(seed)
    meds = sorted(statistics.median(rng.choices(values, k=len(values))) for _ in range(draws))
    return [meds[int(.025 * draws)], meds[int(.975 * draws) - 1]]


def gate_of(labels):
    c = Counter(x for x in labels if x != NONE)
    if not c:
        return None
    x = metrics(list(c.values()))
    return dict(gate=good(x), top1=x["top1"], top2=x["top2"], powered2=x["powered2"], R=x["R"],
                unique=x["unique"], n=sum(c.values()))


def load(dirs):
    blocks = {}  # (model, dataset, pid, block) -> rows
    for d in dirs:
        for path in sorted(Path(d).rglob("*.jsonl.gz")):
            m = SHARD.search(path.as_posix())
            if not m:
                continue
            rows = [json.loads(line) for line in gzip.decompress(path.read_bytes()).splitlines()]
            if len(rows) != 128:
                continue  # never use a partial block
            rows.sort(key=lambda r: r["idx"])
            b = int(m["block"])
            pid = rows[0]["pid"]
            assert all(r["pid"] == pid for r in rows) and [r["idx"] for r in rows] == list(range(128 * b, 128 * b + 128))
            assert hashlib.sha256(pid.encode()).hexdigest()[:20] == m["hash"]
            key = (m["model"], m["dataset"], pid, b)
            slim = [(r["idx"], r["seed"], r["label"], r["finish_reason"]) for r in rows]
            if key in blocks:
                if blocks[key]["slim"] != slim:
                    raise SystemExit(f"Conflicting duplicate shard {key} at {path}")
                continue
            gold = next((r.get("gold") for r in rows if r.get("gold") is not None), None)
            blocks[key] = dict(slim=slim, gold=gold, src=str(path))
    pools = defaultdict(dict)
    for (model, dataset, pid, b), v in blocks.items():
        pools[(model, dataset, pid)][b] = v
    return pools


def replay(policy, digest, reps):
    from common import Categorical, run_method, BudgetExceeded
    counts = list(policy.values())
    out = {}
    for arm in METHODS:
        cost, cens = [], 0
        for i in range(reps):
            seed = int.from_bytes(hashlib.blake2b(f"{digest}/{i}".encode(), digest_size=8).digest(), "little")
            o = Categorical(counts, seed)
            o.start_output(CAP)
            try:
                run_method(arm, o, random.Random(seed ^ 0x9E3779B97F4A7C15), ALPHA)
            except BudgetExceeded:
                cens += 1
            cost.append(min(o.n, CAP))
        out[arm] = dict(draws=statistics.mean(cost), cens=cens)
    if not any(v["cens"] for v in out.values()):
        out["speedup"] = min(out["two_stage"]["draws"], out["rejection"]["draws"]) / out["wald"]["draws"]
    return out


def question(model, dataset, pid, by_block, want_cost, reps):
    rows = [r for b in sorted(by_block) for r in by_block[b]["slim"]]
    labels = [r[2] for r in rows]
    n = len(labels)
    gold = next((v["gold"] for v in by_block.values() if v["gold"] is not None), None)
    gnorm = normalize(str(gold)) if gold is not None else None
    full = gate_of(labels)
    halves = [gate_of(labels[: n // 2]), gate_of(labels[n // 2:])]
    rec = dict(model=model, dataset=dataset, pid=pid, blocks=sorted(by_block), samples=n,
               missing=sum(x == NONE for x in labels), length_cut=sum(r[3] == "length" for r in rows),
               accuracy=(sum(x == gnorm for x in labels) / n) if gnorm is not None else None,
               full=full, halves=halves,
               stable=bool(full and full["gate"] and all(h and h["gate"] for h in halves)))
    # pool-size sensitivity: the gate on the first 64 / 128 draws of the same stream
    rec["prefix_gate"] = {str(k): (gate_of(labels[:k]) or {}).get("gate") for k in (64, 128, 256, 512) if k < n}
    if want_cost and full and full["gate"]:
        policy = Counter(x for x in labels if x != NONE)
        digest = hashlib.sha256(json.dumps(sorted(policy.items())).encode()).hexdigest()
        rec["cost"] = replay(policy, digest, reps)
    return rec


def summarize(recs):
    out = []
    keys = defaultdict(list)
    for r in recs:
        keys[(r["model"], r["dataset"])].append(r)
        if r["dataset"].startswith("aime"):
            keys[(r["model"], "aime-all")].append(r)
        if r["dataset"] != "math500":
            keys[(r["model"], "hard: aime24+aime25+amc23")].append(r)
    for (model, dataset), v in sorted(keys.items()):
        g = sum(bool(r["full"] and r["full"]["gate"]) for r in v)
        s = sum(r["stable"] for r in v)
        sp = [r["cost"]["speedup"] for r in v if r.get("cost") and "speedup" in r["cost"]]
        acc_bins = defaultdict(lambda: [0, 0])
        for r in v:
            if r["accuracy"] is None:
                continue
            a = r["accuracy"]
            bin_ = "acc<.1" if a < .1 else "acc.1-.3" if a < .3 else "acc.3-.6" if a < .6 else "acc.6-.9" if a < .9 else "acc>=.9"
            acc_bins[bin_][0] += bool(r["full"] and r["full"]["gate"])
            acc_bins[bin_][1] += 1
        sizes = Counter(r["samples"] for r in v)
        out.append(dict(model=model, dataset=dataset, questions=len(v), samples_per_question=dict(sizes),
                        gate=g, gate_rate=g / len(v), gate_wilson95=wilson(g, len(v)),
                        stable=s, stable_rate=s / len(v), stable_wilson95=wilson(s, len(v)),
                        median_top1=statistics.median(r["full"]["top1"] for r in v if r["full"]),
                        gate_by_accuracy={k: f"{a}/{b}" for k, (a, b) in sorted(acc_bins.items())},
                        cost_tested=len(sp), wald_wins=sum(x > 1 for x in sp),
                        wins_wilson95=wilson(sum(x > 1 for x in sp), len(sp)),
                        speedup_median=statistics.median(sp) if sp else None,
                        speedup_median_boot95=boot_median(sp, f"{model}/{dataset}") if len(sp) >= 2 else None,
                        speedup_minmax=[min(sp), max(sp)] if sp else None))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pools", nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cost", action="store_true")
    ap.add_argument("--reps", type=int, default=128)
    ap.add_argument("--max_blocks", type=int, default=None, help="use only blocks < this (fixed pool size)")
    ap.add_argument("--first_block_only", action="store_true",
                    help="use only each question's lowest block: a common 128-draw pool for coverage rates")
    ap.add_argument("--depth_out", type=Path, help="write {model: {dataset: [pid]}} of gated or borderline questions")
    ap.add_argument("--markdown", type=Path, help="write the summary as a Markdown table")
    a = ap.parse_args()
    pools = load(a.pools)
    recs = []
    for (model, dataset, pid), by_block in sorted(pools.items()):
        if a.max_blocks is not None:
            by_block = {b: v for b, v in by_block.items() if b < a.max_blocks}
        # use only a contiguous run of blocks starting at the smallest, so the halves are well defined
        bs = sorted(by_block)
        if not bs:
            continue
        run = [bs[0]]
        for b in bs[1:]:
            if b == run[-1] + 1 and not a.first_block_only:
                run.append(b)
        recs.append(question(model, dataset, pid, {b: by_block[b] for b in run}, a.cost, a.reps))
    summary = summarize(recs)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(dict(inputs=a.pools, summary=summary, questions=recs), indent=1) + "\n")
    if a.depth_out:
        pick = {}
        for r in recs:
            f = r["full"]
            if f and (f["gate"] or (f["top1"] <= .40 and f["top2"] <= .50 and f["powered2"] >= .70)):
                pick.setdefault(r["model"], {}).setdefault(r["dataset"], []).append(r["pid"])
        a.depth_out.write_text(json.dumps(pick, indent=1) + "\n")
    if a.markdown:
        pct = lambda x: f"{100 * x:.1f}%"
        ci = lambda c: f"[{pct(c[0])}, {pct(c[1])}]" if c and c[0] is not None else "n/a"
        lines = ["| model | dataset | questions | draws/question | in zone | 95% CI | both halves stable | 95% CI | "
                 "Wald wins | median speedup | 95% CI | range |", "|" + "---|" * 12]
        for r in summary:
            sp = r["speedup_median"]
            lines.append(f"| {r['model']} | {r['dataset']} | {r['questions']} | "
                         f"{', '.join(f'{k}×{v}' for k, v in sorted(r['samples_per_question'].items()))} | "
                         f"{r['gate']} ({pct(r['gate_rate'])}) | {ci(r['gate_wilson95'])} | "
                         f"{r['stable']} ({pct(r['stable_rate'])}) | {ci(r['stable_wilson95'])} | "
                         f"{r['wald_wins']}/{r['cost_tested']} | {'n/a' if sp is None else f'{sp:.2f}×'} | "
                         f"{'n/a' if not r['speedup_median_boot95'] else '[%.2f, %.2f]' % tuple(r['speedup_median_boot95'])} | "
                         f"{'n/a' if not r['speedup_minmax'] else '%.2f–%.2f' % tuple(r['speedup_minmax'])} |")
        a.markdown.write_text("\n".join(lines) + "\n")
    for row in summary:
        print(json.dumps(row))


if __name__ == "__main__":
    main()
