"""Paired CALM word deadline protocol with resumable exact Wald continuations."""
from argparse import ArgumentParser
from base64 import b64decode, b64encode
from collections import defaultdict
import json
from pathlib import Path
from random import Random
from statistics import mean, stdev
import sys

from calm_confirmation import (
    Pool, Stop, WORD_CAP, SHORT_DEADLINES, check_panel, confidence, digest,
    factorial, fixed_seed, locked, native_preflight, p95, weighted,
)
from deadline_empirical_bound import upper


ABSTAIN = "__ABSTAIN__"
GATES = {64, 128, 256, 384, 640}
ADAPTIVE = ("jk6", "jk12", "jk_mix")
AUDIT_RAW = 8192
AUDIT_WALL = 4.0


class Wald:
    """Resumable k=r=2, beta=3/4, in the RNG order of sample_collision."""

    def __init__(self, rng):
        self.rng = rng
        self.seen = set()
        self.default = None
        self.exc = {}
        self.candidate = None
        self.gate = 1
        self.result = None

    def feed(self, label):
        if label not in self.seen:
            self.seen.add(label)
            return
        if self.candidate is None:
            if self.default is None:
                self.default = label
                self.exc = {x: x for x in self.seen if x != label}
            else:
                old = self.default
                self.default = self.exc.get(label, old)
                self.exc = {
                    x: self.exc.get(x, old) for x in self.seen
                    if self.exc.get(x, old) != self.default
                }
            if not self.exc:
                self.candidate = self.default
                self.default = None
                self.gate = 1
        else:
            hits = int(self.candidate in self.seen) + int(self.candidate == label)
            if hits == 2 or (hits == 1 and self.rng.randrange(2) == 0):
                self.result = self.candidate
            elif self.rng.randrange(4 * self.gate) < 3:
                self.candidate = None
            else:
                self.gate += 1
        self.seen.clear()

    def state(self):
        return {
            "rng": self.rng.getstate(), "seen": sorted(self.seen), "default": self.default,
            "exc": self.exc, "candidate": self.candidate, "gate": self.gate, "result": self.result,
        }

    @classmethod
    def restore(cls, record):
        obj = cls(Random())
        version, ints, gaussian = record["rng"]
        obj.rng.setstate((version, tuple(ints), gaussian))
        obj.seen = set(record["seen"])
        for name in ("default", "exc", "candidate", "gate", "result"):
            setattr(obj, name, record[name])
        return obj


def gpu_rng(back):
    return {name: b64encode(bytes(state.tolist())).decode("ascii") for name, state in
            (("cpu", back.t.get_rng_state()), ("cuda", back.t.cuda.get_rng_state()))}


def set_gpu_rng(back, record):
    def tensor(name):
        return back.t.tensor(list(b64decode(record[name], validate=True)), dtype=back.t.uint8)

    back.t.set_rng_state(tensor("cpu"))
    back.t.cuda.set_rng_state(tensor("cuda"))


def stream(ident, stage, rep, role):
    return fixed_seed("calm-pro-20261204", stage, ident, rep, role)


def observe(back, prompt, seed, wall):
    back.reset(seed)
    started = back.clock()
    prefill = back.context(prompt)
    elapsed = back.clock() - started
    pool = Pool(back, started, wall - min(.020, .1 * wall), "word640", 64)
    return started, prefill["token_sha"], elapsed, pool


def jackknife(counts):
    weights = factorial(counts, .75)
    decrements = {}
    for label, n in counts.items():
        score = n * (n - 1) * (n - .5)**.75
        previous = (n - 1) * (n - 2) * (n - 1.5)**.75 if n > 2 else 0.
        decrements[label] = score - previous
    total, n = sum(weights.values()), sum(counts.values())
    if not total or any(total <= d for d in decrements.values()):
        return weights
    inv = {k: 1 / (total - decrements[k]) for k in counts}
    common = sum(counts[k] / n * inv[k] for k in counts)
    corrected = {
        k: max(0., n * weights.get(k, 0.) / total -
               (n - 1) * (weights.get(k, 0.) * common -
                          counts[k] / n * decrements[k] * inv[k]))
        for k in counts
    }
    return corrected if sum(corrected.values()) else weights


def arm_row(output, elapsed, wall, prefill, pool):
    delivered = output is not None and elapsed <= wall
    return dict(output=output if delivered else ABSTAIN, elapsed_s=elapsed,
                prefill_s=prefill, physical_raw=pool.physical,
                invalid_raw=pool.physical - sum(pool.valid.values()),
                wald_chronological_raw=pool.consumed, wald_valid=pool.valid_consumed,
                unconsumed_fifo_raw=len(pool.rows), delivered=delivered,
                rmst_s=min(elapsed, wall) if delivered else wall)


def timed_wald(back, item, stage, rep, wall, capture):
    get = lambda role: stream(item["id"], stage, rep, role)
    start, prompt_sha, prefill, pool = observe(back, item["prompt"], get("source"), wall)
    engine = Wald(Random(get("wald")))
    try:
        while engine.result is None:
            engine.feed(pool.draw_one())
    except Stop:
        pass
    elapsed = back.clock() - start
    exact = engine.result if elapsed <= pool.deadline else None
    pure = arm_row(exact, elapsed, wall, prefill, pool)
    fallback = exact
    if exact is None:
        fallback = weighted(Random(get("fallback")), factorial(pool.valid, .75))
    end = back.clock() - start
    hybrid = arm_row(fallback, end if exact is None else elapsed, wall, prefill, pool)
    hybrid["used_fallback"] = exact is None
    # On timeouts use exactly the deployed B. At success only the returned label changes.
    ablation = hybrid["output"] if exact is None else (
        weighted(Random(get("redraw")), factorial(pool.valid, .75)) or ABSTAIN)
    state = dict(wald=engine.state(), fifo=list(pool.rows), gpu_rng=capture(back),
                 source_seed=get("source"), prompt_token_sha=prompt_sha,
                 raw_generated=pool.physical, raw_valid_consumed=pool.valid_consumed,
                 raw_prefix_sha=pool.first_raw_sha, cutoff=pool.cutoff or ("wall" if exact is None else None))
    return {"pure_wald":pure, "same_prefix_wald":hybrid,
            "redraw_at_same_stop":ablation, "snapshot":state}


def timed_cheap(back, item, stage, rep, wall, arm):
    get = lambda role: stream(item["id"], stage, rep, role)
    start, _, prefill, pool = observe(back, item["prompt"], get("source"), wall)
    threshold = {"jk6":6, "jk12":12}.get(arm)
    if arm=="jk_mix":
        threshold = 6 if Random(get("jk_threshold")).randrange(16)<11 else 12
    try:
        while pool.physical<WORD_CAP:
            pool.fill(64)
            if threshold is not None and pool.physical in GATES and max(pool.valid.values(),default=0)>=threshold:
                break
    except Stop:
        pass
    dist = factorial(pool.valid, .75) if arm=="factorial640" else jackknife(pool.valid)
    output = weighted(Random(get("cheap_"+arm)), dist)
    row=arm_row(output,back.clock()-start,wall,prefill,pool)
    row["threshold"]=threshold
    # The cheap arm processes a histogram of every physically generated label.
    row.update(wald_chronological_raw=None, wald_valid=None, unconsumed_fifo_raw=0)
    return row


def audit(back, item, snapshot, restore_rng):
    engine = Wald.restore(snapshot["wald"])
    if engine.result is not None:
        return dict(eventual=engine.result, audit_physical_raw=0, audit_fifo_raw=0, audit_s=0.)
    started=back.clock()
    token_sha=back.context(item["prompt"])["token_sha"]
    if token_sha!=snapshot["prompt_token_sha"]:
        raise ValueError("prompt changed across paired continuation")
    restore_rng(back,snapshot["gpu_rng"])
    pool = Pool(back, started, AUDIT_WALL, "word640", 64)
    pool.cap = AUDIT_RAW
    pool.rows.extend(snapshot["fifo"])
    fifo_raw=len(pool.rows)
    try:
        while engine.result is None:
            engine.feed(pool.draw_one())
    except Stop:
        pass
    return dict(eventual=engine.result, audit_physical_raw=pool.physical,
                audit_fifo_raw=min(fifo_raw,pool.consumed), audit_s=back.clock()-started,
                cutoff=pool.cutoff)


def score(groups):
    arms=sorted(groups[0]["arms"])
    by_arm={}
    by_context={}
    for arm in arms + ["redraw_at_same_stop"]:
        grouped=defaultdict(list)
        counts={"known_disagreement":0,"unresolved":0}
        delivery=[]
        for trial in groups:
            original=trial["audit"]["eventual"]
            y=trial[arm] if arm=="redraw_at_same_stop" else trial["arms"][arm]["output"]
            grouped[trial["id"]].append((trial["rep"],y,original))
            counts["unresolved"]+=original is None
            counts["known_disagreement"]+=original is not None and y!=original
            delivery.append(y!=ABSTAIN)
        lower,upper_l2,known,pairs=[],[],0,0
        context_intervals={}
        for ctx,sub in grouped.items():
            sub.sort()
            left,right=[],[]
            for (_,a,y),(_,b,z) in zip(sub[::2],sub[1::2]):
                pairs+=1
                if y is None or z is None:
                    left.append(-2)
                    right.append(2)
                    continue
                known+=1
                kernel=int(a==b)-int(a==z)-int(y==b)+int(y==z)
                left.append(kernel)
                right.append(kernel)
            if left:
                lower.append(mean(left))
                upper_l2.append(mean(right))
                context_intervals[ctx]=[lower[-1],upper_l2[-1]]
        by_arm[arm]={"deliver":mean(delivery),"l2_independent_pair_count":pairs,
                     "l2_pairs_resolved":known,
                     "squared_l2_estimator_range":[mean(lower),mean(upper_l2)] if pairs else None,
                     **counts}
        by_context[arm]=context_intervals
        if arm in ("pure_wald","same_prefix_wald","redraw_at_same_stop"):
            failures=counts["known_disagreement"]+counts["unresolved"]
            by_arm[arm]["coupling_fixed_panel_tv_upper_95_familywise"]=upper(failures,len(groups),planned_endpoints=3)
        if arm in arms:
            cost=[r["arms"][arm] for r in groups]
            by_arm[arm].update(physical_raw_mean=mean(x["physical_raw"] for x in cost),
                               physical_raw_p95=p95([x["physical_raw"] for x in cost]),
                               elapsed_p95_pooled_s=p95([x["elapsed_s"] for x in cost]),
                               elapsed_mean_context_p95_s=mean(p95([x["arms"][arm]["elapsed_s"] for x in groups if x["id"]==ctx])
                                                               for ctx in grouped),
                               prefill_p95_pooled_s=p95([x["prefill_s"] for x in cost]),
                               rmst_s=mean(x["rmst_s"] for x in cost))
    by_arm["audit_cost_total"]={"physical_raw":sum(x["audit"]["audit_physical_raw"] for x in groups),
                                "fifo_raw":sum(x["audit"]["audit_fifo_raw"] for x in groups),
                                "elapsed_s":sum(x["audit"]["audit_s"] for x in groups)}
    contrasts={}
    hybrid=by_context["same_prefix_wald"]
    for arm,intervals in by_context.items():
        if arm=="same_prefix_wald":
            continue
        paired={ctx:[a[0]-intervals[ctx][1],a[1]-intervals[ctx][0]] for ctx,a in hybrid.items()}
        low=[a[0] for a in paired.values()]
        high=[a[1] for a in paired.values()]
        if low:
            contrasts[arm]=dict(contexts=len(low),completion_range=[mean(low),mean(high)],
                                lower_context_bootstrap=confidence(low,arm+"lower"),
                                upper_context_bootstrap=confidence(high,arm+"upper"),
                                resolved_context_sd=stdev(low) if len(low)>1 and low==high else None,
                                per_context=paired)
    by_arm["paired_hybrid_minus_arm_squared_l2"]=contrasts
    return by_arm


def run_panel(back, panel, stage, n, deadline, arms, out):
    staged=[]
    for item in panel:
        for rep in range(n):
            record=out/"timed"/f"{item['id']}-{rep:04d}.json"
            if not record.exists():
                order=["wald",*arms]
                Random(stream(item["id"],stage,rep,"order")).shuffle(order)
                first={}
                for arm in order:
                    if arm=="wald":
                        first.update(timed_wald(back,item,stage,rep,deadline,gpu_rng))
                    else:
                        first[arm]=timed_cheap(back,item,stage,rep,deadline,arm)
                state=first.pop("snapshot")
                redraw=first.pop("redraw_at_same_stop")
                locked(record,dict(id=item["id"],rep=rep,arms=first,snapshot=state,redraw_at_same_stop=redraw))
                if not staged:
                    print("CALM_PRO_FIRST_TIMED",record,
                          json.dumps({arm:r["physical_raw"] for arm,r in first.items()}),flush=True)
            staged.append((item,record))
    # Continuations cannot change timing or contention of the already sealed requests.
    results=[]
    for item,record in staged:
        trial=json.loads(record.read_bytes())
        path=out/"audit"/record.name
        if not path.exists():
            locked(path,audit(back,item,trial["snapshot"],set_gpu_rng))
        trial["audit"]=json.loads(path.read_bytes())
        results.append(trial)
    summary=score(results)
    locked(out/"summary.json",dict(deadline_s=deadline,requests=len(results),score=summary))
    return summary


def main(args):
    anchor=args.source/"Claude_worksapce/A_STAR_Long/calm_quality"
    sys.path.insert(0,str(anchor))
    panel=json.loads(args.panel.read_bytes())
    check_panel(panel,args.history,args.out)
    back=native_preflight(args.source,args.out,"word640")
    stage=args.stage
    locked(args.out/"runtime.json",dict(hardware=back.hardware,runtime_id=back.runtime_id,
        script_sha256=digest(Path(__file__).read_bytes()),history_sha256=digest(args.history.read_bytes()),
        panel_sha256=digest(args.panel.read_bytes()),cap=WORD_CAP,audit_raw=AUDIT_RAW,audit_deadline_s=AUDIT_WALL))
    context=panel[stage][0]
    back.context(context["prompt"])
    back.batch(64)
    back.sync()
    print("CALM_PRO_CUDA_READY",json.dumps(back.hardware),flush=True)
    if stage=="smoke":
        run_panel(back,panel[stage],stage,2,.075,("jk_mix","factorial640"),args.out/"smoke")
        print("CALM_PRO_COMPLETE",args.out/"smoke/summary.json",flush=True)
        return
    if not (args.out/"smoke/summary.json").is_file():
        raise RuntimeError("real CUDA smoke receipt required before dev")
    warm=run_panel(back,panel[stage],"dev_clock",4,.75,("jk_mix","factorial640"),args.out/"dev_clock")
    slow=max(warm[a]["elapsed_p95_pooled_s"] for a in ("jk_mix","factorial640"))
    deadline=next((d for d in SHORT_DEADLINES if d>=slow),SHORT_DEADLINES[-1])
    locked(args.out/"dev_short_clock.json",dict(deadline_s=deadline,anchor_s=.075,
        wide_clock_s=.75,anchors_p95_s=slow,grid_reaches_anchors=deadline>=slow))
    short=run_panel(back,panel[stage],"dev_short",32,deadline,(*ADAPTIVE,"factorial640"),args.out/"dev_short")
    chosen=min(ADAPTIVE,key=lambda a:(short[a]["squared_l2_estimator_range"][1],
                                     -short[a]["deliver"],short[a]["physical_raw_mean"],a))
    sd=short["paired_hybrid_minus_arm_squared_l2"][chosen]["resolved_context_sd"]
    precision={str(e):int((1.96*sd/e)**2)+1 for e in (.001,.003,.01)} if sd is not None else None
    locked(args.out/"dev_jackknife_frozen.json",dict(arm=chosen,deadline_s=deadline,arms=ADAPTIVE,
        dev_scorer="minimum paired squared L2 upper endpoint, then delivery and charged mean raw; dev only",
        planned_independent_contexts_for_l2_half_width=precision))
    print("CALM_PRO_COMPLETE",args.out/"dev_short/summary.json",flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("source","out","panel","history"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--stage",choices=("smoke","dev"),required=True)
    main(p.parse_args())
