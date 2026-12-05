"""Post-dev child of the existing G4 CALM worker."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from time import sleep
from zipfile import ZipFile, ZIP_DEFLATED

# The deployment leaves the validated worker bytes in this sibling file.
import calm_pro_deadline_base as base
from calm_confirmation import canonical, locked, digest, check_panel
from calm_strict_patch import strict_patch

BLOCK_SIZE = 8
BLOCK_REPS = 32
MIN_TIMELY = .90
MAX_UNRESOLVED = .10


def emit(args, event, **fields):
    row = dict(utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               event=event, pid=os.getpid(), **fields)
    path=args.out.parent/"handoff_events.jsonl"
    with path.open("a") as f:
        f.write(json.dumps(row,sort_keys=True)+"\n")
    print(json.dumps(row,sort_keys=True),flush=True)


def read(path):
    return json.loads(path.read_bytes())


def package(args, name, files):
    stream=BytesIO()
    with ZipFile(stream,"w",compression=ZIP_DEFLATED) as z:
        for k,v in sorted(files.items()):
            z.writestr(k,v)
        z.writestr("manifest.json",canonical({k:digest(v) for k,v in files.items()}))
    raw=stream.getvalue()
    folder=args.out.parent/"readback"
    folder.mkdir(exist_ok=True)
    dest=folder/(name+".zip")
    if dest.exists():
        with ZipFile(dest) as z:
            old=read_bytes(z,"manifest.json")
        if old!={k:digest(v) for k,v in files.items()}:
            raise RuntimeError(f"archive identity mismatch {name}")
        raw=dest.read_bytes()
    else:
        pending=dest.with_suffix(".part")
        pending.write_bytes(raw)
        pending.replace(dest)
    receipt=dict(archive=dest.name,sha256=digest(raw),bytes=len(raw))
    locked(folder/(name+".receipt.json"),receipt)
    emit(args,"ARCHIVE_READY",**receipt)
    return receipt


def read_bytes(zip_file,name):
    return json.loads(zip_file.read(name))


def freeze(args, dev_error=None):
    out=args.out
    try:
        clock=read(out/"dev_short_clock.json")
        dev=read(out/"dev_short"/"summary.json")
        chosen=read(out/"dev_jackknife_frozen.json")
        jk=chosen["arm"]
        score=dev["score"]
        active={a:score[a] for a in ("pure_wald","same_prefix_wald",jk,"factorial640")}
        conditions={
            "sixteen_dev_times_32":dev["requests"]==16*32,
            "cutoff_and_comparator_frozen":jk in base.ADAPTIVE and chosen["deadline_s"]==clock["deadline_s"]==dev["deadline_s"],
            "short_grid_reaches_anchors":clock["grid_reaches_anchors"],
            "four_arms_nonempty_and_capped":all(0<r["physical_raw_mean"]<=640 and r["physical_raw_p95"]<=640
                                                for r in active.values()),
            "hybrid_and_cheap_deliver":all(active[a]["deliver"]>=MIN_TIMELY for a in ("same_prefix_wald",jk,"factorial640")),
            "enough_paired_reference_resolved":all(active[a]["unresolved"]/dev["requests"]<=MAX_UNRESOLVED
                                                   for a in active),
            "dev_process_completed":dev_error is None,
        }
        decision=dict(route="strict_patch_first",word_secondary=all(conditions.values()),
            reasons=[k for k,v in conditions.items() if not v],conditions=conditions,
            chosen_jackknife=jk,deadline_s=clock["deadline_s"],first_block_contexts=48,
            reps_per_context=BLOCK_REPS,
            cohort="48 frozen independent contexts, initial block; not a declared final sample size",
            l2_precision_scenarios=chosen["planned_independent_contexts_for_l2_half_width"],
            dev_summary_sha256=digest((out/"dev_short"/"summary.json").read_bytes()))
        payload={"dev_summary.json":canonical(dev),"clock.json":canonical(clock),
                 "chosen_jackknife.json":canonical(chosen),"decision.json":canonical(decision)}
    except (FileNotFoundError, KeyError, TypeError, ValueError) as error:
        decision=dict(route="strict_patch_first",word_secondary=False,
                      reasons=["incomplete_dev_receipt"],detail=dev_error or str(error))
        payload={"decision.json":canonical(decision)}
    locked(out/"postdev_decision.json",decision)
    package(args,"dev-decision",payload)
    emit(args,"DEV_FROZEN",**decision)
    return decision


def cuda_clear():
    for _ in range(12):
        p=subprocess.run(["nvidia-smi","--query-compute-apps=pid","--format=csv,noheader,nounits"],
                         capture_output=True,text=True,check=True,timeout=8)
        if not p.stdout.strip():
            return
        sleep(5)
    raise RuntimeError("another CUDA process owns the device")


def records(run):
    for t in sorted((run/"timed").glob("*.json")):
        row=read(t)
        row.pop("snapshot")
        row["audit"]=read(run/"audit"/t.name)
        yield row


def word_holdout(args,decision):
    panel=read(args.panel)
    check_panel(panel,args.history,args.out)
    contexts=panel["holdout"]
    assert len(contexts)==48
    cuda_clear()
    anchor=args.source/"Claude_worksapce/A_STAR_Long/calm_quality"
    sys.path.insert(0,str(anchor))
    back=base.native_preflight(args.source,args.out,"word640")
    old=read(args.out/"runtime.json")
    assert (back.hardware,back.runtime_id)==(old["hardware"],old["runtime_id"])
    assert old["panel_sha256"]==digest(args.panel.read_bytes())
    back.context(contexts[0]["prompt"])
    back.batch(64)
    back.sync()
    emit(args,"HOLDOUT_CUDA_STARTED",contexts=len(contexts),reps=BLOCK_REPS)
    all_rows=[]
    for i in range(0,len(contexts),BLOCK_SIZE):
        block=contexts[i:i+BLOCK_SIZE]
        number=i//BLOCK_SIZE
        path=args.out/"holdout"/f"{number:02d}"
        score=base.run_panel(back,block,"holdout",BLOCK_REPS,decision["deadline_s"],
                             (decision["chosen_jackknife"],"factorial640"),path)
        rows=list(records(path))
        assert len(rows)==len(block)*BLOCK_REPS
        all_rows.extend(rows)
        source_shas={str(f.relative_to(path)):digest(f.read_bytes())
                     for folder in ("timed","audit") for f in sorted((path/folder).glob("*.json"))}
        receipt=package(args,f"holdout.{number:02d}",
             {"block_summary.json":canonical(score),"compact_rows.json":canonical(rows),
              "remote_raw_sha256.json":canonical(source_shas)})
        emit(args,"HOLDOUT_BLOCK_VERIFIED",block=number,contexts=len(block),requests=len(rows),**receipt)
    full=dict(contexts=len(contexts),requests=len(all_rows),frozen=decision,score=base.score(all_rows))
    locked(args.out/"holdout_first48.summary.json",full)
    package(args,"word-first48-final",{"holdout_first48.summary.json":canonical(full)})
    emit(args,"FOLLOWUP_COMPLETE",route="holdout",requests=len(all_rows))


def cli():
    p=ArgumentParser(description=__doc__)
    for name in ("source","out","panel","history"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--stage",choices=("smoke","dev"),required=True)
    p.add_argument("--followup",action="store_true")
    p.add_argument("--word-secondary",action="store_true")
    args=p.parse_args()
    if args.word_secondary:
        word_holdout(args,read(args.out/"postdev_decision.json"))
        return
    if args.followup:
        decision=read(args.out/"postdev_decision.json")
        emit(args,"PATCH1024_SWITCH",profile="strict_exact_three_arms_1024_micro128_include_prefill")
        cuda_clear()
        strict_patch(args,lambda kind,**fields:emit(args,kind,**fields),
                     lambda name,files:package(args,name,{k:canonical(v) for k,v in files.items()}))
        if decision["word_secondary"]:
            os.execv(sys.executable,[sys.executable,"-Bu",str(Path(__file__).resolve()),*sys.argv[1:],"--word-secondary"])
        else:
            emit(args,"WORD_SECONDARY_DEFERRED",reasons=decision["reasons"])
            emit(args,"FOLLOWUP_COMPLETE",route="strict_patch1024")
        return
    dev_error=None
    try:
        base.main(args)
    except Exception as error:
        emit(args,"CUDA_STAGE_FAILED",phase=args.stage,detail=str(error))
        if args.stage=="smoke":
            raise
        dev_error=str(error)
    if args.stage=="smoke":
        first=sorted((args.out/"smoke"/"timed").glob("*.json"))
        assert len(first)==4
        package(args,"word-smoke",{"summary.json":(args.out/"smoke"/"summary.json").read_bytes(),
                                   "first_timed.json":first[0].read_bytes(),
                                   "runtime.json":(args.out/"runtime.json").read_bytes()})
        return
    # Replace only this child process so that its CUDA context is released.
    freeze(args,dev_error)
    os.execv(sys.executable,[sys.executable,"-Bu",str(Path(__file__).resolve()),*sys.argv[1:],"--followup"])


if __name__=="__main__":
    try:
        cli()
    except Exception as error:
        flag=sys.argv.index("--out")
        ns=type("Output",(),{"out":Path(sys.argv[flag+1])})()
        emit(ns,"HANDOFF_FAILED",detail=str(error))
        raise
