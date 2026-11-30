"""Reconcile the frozen extra cohorts and the work actually charged at G1."""
import json
from pathlib import Path

from bank_common import extension_debits,guard,resolved_run
from profiles import load_bank
from run_state import save


def calculate():
    folder=guard.RUNS/"analysis/gates"
    decision=json.loads((folder/"G1.json").read_text())
    if decision["extension_usage"] is None:return None
    plan_path=folder/"G1_extension_plan.json"
    if guard.sha256_file(plan_path) not in guard.LEDGER.read_text():raise ValueError("Missing frozen extension plan")
    planned=json.loads(plan_path.read_text())
    usage={r["run_id"]:r for r in decision["extension_usage"]}
    rows=[]
    for entry in planned["entries"]:
        parent=entry["parent"]
        seal,parent_job,_=guard.require_sealed(parent["run_id"])
        manifest=Path(parent_job["cmd"][parent_job["cmd"].index("--manifest")+1])
        assert guard.sha256_file(manifest)==parent["manifest_sha256"] and seal["rows_sha256"]==parent["rows_sha256"]
        original_n=len(json.loads(manifest.read_text())["problem_ids"])
        limit=int(entry["parent_work"]*entry["fraction_limit"])
        actual=settled=unsettled=added=0
        physical=None
        if entry["additional_ids"]:
            physical=resolved_run(entry["logical_run"])
            m,groups,_=load_bank(physical,"dev")
            ids=m["problem_ids"][m["parent_n"]:]
            assert len(ids)==entry["additional_ids"] and original_n==m["parent_n"] and m["additional_work_limit"]==limit
            cost="nfe_spent" if m["cell"].startswith("D") else "gen_len"
            actual=sum(row[cost] for pid in ids for row in groups[pid])
            added=len(ids)
            debits=extension_debits(guard.run_dir(physical))
            settled=sum(r["debit"] for r in debits if r["settled"])
            unsettled=sum(r["debit"] for r in debits if not r["settled"])
            assert actual==usage[physical]["additional_work"] and settled+unsettled==usage[physical]["total_debit_including_unsettled_reservations"]
        charged=settled+unsettled
        assert actual<=charged<=limit
        rows.append(dict(cell=entry["cell"],parent_run=parent["run_id"],extension_run=physical,
            work_unit="image-NFE" if entry["cell"].startswith("D") else "generated tokens",
            parent_n=original_n,planned_new=entry["additional_ids"],sealed_new=added,combined_n=original_n+added,
            parent_work=entry["parent_work"],allowed_extra_work=limit,booked_for_new_ids=entry["reserved_new_work"],
            booked_worst_including_retry_reserve=entry["maximum_booked_work"],work_in_sealed_new_rows=actual,
            settled_debit=settled,unsettled_debit=unsettled,total_debit=charged,unused_allowance=limit-charged,
            charged_fraction=charged/entry["parent_work"]))
    if {r["extension_run"] for r in rows if r["extension_run"]}!=set(usage):raise ValueError("Unaccounted extension run")
    dest=folder/"G1_extension_accounting.json"
    save(dest,dict(plan_sha256=guard.sha256_file(plan_path),gate_sha256=guard.sha256_file(folder/"G1.json"),cells=rows,
         interpretation="Original banks stay in the analysis. The single added cohort was booked using capped whole-unit costs. "
                        "The work allowance is a ceiling. Unsettled reservations are charged at their full reserved cost."))
    return dest


if __name__=="__main__":calculate()
