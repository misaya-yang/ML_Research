"""Describe the registered FK strength choice and reconcile its dev acquisition."""
import argparse
import json
from pathlib import Path
import numpy as np

from bank_common import guard
from live_manifests import choose_lambda
from profiles import ci
from register_claims import register
from replay import paired_draws
from run_state import ledger,save


def calculate():
    choices,source=choose_lambda()
    run=source["run_id"]
    seal,job,_=guard.require_sealed(run)
    m=json.loads(Path(job["cmd"][job["cmd"].index("--manifest")+1]).read_text())
    rows=guard.load_sealed_rows(run);guard.assert_split(rows,"dev")
    ids=m["problem_ids"];pos={pid:i for i,pid in enumerate(ids)}
    hit={c["id"]:np.zeros(len(ids),dtype=bool) for c in m["configurations"]}
    for r in rows:hit[r["configuration"]][pos[r["root_id"]]]|=bool(r["events"][r["target"]])
    bs=paired_draws(dict(ids=ids,diff=True),2000,len(ids),82913)
    events=[]
    for event,choice in choices.items():
        grid=[]
        for c in m["configurations"]:
            if c["event"]!=event:continue
            outcomes=hit[c["id"]]
            assert outcomes.mean()==choice["dev_success"][c["id"]]
            grid.append(dict(strength=c["lambda"],any_hit=float(outcomes.mean()),ci95=ci(outcomes[bs].mean(1))))
        events.append(dict(event=event,selected_strength=choice["strength"],width=choice["width"],grid=grid))
    work=sum(r["nfe_spent"] for r in rows)
    assert work==len(ids)*sum(c["lanes"] for c in m["configurations"])*m["cap"]
    failed=[]
    for p in sorted(guard.run_dir(run).glob("FAILED.attempt*")):
        old=json.loads(p.read_text())
        record=dict(attempt=old["attempt"],rows=old["rows"],elapsed_s=old["elapsed_s"],
                    reason=old["reason"],receipt_sha256=guard.sha256_file(p))
        trace=guard.run_dir(run)/"stderr.log"
        archived=guard.RUNS/"archives/code/a39cd370ebe4cc0feaf2bbf15e769b52670791ccb3470bbf69f20640cc08c8cc/live_diffusion.py"
        if (old["attempt"]==1 and old["rows"]==0 and archived.is_file() and
            trace.is_file() and "Cannot convert a MPS Tensor to float64" in trace.read_text()):
            first=m["configurations"][0]
            calls=min(first["resample_steps"])+1
            record.update(submitted_image_nfe=calls*min(m["block_size"],len(ids))*first["lanes"],
                          submitted_model_calls=calls,runner_sha256=guard.sha256_file(archived),
                          basis="Control-flow reconstruction. The first root block and first population reached "
                                "the first resampling point after its model call. Hardware execution time has its own receipt.")
        failed.append(record)
    dest=guard.RUNS/"analysis/diagnostics/D1_lambda_choice.json"
    out=dict(inputs=[source],roots=len(ids),root_cluster_size=32,seed=82913,replicates=len(bs),
             events=events,sealed_image_nfe=work,sealed_wrapper_elapsed_s=seal["elapsed_s"],failed_attempts=failed,
             scope="Development calibration of four-lane any-hit. All strengths share random streams. "
                   "Select the largest empirical any-hit rate, breaking a tie toward the smallest strength. "
                   "The intervals describe the calibration cohort.")
    save(dest,out)
    return dest,out


def record():
    path,out=calculate()
    title="D1 FK calibration · dev choices"
    sentences=[f"D1.{r['event']} selected FK strength {r['selected_strength']} at calibration width {r['width']}."
               for r in out["events"]]
    if title not in guard.LEDGER.read_text():
        ledger(title,[str(path.relative_to(guard.REPO))+" sha256 "+guard.sha256_file(path),*sentences,
                      "Each point uses the same preassigned roots. The earlier failed attempt is accounted for separately."])
    for i,words in enumerate(sentences):
        for k in ("selected_strength","width"):register(f"D1_lambda_{i}_{k}",path,f"events.{i}.{k}",guard.LEDGER,words)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--record",action="store_true")
    if p.parse_args().record:record()
    else:calculate()
