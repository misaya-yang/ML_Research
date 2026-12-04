"""Native exact CALM continuation with a single request-level pool and no fallback."""
import argparse
import json
from pathlib import Path
import random
from statistics import mean

from calm_chunk_rollover import Mock, Native, OutOfBudget
from calm_confirmation import canonical, digest, fixed_seed, locked, native_preflight
from calm_tuned_exact import MICRO, ROOT, Oracle, paired_intervals, stats
from collision_power import sample_collision
from early_stopped_wald import prechecked_wald
from fractional_power import sample_old

ARMS = {"wald_fixed": (sample_collision, False), "wald_pool": (sample_collision, True),
        "prechecked_pool": (prechecked_wald, True), "cftp_pool": (sample_old, True)}
HORIZON, SLA = 8, 3.0
BUDGETS = (32768, 262144)


def run_one(back, row, rep, name, batch, budget, sampler_override=None):
    sampler, pooled = ARMS[name]
    if sampler_override is not None:
        sampler = sampler_override
    start = back.clock()
    end = start + SLA
    key = row["id"]
    ids = back.ids(row["prompt"])
    paid = used = 0
    steps, reason = [], None
    for t in range(HORIZON):
        if back.clock() >= end:
            reason = "wall"
            break
        left = budget - paid
        cap = left if pooled else min(left, budget // HORIZON)
        if cap < batch:
            reason = "raw"
            break
        back.reset(fixed_seed("calm-exact-shared-source-v1", key, rep, t))
        back.advance(ids)
        o = Oracle(back, cap, end, batch)
        try:
            # Wald fixed/pool use the same seed at the same prefix; pooled changes no gate.
            tag = "wald" if name.startswith("wald") else name
            rng = random.Random(fixed_seed("calm-exact-shared-arm-v1", key, rep, t, tag))
            label = sampler(o, rng, "2.75")
            if back.clock() >= end:
                raise OutOfBudget("wall")
        except OutOfBudget as exc:
            reason = str(exc)
        finally:
            paid += o.paid
            used += o.used
            steps.append(dict(paid=o.paid, used=o.used, delivered=reason is None))
        if reason is not None:
            break
        ids.extend(label)
    elapsed = back.clock() - start
    n = sum(x["delivered"] for x in steps)
    delivered = n == HORIZON and elapsed <= SLA
    assert 0 <= used <= paid <= budget
    return dict(id=key, rep=rep, arm=name, batch=batch, budget=budget, paid=paid, used=used,
                steps=steps, elapsed=elapsed, delivered=delivered,
                reason=reason or (None if delivered else "wall"), restricted=elapsed if delivered else SLA)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=("mock", "native"), required=True)
    p.add_argument("--panel", type=Path)
    p.add_argument("--frozen", type=Path, help="frozen tuned exact CALM prefetch sizes, if available")
    p.add_argument("--split", choices=("smoke", "dev", "holdout"), required=True)
    p.add_argument("--dev-reps", type=int, default=2)
    p.add_argument("--holdout-reps", type=int, default=4)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if min(a.dev_reps, a.holdout_reps) < 1:
        p.error("positive repetitions required")
    if a.mode == "native":
        if a.panel is None:
            p.error("use the same frozen native panel as the prior CALM rollout")
        panel = json.loads(a.panel.read_text())
    else:
        panel = {s: [dict(id=f"{s}{i}", prompt=str(10*j+i)) for i in range(2)]
                 for j,s in enumerate(("smoke","dev","holdout"))}
    all_rows = [p for s in ("smoke", "dev", "holdout") for p in panel[s]]
    if len({x["id"] for x in all_rows}) != len(all_rows) or len({x["prompt"] for x in all_rows}) != len(all_rows):
        raise ValueError("panel splits must be disjoint")
    sizes = dict(wald=1024, cftp_mendo=1024)
    if a.frozen:
        sizes = json.loads(a.frozen.read_text())["batches"]
    if set(sizes) != {"wald","cftp_mendo"} or any(v not in (128,1024) for v in sizes.values()):
        raise ValueError("invalid prefetch")
    protocol = dict(mode=a.mode, panel=digest(canonical(panel)), code=digest(Path(__file__).read_bytes()),
                    kernel=digest(Path(__file__).with_name("early_stopped_wald.py").read_bytes()),
                    batches=sizes, micro=MICRO, horizon=HORIZON, sla=SLA, budgets=BUDGETS,
                    dev_reps=a.dev_reps, holdout_reps=a.holdout_reps)
    locked(a.out/"protocol.json", protocol)
    gate = a.out/"dev.gate.json"
    if a.split == "holdout" and (not gate.is_file() or not json.loads(gate.read_text())["promote"]):
        raise RuntimeError("no positive dev result under the fixed decision criterion")
    if a.mode == "native":
        back = Native(native_preflight(ROOT, a.out, "patch1024"))
        back.reset(0)
        back.advance(back.ids(panel["dev"][0]["prompt"]))
        back.batch(MICRO)
    else:
        back = Mock()
    rows = {(b,m):[] for b in BUDGETS for m in ARMS}
    for row in panel[a.split]:
        if not row["id"].replace("-","").replace("_","").isalnum():
            raise ValueError("invalid ID")
        for rep in range({"smoke":1,"dev":a.dev_reps,"holdout":a.holdout_reps}[a.split]):
            order = list(rows)
            random.Random(fixed_seed("calm-shared-order-v1", row["id"], rep)).shuffle(order)
            for b, m in order:
                f = a.out/a.split/f"{row['id']}-{rep}-{b}-{m}.json"
                batch = sizes["cftp_mendo"] if m == "cftp_pool" else sizes["wald"]
                if not f.exists():
                    locked(f,run_one(back,row,rep,m,batch,b))
                rows[b,m].append(json.loads(f.read_text()))
    summary = {str(b):{m:stats(rows[b,m]) for m in ARMS} for b in BUDGETS}
    for b in BUDGETS:
        summary[str(b)]["paired"] = {f"{lhs}_vs_{rhs}":paired_intervals(rows[b,lhs],rows[b,rhs])
                                 for lhs,rhs in (("wald_pool","wald_fixed"),
                                                 ("prechecked_pool","wald_pool"),
                                                 ("prechecked_pool","cftp_pool"))}
    if a.split == "dev":
        # No card time on confirm if pooling and short-circuit gave no useful signal.
        budget = BUDGETS[-1]
        paired = summary[str(budget)]["paired"]
        delta_pool = paired["wald_pool_vs_wald_fixed"]["delivered"]["delta"]
        early = paired["prechecked_pool_vs_wald_pool"]
        delta_early = early["delivered"]["delta"]
        relative_paid = early["paid"]["delta"]/max(1,summary[str(budget)]["wald_pool"]["paid_mean"])
        promote = delta_pool >= .05 or delta_early >= .05 or (delta_early >= 0 and relative_paid <= -.05)
        locked(gate,dict(promote=promote,pool_delivery_delta=delta_pool,prechecked_delivery_delta=delta_early,
                         prechecked_paid_relative_delta=relative_paid,primary_budget=budget))
    locked(a.out/f"{a.split}.summary.json",summary)
    print(json.dumps(summary))


if __name__=="__main__":
    main()
