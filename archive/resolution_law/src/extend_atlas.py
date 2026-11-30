"""Prepare the single G1 precision extension on further preassigned dev IDs."""
import json
from pathlib import Path
from bank_common import digest,extension_debits,guard
from manifests import write_manifest
from profiles import load_bank
from run_state import ledger,now,save

PLAN=guard.RUNS/"analysis/gates/G1_extension_plan.json"
POOLS={"L1":"math","L2":"math","L5":"math","L3":"countdown","L3b":"countdown",
       "L4":"MBPP","D1":"cifar10","D2":"butterfly"}


def prepare():
    if PLAN.exists() or guard.FREEZE.exists():raise ValueError("The single dev extension has already been fixed or the forecast frozen")
    pre=guard.RUNS/"analysis/gates/G1_pending_extension.json"
    original=json.loads(pre.read_text())
    if not any(c["name"]=="min_cells_classified" and not c["pass"] for c in original["checks"]):
        raise ValueError("The registered precision extension is not indicated")
    atlas=json.loads((guard.RUNS/"analysis/atlas/atlas.json").read_text())
    directory=guard.RUNS/"analysis/atlas"
    if guard.sha256_file(directory/"atlas.json")!=original["atlas_sha256"]:
        raise ValueError("Original atlas differs from its provisional G1 receipt")
    snapshots={}
    before=directory/"pre_extension";before.mkdir(exist_ok=True)
    for src in [directory/"atlas.json",*sorted(directory.glob("*_dev.json")),*sorted(directory.glob("*_dev_moments.json"))]:
        dst=before/src.name
        if not dst.exists():dst.open("xb").write(src.read_bytes())
        snapshots[src.name]=guard.sha256_file(dst)
        assert snapshots[src.name]==guard.sha256_file(src)
    splits=json.loads((guard.WS/"splits.json").read_text())
    # Choose by inadequate precision alone. All events on one sampler share one bank.
    jobs=sorted({r for c in atlas["cells"] if c["split"]=="dev" and not c["classified"] for r in c["run_ids"]})
    if not jobs:raise ValueError("No eligible registered bank to extend")
    entries=[]
    for run in jobs:
        m,groups,src=load_bank(run,"dev")
        assert m["purpose"]=="atlas"
        diff=m["cell"].startswith("D");n=len(groups);pool=POOLS[m["cell"]]
        order=sorted((i for i,h in splits["pools"][pool].items() if int(h[0],16)<8),key=splits["pools"][pool].get)
        assert order[:n]==m["problem_ids"] # initial membership and all split assignments remain fixed
        observed=sum(r["nfe_spent"] if diff else r["gen_len"] for rows in groups.values() for r in rows)
        limit=guard.prereg()["G1"]["extension_ladder_max_extra_compute_fraction"]
        cap=m["cap"];grid=m["depths"]
        per_id=(cap+m["K"]*sum(cap-t for t in grid) if diff else
                (m["K"]+m["B"])*cap+m["B"]*m["K"]*sum(cap-t for t in grid))
        # Reserve a complete worst-case capped bank per admitted problem. This
        # guarantees the compute ceiling and deterministic sealing without using
        # the outcomes or realized lengths of the new problems to choose them.
        group_size=32 if diff else 1
        slots=int(observed*limit)//per_id
        retry_allowance=min(2,max(0,slots-group_size))
        extra=min(n//2,max(0,slots-retry_allowance),len(order)-n)
        if diff:extra=(extra//32)*32
        entry=dict(cell=m["cell"],parent=src,parent_work=observed,fraction_limit=limit,
                   worst_work_per_new_id=per_id,additional_ids=extra,reserved_new_work=extra*per_id,
                   retry_reserve_ids=retry_allowance,maximum_booked_work=(extra+retry_allowance)*per_id)
        if extra:
            ids=order[:n+extra]
            ext={k:v for k,v in m.items() if k!="created_utc"}
            ext.update(purpose="atlas_extension",problem_ids=ids,problem_ids_sha=digest(ids),
                       parent_run=run,parent_manifest_sha=src["manifest_sha256"],parent_rows_sha=src["rows_sha256"],
                       parent_n=n,extension_pool=pool,additional_work_limit=int(observed*limit),
                       worst_new_work_per_id=per_id,retry_reserve_ids=retry_allowance,block_size=1,
                       expect_rows=len(ids)*m["rows_per_problem"])
            logical=f"{m['cell']}_bank_dev_extension_v1"
            path=write_manifest(logical,ext)
            entry.update(logical_run=logical,manifest_sha=guard.sha256_file(path))
        else:entry["reason"]="No additional complete cluster fits the immutable cap and work ceiling"
        entries.append(entry)
    if not any(e["additional_ids"] for e in entries):raise ValueError("No affordable complete extension bank")
    save(PLAN,dict(created_utc=now(),original_gate=str(pre.relative_to(guard.REPO)),original_atlas_files=snapshots,
        original_gate_sha=guard.sha256_file(pre),entries=entries,
        design="One precision-only extension. Each combined dev bank preserves every original row. New independent problems follow the already salted public pool order. Full geometry and the realized-work ceiling are enforced per cell."))
    ledger("G1 precision extension · FROZEN",[str(PLAN.relative_to(guard.REPO))+" sha256 "+guard.sha256_file(PLAN),
           "The registered work ceiling is allocated once. Only additional complete dev problems at unchanged B, K, depth, cap and sampler can be admitted. No new test data."])


def completed():
    if not PLAN.exists():return None
    if guard.sha256_file(PLAN) not in guard.LEDGER.read_text():raise ValueError("Unregistered extension decision")
    from bank_common import resolved_run
    plan=json.loads(PLAN.read_text());usage=[];pending=False
    assert guard.sha256_file(guard.REPO/plan["original_gate"])==plan["original_gate_sha"]
    assert all(guard.sha256_file(guard.RUNS/"analysis/atlas/pre_extension"/name)==sha
               for name,sha in plan["original_atlas_files"].items())
    for e in plan["entries"]:
        if not e["additional_ids"]:continue
        run=resolved_run(e["logical_run"])
        folder=guard.run_dir(run)
        if not (folder/"SEALED").exists():
            failed=folder/"FAILED"
            if failed.exists():
                rec=json.loads(failed.read_text())
                mp=guard.WS/"manifests"/(e["logical_run"]+".json")
                assert guard.sha256_file(mp)==e["manifest_sha"]
                m=json.loads(mp.read_text())
                charged=sum(r["debit"] for r in extension_debits(folder))
                count=rec["rows"]
                rowfile=folder/"rows.jsonl"
                if count and rowfile.is_file() and rowfile.stat().st_size:
                    with rowfile.open("rb") as f:
                        f.seek(-1,2);count-=int(f.read(1)!=b"\n")
                future=max(0,len(m["problem_ids"])-max(m["parent_n"],count//m["rows_per_problem"]))
                cannot_admit=future>0 and m["additional_work_limit"]-charged<m["worst_new_work_per_id"]
                if rec["attempt"]>=3 or cannot_admit:
                    dest=guard.RUNS/"analysis/gates/extension_failures"/(run+".json")
                    failure=dict(run_id=run,status="technical_exhaustion",attempt=rec["attempt"],
                        failed_receipt_sha256=guard.sha256_file(failed),reason=rec["reason"],
                        partial_rows=rec["rows"],expected_rows=m["expect_rows"],debit_including_uncertain_work=charged,
                        work_limit=m["additional_work_limit"],cannot_admit_next_problem=cannot_admit,
                        plan_sha256=guard.sha256_file(PLAN),
                        disposition="Partial rows are excluded. This is a technical acquisition failure requiring a logged scope decision; it is not an atlas kill.")
                    save(dest,failure)
                    raise RuntimeError(f"Terminal extension acquisition failure {run}. See {dest}; no scientific G1 verdict issued")
            pending=True
            continue
        m,groups,src=load_bank(run,"dev");ids=m["problem_ids"][m["parent_n"]:]
        diff=m["cell"].startswith("D")
        work=sum(r["nfe_spent"] if diff else r["gen_len"] for pid in ids for r in groups[pid])
        assert work<=e["reserved_new_work"]<=m["additional_work_limit"]
        debits=extension_debits(folder);charged=sum(r["debit"] for r in debits)
        reservations=[json.loads(p.read_text()) for p in (folder/"extension_work").glob("*.reserve.json")]
        assert set(ids)=={r["problem_id"] for r in reservations}
        assert work<=charged<=m["additional_work_limit"] and len(debits)>=len(ids)
        hashes=[(p.name,guard.sha256_file(p)) for p in sorted((folder/"extension_work").glob("*.json"))]
        usage.append(dict(run_id=run,inputs=src,original_work=e["parent_work"],additional_work=work,
                          total_debit_including_unsettled_reservations=charged,reservation_files_digest=digest(hashes),
                          realized_sealed_fraction=work/e["parent_work"],charged_fraction=charged/e["parent_work"],
                          maximum_fraction=e["fraction_limit"]))
    return None if pending else usage


if __name__=="__main__":prepare()
