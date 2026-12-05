#!/usr/bin/env python3
"""Compact fail-closed source applicability decision; stdlib only, no GPU."""
import argparse
import hashlib
import json
import math
from pathlib import Path

def digest(b):
    return hashlib.sha256(b).hexdigest()

def require(pred, why):
    if not pred:
        raise ValueError(why)

def summarize(folder, panel_path, mock=False):
    manifest, panel, seal = [(p.read_bytes()) for p in
        (folder/"manifest.json",panel_path,folder/"sealed-progress.json")]
    m,p,s=map(json.loads,(manifest,panel,seal))
    rows={x["id"]:x for x in p["prompts"] if x["split"]=="dev"}
    schema="calm-l-binary-preargmax"+("-mock" if mock else "")+"-v1"
    require(m["schema"]==schema and m["panel_sha256"]==digest(panel)
            and m["kind"]=="sealed-dev" and m["split"]=="dev"
            and m["seed_scope"]==schema+"|sealed-dev-v1","unexpected source or split")
    require(set(s)==set(m["prompt_ids"])==set(rows) and len(rows)==48,"dev coverage")
    require((m["raw"],m["logical_cap"],m["physical_quantum"],m["reps"],m["reference_rows"])
            ==(320,320,64,2,16384),"wrong registered budgets")
    require(m["source"]["action_ids"]==([0,1] if mock else [32,33]),"wrong labels")
    radius=math.sqrt(math.log(2*len(rows)/.05)/(2*m["reference_rows"]))
    receipts=[]; runtime=set()
    for id,d in sorted(s.items()):
        raw=(folder/(id+".json")).read_bytes()
        require(digest(raw)==d,"context seal mismatch")
        v=json.loads(raw); r=v["evaluator_only"]; e=v["evaluator_only_reference"]
        require(v["id"]==id and v["prompt_sha256"]==rows[id]["prompt_sha256"]
                and v["seed_scope"]==m["seed_scope"] and v["choice_order"]==rows[id]["choice_order"],
                "provenance mismatch")
        require(len(v["epochs"])==len(v["raw_tape_hex"])==2 and v["pool_physical_rows"]==
                v["pool_valid_physical"]==640 and not v["pool_unused_rows"],"invalid physical accounting")
        for a,h in zip(v["epochs"],v["raw_tape_hex"]):
            b=bytes.fromhex(h)
            require(len(b)==a["logical_rows"]==a["physical_rows"]==a["valid_physical"]==320
                    and not (set(b)-{0,1}) and digest(b)==a["paid_sha256"],"invalid billed tape")
        n,x=r["calibration_n"],r["calibration_successes"]
        require(n==e["logical_rows"]==e["physical_rows"]==e["valid_physical"]==16384
                and not e["unused_rows"] and type(x) is int and 0<=x<=n
                and x==e["raw_B_count"],"invalid independent reference")
        runtime.add(v["runtime_id"])
        lo,hi=max(0,x/n-radius),min(1,x/n+radius)
        tag="in_band" if .45<=lo<=hi<=.55 else "out_of_band" if hi<.45 or lo>.55 else "unresolved"
        if not mock:
            require(len(v["runtime_id"])==64,"missing runtime fingerprint")
        receipts.append({"id":id,"n":n,"count_b":x,"interval":[lo,hi],"status":tag,
                         "calibration_ties":e["ties_physical"]})
    require(len(runtime)==1,"multiple runtime fingerprints")
    counts={j:sum(v["status"]==j for v in receipts) for j in ("in_band","out_of_band","unresolved")}
    return {"phase":"sealed_dev_source_applicability_not_performance",
            "decision":"prepare_not_launch_holdout" if counts["in_band"]>=8 else "stop_native_lane",
            "bands":counts,"required_in_band":8,"confidence":"simultaneous 95% Hoeffding across all 48",
            "radius":radius,"total_billed_rows":48*(2*320+16384),"contexts":receipts,
            "manifest_sha256":digest(manifest),"panel_sha256":digest(panel),"seal_sha256":digest(seal),
            "runtime_id":next(iter(runtime))}

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder",type=Path); ap.add_argument("panel",type=Path)
    ap.add_argument("--mock",action="store_true"); args=ap.parse_args()
    print(json.dumps(summarize(args.folder,args.panel,args.mock),sort_keys=True))
