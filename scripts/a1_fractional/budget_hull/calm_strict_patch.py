"""Three exact CALM patch kernels with shared 1024/128 bursts and paired caps."""
import json
from pathlib import Path
from random import Random
from statistics import mean
import sys

from calm_confirmation import Pool, Stop, check_panel, confidence, fixed_seed, locked, native_preflight, p95, digest

WALL = 2.0
RAW_CAP = 32768
RAW_SAFETY_S = 12.0
ARMS = ("wald1024","cftp_mendo1024","early_reject_mendo1024")
BLOCK = 8
REPS = {"smoke":1,"dev":2,"holdout":8}


class CappedPool(Pool):
    def __init__(self, back, start, seconds, logical_cap):
        super().__init__(back,start,seconds,"patch1024",1024)
        self.logical_cap=logical_cap

    def draw_one(self):
        if self.logical_cap is not None and self.consumed>=self.logical_cap:
            self.cutoff="raw_cap"
            raise Stop("raw_cap")
        return super().draw_one()


def run_trial(back, item, stage, rep, arm, sampler, logical_only=False):
    back.reset(fixed_seed("strict-patch-source-v1",stage,item["id"],rep))
    rng=Random(fixed_seed("strict-patch-internal-v1",stage,item["id"],rep,arm))
    start=back.clock()
    prompt=back.context(item["prompt"])
    prefill=back.clock()-start
    cap=RAW_CAP if logical_only else None
    wall=RAW_SAFETY_S if logical_only else WALL
    pool=CappedPool(back,start,wall,cap)
    result=None
    try:
        result=sampler(pool,rng,"2.75")
    except Stop:
        pass
    back.sync()
    elapsed=back.clock()-start
    return dict(arm=arm, rep=rep, id=item["id"], elapsed_s=elapsed, prefill_s=prefill,
                output=result, wall_delivered=result is not None and elapsed<=WALL,
                rmst_s=min(WALL,elapsed) if result is not None else WALL,
                raw_logical=pool.consumed, raw_physical=pool.physical,
                unused_physical=pool.physical-pool.consumed, cutoff=pool.cutoff,
                prompt_token_sha=prompt["token_sha"], first_raw_sha=pool.first_raw_sha)


def resolve_raw(row,replay):
    if row["output"] is not None:
        return row["raw_logical"]<=RAW_CAP
    if row["raw_logical"]>=RAW_CAP:
        return False
    if replay is None:
        return None
    if replay["output"] is not None:
        return replay["raw_logical"]<=RAW_CAP
    if replay["raw_logical"]>=RAW_CAP:
        return False
    return None


def analyze(rows):
    combined={a:{} for a in ARMS}
    for row in rows:
        combined[row["arm"]].setdefault(row["id"],[]).append(row)
    stats={}
    for arm,contexts in combined.items():
        flat=[r for group in contexts.values() for r in group]
        total=len(flat)
        low=sum(r["raw32768"] is True for r in flat)/total
        undecided=sum(r["raw32768"] is None for r in flat)
        stats[arm]=dict(requests=total,wall_delivered=sum(r["wall_delivered"] for r in flat),
            wall_delivery=mean(r["wall_delivered"] for r in flat),rmst_s=mean(r["rmst_s"] for r in flat),
            wall_p95_s=p95([r["elapsed_s"] for r in flat]),
            prefill_p95_s=p95([r["prefill_s"] for r in flat]),
            raw32768_delivery_range=[low,low+undecided/total],raw32768_unresolved=undecided,
            mean_physical_raw=mean(r["raw_physical"] for r in flat),
            mean_logical_raw=mean(r["raw_logical"] for r in flat),
            mean_replay_physical_raw=mean(r["audit_raw_physical"] for r in flat))
    comparisons={}
    first=combined["wald1024"]
    for arm in ARMS[1:]:
        other=combined[arm]
        assert first.keys()==other.keys()
        diff={name:[] for name in ("delivery","rmst_s","physical_raw","low_raw32768","high_raw32768")}
        for ctx,a in sorted(first.items()):
            x={r["rep"]:r for r in a}
            y={r["rep"]:r for r in other[ctx]}
            assert x.keys()==y.keys()
            pairs=[(v,y[k]) for k,v in sorted(x.items())]
            diff["delivery"].append(mean(int(v["wall_delivered"])-int(w["wall_delivered"]) for v,w in pairs))
            diff["rmst_s"].append(mean(v["rmst_s"]-w["rmst_s"] for v,w in pairs))
            diff["physical_raw"].append(mean(v["raw_physical"]-w["raw_physical"] for v,w in pairs))
            diff["low_raw32768"].append(mean(int(v["raw32768"] is True)-int(w["raw32768"] is not False) for v,w in pairs))
            diff["high_raw32768"].append(mean(int(v["raw32768"] is not False)-int(w["raw32768"] is True) for v,w in pairs))
        comparisons[arm]={m:confidence(v,(arm,m)) for m,v in diff.items()}
    return dict(rows=len(rows),contexts=len(first),cap_logical_raw=RAW_CAP,wall_s=WALL,
                prefill_included=True,prefetch=1024,microbatch=128,arms=stats,paired_wald_minus=comparisons)


def run_block(back, out, stage, panel, samplers, emit):
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for item in panel:
        for rep in range(REPS[stage]):
            name=out/f"{item['id']}-{rep:03d}.json"
            if not name.exists():
                order=list(ARMS)
                Random(fixed_seed("strict-patch-interleave-v1",stage,item["id"],rep)).shuffle(order)
                group=[run_trial(back,item,stage,rep,a,samplers[a]) for a in order]
                hashes={v["first_raw_sha"] for v in group if v["first_raw_sha"] is not None}
                if len(hashes)>1 or len({v["prompt_token_sha"] for v in group})!=1:
                    raise RuntimeError("strict patch pair changed source or prompt")
                # The fixed-cap replay is a separate diagnostic, outside all measured 2 s requests in this pair.
                for row in group:
                    replay=None
                    if resolve_raw(row,None) is None:
                        a=row["arm"]
                        replay=run_trial(back,item,stage,rep,a,samplers[a],logical_only=True)
                        if (replay["prompt_token_sha"]!=row["prompt_token_sha"] or
                            (row["first_raw_sha"] is not None and replay["first_raw_sha"]!=row["first_raw_sha"])):
                            raise RuntimeError("strict patch cap replay changed source or prompt")
                    row["raw32768"]=resolve_raw(row,replay)
                    row["audit_raw_physical"]=replay["raw_physical"] if replay else 0
                    row["audit_raw_logical"]=replay["raw_logical"] if replay else 0
                    row["audit_elapsed_s"]=replay["elapsed_s"] if replay else 0.
                locked(name,group)
                if stage=="smoke" and not rows:
                    emit("PATCH1024_FIRST_REAL",path=str(name),sha256=digest(name.read_bytes()))
            rows.extend(json.loads(name.read_bytes()))
    return rows,analyze(rows)


def strict_patch(args,emit,package):
    source=args.source
    anchor=source/"Claude_worksapce/A_STAR_Long/calm_quality"
    sys.path.insert(0,str(anchor))
    from collision_power import sample_collision
    from fractional_power import sample_old, sample_reject
    samplers=dict(zip(ARMS,(sample_collision,sample_old,sample_reject)))
    panel=json.loads(args.panel.read_bytes())
    check_panel(panel,args.history,args.out)
    root=args.out/"strict_patch1024"
    back=native_preflight(source,root,"patch1024")
    runtime={"hardware":back.hardware,"runtime_id":back.runtime_id,"panel_sha256":digest(args.panel.read_bytes()),
             "reps":REPS,"word_table_selector_used":False,"logical_cap":RAW_CAP,"deadline_s":WALL,
             "script_sha256":digest(Path(__file__).read_bytes())}
    locked(root/"runtime.json",runtime)
    records=[]
    for stage in ("smoke","dev","holdout"):
        items=panel[stage]
        back.context(items[0]["prompt"])
        back.batch(128)
        back.sync()
        emit("PATCH1024_STAGE_START",phase=stage,contexts=len(items),reps=REPS[stage])
        size=BLOCK if stage=="holdout" else len(items)
        for i in range(0,len(items),size):
            block=i//size
            block_dir=root/stage/f"{block:02d}"
            rows,summary=run_block(back,block_dir,stage,items[i:i+size],samplers,emit)
            locked(block_dir/"summary.json",summary)
            label=f"patch1024-{stage}" if stage!="holdout" else f"patch1024-holdout.{block:02d}"
            package(label,{"summary.json":summary,"rows.json":rows,"runtime.json":runtime})
            if stage=="holdout":
                records.extend(rows)
            emit("PATCH1024_BLOCK_VERIFIED",phase=stage,block=block,rows=len(rows))
    summary=analyze(records)
    locked(root/"holdout.patch.summary.json",summary)
    package("patch1024-holdout",{"holdout.patch.summary.json":summary})
    emit("PATCH1024_COMPLETE",contexts=48,rows=len(records))
