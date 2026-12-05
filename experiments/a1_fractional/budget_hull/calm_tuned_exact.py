#!/usr/bin/env python3
"""Dev-select exact CALM batch sizes; compare frozen arms on held-out continuations."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
from statistics import mean

from calm_chunk_rollover import Mock, Native, OutOfBudget, p95
from calm_confirmation import canonical, digest, fixed_seed, locked, native_preflight
from collision_power import sample_collision
from fractional_power import sample_old

GRID = (128, 1024)
MICRO = 128
HORIZON, RAW, SLA = 8, 32768, 3.0
ARMS = {"wald": sample_collision, "cftp_mendo": sample_old}
ROOT = Path(__file__).resolve().parents[3]


class Oracle:
    def __init__(self, back, cap, end, batch):
        self.back, self.cap, self.end, self.batch = back, cap, end, batch
        self.paid = self.used = self.pos = 0
        self.buf = []

    def draw_one(self):
        if self.back.clock() >= self.end:
            raise OutOfBudget("wall")
        if self.pos == len(self.buf):
            n = min(self.batch, self.cap - self.paid)
            if n < MICRO:
                raise OutOfBudget("raw")
            self.buf = self.back.batch(n)
            self.paid += n
            self.pos = 0
            if len(self.buf) != n or any(len(t) != 4 for t in self.buf):
                raise RuntimeError("invalid native patch batch")
            if self.back.clock() >= self.end:
                raise OutOfBudget("wall")
        out = self.buf[self.pos]
        self.pos += 1
        self.used += 1
        return out

    def draw_batch(self, n):
        return [self.draw_one() for _ in range(n)]


def one(back, row, rep, name, batch):
    start = back.clock()
    end = start + SLA
    key = row["id"]
    ids = back.ids(row["prompt"])
    paid = used = done = 0
    reason = None
    for i in range(HORIZON):
        if back.clock() >= end:
            reason = "wall"
            break
        # Same fixed per-step allowance for both policies: isolate batch tuning.
        o = Oracle(back, RAW // HORIZON, end, batch)
        back.reset(fixed_seed("calm-tuned-source-v1", key, rep, i))
        back.advance(ids)
        try:
            rng = random.Random(fixed_seed("calm-tuned-arm-v1", key, rep, i, name))
            patch = ARMS[name](o, rng, "2.75")
            if back.clock() >= end:
                raise OutOfBudget("wall")
        except OutOfBudget as exc:
            reason = str(exc)
            break
        finally:
            paid += o.paid
            used += o.used
        ids.extend(patch)
        done += 1
    elapsed = back.clock() - start
    delivered = done == HORIZON and elapsed <= SLA
    assert 0 <= used <= paid <= RAW
    return dict(id=key, rep=rep, name=name, batch=batch, paid=paid, used=used,
                steps=done, delivered=delivered, reason=reason or (None if delivered else "wall"),
                elapsed=elapsed, restricted=elapsed if delivered else SLA)


def stats(rows):
    return dict(n=len(rows), delivery=mean(x["delivered"] for x in rows),
                restricted_s=mean(x["restricted"] for x in rows),
                p95_restricted_s=p95([x["restricted"] for x in rows]),
                paid_mean=mean(x["paid"] for x in rows))


def paired_intervals(wald, baseline):
    """Resample prompt-level mean differences, retaining all matched attempts."""
    fields = ("delivered", "restricted", "paid")
    w = {(x["id"], x["rep"]): x for x in wald}
    b = {(x["id"], x["rep"]): x for x in baseline}
    if w.keys() != b.keys() or len(w) != len(wald) or len(b) != len(baseline):
        raise RuntimeError("unmatched holdout")
    values = defaultdict(list)
    for key in sorted(w):
        values[key[0]].append([w[key][f] - b[key][f] for f in fields])
    by_id = [tuple(map(mean, zip(*v))) for v in values.values()]
    rng = random.Random(20261204)
    boots = [[] for f in fields]
    for _ in range(5000):
        sample = [rng.choice(by_id) for i in by_id]
        for out, col in zip(boots, zip(*sample)):
            out.append(mean(col))
    output = {}
    for f, col, draws in zip(fields, zip(*by_id), boots):
        ordered = sorted(draws)
        output[f] = dict(delta=mean(col), ci95=[ordered[125], ordered[4874]])
    return output


def design_identity(args, panel):
    return dict(mode=args.mode, panel=digest(canonical(panel)), grid=GRID, micro=MICRO,
                horizon=HORIZON, raw=RAW, sla=SLA, dev_reps=args.dev_reps,
                holdout_reps=args.holdout_reps, code=digest(Path(__file__).read_bytes()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=("mock", "native"), required=True)
    p.add_argument("--panel", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--split", choices=("dev", "holdout"), required=True)
    p.add_argument("--dev-reps", type=int, default=2)
    p.add_argument("--holdout-reps", type=int, default=4)
    a = p.parse_args()
    if min(a.dev_reps, a.holdout_reps) < 1:
        p.error("repetitions must be positive")
    if a.mode == "native":
        if not a.panel:
            p.error("native mode requires the frozen panel")
        full = json.loads(a.panel.read_bytes())
        panel = {k: full[k] for k in ("dev", "holdout")}
    else:
        panel = {k: [{"id": k + str(i), "prompt": str(i)} for i in vals]
                 for k, vals in (("dev", range(2)), ("holdout", range(2, 4)))}
    all_rows = panel["dev"] + panel["holdout"]
    if (not all(panel.values()) or any(not p["id"].replace("-", "").replace("_", "").isalnum() for p in all_rows)
        or len({p["id"] for p in all_rows}) != len(all_rows)
        or len({p["prompt"] for p in all_rows}) != len(all_rows)):
        raise ValueError("panel must be nonempty and split-disjoint")
    protocol = design_identity(a, panel)
    frozen_file = a.out / "frozen.json"
    if a.split == "holdout":
        if not frozen_file.is_file():
            raise RuntimeError("run development and freeze both batch sizes first")
        frozen = json.loads(frozen_file.read_text())
        if frozen["protocol_sha"] != digest(canonical(protocol)):
            raise RuntimeError("frozen settings do not match this study")
        grid = [(m, frozen["batches"][m]) for m in ARMS]
    else:
        grid = [(m, b) for m in ARMS for b in GRID]
    locked(a.out / "protocol.json", protocol)
    if a.mode == "native":
        backend = Native(native_preflight(ROOT, a.out, "patch1024"))
        backend.reset(0)
        backend.advance(backend.ids(panel["dev"][0]["prompt"]))
        backend.batch(MICRO)  # common warmup, outside measured attempts
    else:
        backend = Mock()
    rows = {f"{m}:{b}": [] for m, b in grid}
    count = a.dev_reps if a.split == "dev" else a.holdout_reps
    for row in panel[a.split]:
        for rep in range(count):
            order = list(grid)
            random.Random(fixed_seed("calm-tuned-order-v1", row["id"], rep)).shuffle(order)
            for m, b in order:
                f = a.out / a.split / f"{row['id']}-{rep}-{m}-{b}.json"
                if not f.exists():
                    locked(f, one(backend, row, rep, m, b))
                rows[f"{m}:{b}"].append(json.loads(f.read_text()))
    table = {k: stats(v) for k, v in rows.items()}
    if a.split == "dev":
        def score(m, b):
            s = table[f"{m}:{b}"]
            return (-s["delivery"], s["restricted_s"], s["paid_mean"], b)
        locked(frozen_file, dict(protocol_sha=digest(canonical(protocol)),
             batches={m: min(GRID, key=lambda b: score(m, b)) for m in ARMS}))
    if a.split == "holdout":
        table["wald_minus_cftp_mendo"] = paired_intervals(
            rows[f"wald:{frozen['batches']['wald']}"],
            rows[f"cftp_mendo:{frozen['batches']['cftp_mendo']}"],
        )
    locked(a.out / f"{a.split}.summary.json", table)
    print(json.dumps(table, indent=2))


if __name__ == "__main__":
    main()
