"""Local scheduling estimates derived from sealed dev work and frozen geometry."""
import json
from pathlib import Path
import numpy as np
from bank_common import resolved_run
from run_state import guard,now,save


def precision_outlook(rates):
    state=json.loads((guard.WS/"STATE.json").read_text())
    folder=guard.RUNS/"analysis/atlas"
    atlas_path=folder/"pre_extension/atlas.json"
    if not atlas_path.exists():atlas_path=folder/"atlas.json"
    if not atlas_path.exists() or not state.get("planned_dev_banks"):return None
    by={r["cell"]:r for r in json.loads(atlas_path.read_text())["cells"] if r["split"]=="dev"}
    qualified=[];uncertain=[];pending=[];parent_hours=0.;pending_bank_hours=0.
    fraction=guard.prereg()["G1"]["extension_ladder_max_extra_compute_fraction"]
    for run in state["planned_dev_banks"]:
        if run in state.get("waived_dev_banks",{}):continue
        m=json.loads((guard.WS/"manifests"/(run+".json")).read_text())
        cells=[m["cell"]+"."+e for e in m["events"]] if m["cell"].startswith("D") else [m["cell"]]
        if all(c in by for c in cells):
            for c in cells:
                bucket=qualified if by[c]["classified"] else uncertain
                bucket.append(c)
            if any(not by[c]["classified"] for c in cells):
                seal=guard.require_sealed(resolved_run(run))[0]
                parent_hours+=seal["elapsed_s"]/3600
        else:
            pending.extend(cells)
            if run in rates:pending_bank_hours+=rates[run]["projected_hours"]
    required=guard.prereg()["G1"]["min_cells_classified"]
    return dict(atlas_sha256=guard.sha256_file(atlas_path),qualified=qualified,
                measured_without_classification=uncertain,pending=pending,required=required,
                maximum_classifiable_on_primary=len(qualified)+len(pending),
                primary_roster_can_reach_precision=len(qualified)+len(pending)>=required,
                remaining_primary_hours_counting_in_progress_in_full=pending_bank_hours,
                known_extension_hours_at_parent_speed_and_full_work_allowance=parent_hours*fraction,
                scope="Scheduling only, before the single fixed precision extension. Wall time can vary with batching. "
                      "The official G1 calculation waits for the full primary roster.")


def main():
    results={}
    for path in sorted((guard.WS/"manifests").glob("*_bank_*_v*.json")):
        m=json.loads(path.read_text());cell=m["cell"]
        if m["purpose"]!="atlas":continue
        src=(f"G0_{cell}_dev_v1" if cell in ("L1","L3","D1") else
             f"B_cal_{cell}_events_dev_v1" if cell.startswith("D") else f"B_cal_{cell}_{m['model']}_dev_v1")
        full=resolved_run(f"{cell}_bank_dev_v1")
        if (guard.run_dir(full)/"SEALED").is_file():src=full
        if not (guard.run_dir(src)/"SEALED").is_file():continue
        rows=guard.load_sealed_rows(src);guard.assert_split(rows,"dev");seal=guard.require_sealed(src)[0]
        if cell.startswith("D"):
            work=len(m["problem_ids"])*(m["cap"]+m["K"]*sum(m["cap"]-t for t in m["depths"]))
            observed=sum(r["nfe_spent"] for r in rows);unit="image-NFE";method="exact frozen DDIM geometry"
        else:
            lengths=np.array([r["gen_len"] for r in rows if r["kind"] in ("fresh","base")])
            observed=sum(r["gen_len"] for r in rows)
            work=len(m["problem_ids"])*((m["B"]+m["K"])*lengths.mean()+
                  m["B"]*m["K"]*sum(np.maximum(lengths-t,0).mean() for t in m["depths"]))
            unit="decode tokens";method="pilot distribution of fresh lengths, including absorbed prefixes"
        rate=observed/seal["elapsed_s"]
        results[path.stem]=dict(source=src,source_rows_sha=seal["rows_sha256"],manifest_sha=guard.sha256_file(path),
            units=unit,expected_work=float(work),observed_work_per_wall_second=rate,
            projected_hours=float(work/rate/3600),method=method)
    save(guard.RUNS/"analysis/bootstrap/queue_projection.json",dict(updated_utc=now(),runs=results,
          primary_precision_outlook=precision_outlook(results),
          scope="Compute planning only. Calibration throughput can differ from a nested bank with repeated prefills."))


if __name__=="__main__":main()
