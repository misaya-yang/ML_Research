"""Launch one frozen manifest via the plan's serial GPU guard, retaining refusals."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from bank_common import guard,resolved_run
from run_state import ledger, now, refresh, save


def design_precision(m,forecast):
    """Select the planning MDEs already fixed for the observations this job buys."""
    bank=m["purpose"]=="atlas"
    entropy=m.get("arm")=="entropy"
    if m.get("configurations"):
        arms={c["id"] for c in m["configurations"]}
    elif m.get("arm")=="lattice":
        arms={f"couple_d{m['coupling_depth']}"}
    else:
        arms={m.get("arm")}
    entries=[]
    for i,row in enumerate(forecast["point_predictions"]):
        if row["cell"].split(".")[0]!=m["cell"]:continue
        is_entropy=row["family"]=="entropy_branch_fixed_t_approximation"
        if (bank and not is_entropy) or (entropy and is_entropy):
            entries.append(dict(cell=row["cell"],family=row["family"],budget_multiplier=row["budget_multiplier"],
                                gain_difference_mde=row["min_detectable_gamma_difference"],
                                freeze_field=f"point_predictions.{i}.min_detectable_gamma_difference"))
    for i,row in enumerate(forecast["bounds"]):
        if row["cell"].split(".")[0]!=m["cell"]:continue
        if row["arm"] in arms or (bank and row["arm"].startswith("importance_")):
            entries.append(dict(cell=row["cell"],arm=row["arm"],budget_multiplier=row["budget_multiplier"],
                                **row["planned_precision"],freeze_field=f"bounds.{i}.planned_precision"))
    return entries


def record_precision(m,forecast,physical,manifest,sha):
    entries=design_precision(m,forecast)
    if not entries:raise ValueError("This test acquisition has no corresponding frozen precision assessment")
    path=guard.RUNS/"analysis/predictions/planned_precision"/(physical+".json")
    data=dict(run_id=physical,manifest_sha256=guard.sha256_file(manifest),prediction_sha256=sha,
              entries=entries,scope="Prospective planning approximations computed from dev only.")
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        with path.open("x") as f:json.dump(data,f,indent=2,allow_nan=False);f.write("\n")
    if json.loads(path.read_text())!=data:raise ValueError("Existing precision receipt differs from the freeze")
    title=physical+" · prospective detectable effects"
    if title not in guard.LEDGER.read_text():
        ledger(title,[str(path.relative_to(guard.REPO))+" sha256 "+guard.sha256_file(path),
                      "The receipt lists all applicable effect sizes by gain, event and budget before acquisition."])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("run_id")
    p.add_argument("--hours", required=True, type=float)
    p.add_argument("--retry", action="store_true")
    args = p.parse_args()
    manifest = guard.WS/"manifests"/(args.run_id+".json")
    m = json.loads(manifest.read_text())
    physical=resolved_run(args.run_id)
    if m["cell"].startswith("D") and m["purpose"] in ("atlas","atlas_extension","lambda_calibration","live"):
        if not (guard.WS/"manifests/seed_domains"/(args.run_id+".json")).is_file():
            raise ValueError("Reserve the effective diffusion RNG domain before this launch")
    assert guard.sha256_file(manifest) in guard.LEDGER.read_text()
    if m["split"] == "test":
        sha=guard.require_prediction_freeze()
        forecast=json.loads(guard.FREEZE.read_text())
        if m["purpose"]=="atlas":
            expected=forecast["test_design"][m["cell"]]
            assert expected["run_id"]==physical and expected["manifest_sha256"]==guard.sha256_file(manifest)
        else:
            assert m["freeze_sha256"]==sha
        record_precision(m,forecast,physical,manifest,sha)
    common = ["env","PYTHONDONTWRITEBYTECODE=1","HF_HUB_OFFLINE=1","HF_HUB_DISABLE_TELEMETRY=1",
              "TOKENIZERS_PARALLELISM=false","OMP_NUM_THREADS=4","MKL_NUM_THREADS=4","OPENBLAS_NUM_THREADS=4"]
    if m["cell"].startswith("D"):
        runtime = Path.home()/"models/particle-research/runtime"
        exe = Path.home()/"miniconda3/envs/aidemo/bin/python"
        script = m.get("runner","diffusion_bank.py")
        assert script in ("diffusion_bank.py","live_diffusion.py")
        common += ["PYTORCH_ENABLE_MPS_FALLBACK=0",f"PYTHONPATH={runtime}"]
    else:
        exe = guard.REPO/"results/local_runs/ancestry-budget-20261125/mlx_env/bin/python"
        script = m.get("runner","llm_bank.py")
        assert script in ("llm_bank.py","live_llm.py")
        common += ["PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader"]
    cmd = [sys.executable,"-B",str(guard.WS/"tools/gpu_job.py"),"--run-id",physical,
           "--expect-rows",str(m["expect_rows"]),"--max-hours",str(args.hours)]
    if args.retry:
        cmd.append("--allow-retry")
    cmd += ["--",*common,str(exe),"-B",str(guard.WS/"src"/script),"--manifest",str(manifest),"--resume"]
    # The wrapper checks ps, RAM, disk and lock before starting any child.
    child = subprocess.Popen(cmd,stderr=subprocess.PIPE,text=True)
    lock=guard.RUNS/".gpu.lock"
    for _ in range(20):
        if child.poll() is not None:break
        if lock.exists():
            try:holder=json.loads(lock.read_text())
            except (FileNotFoundError,ValueError):holder={}
            if holder.get("pid")==child.pid:
                save(guard.WS/"STATE.json",refresh())
                break
        time.sleep(.05)
    _, error = child.communicate()
    if error and child.returncode!=75:
        print(error,file=sys.stderr,end="")
    if child.returncode == 75:
        path = guard.RUNS/"analysis/bootstrap/launch_refusals.jsonl"
        with path.open("a") as f:
            # Keep refusal reason and resource values; avoid unrelated command arguments.
            try:
                detail = json.loads(error.strip().splitlines()[-1])
                for proc in detail.get("processes",[]):
                    proc.pop("cmd",None)
            except (IndexError,ValueError):
                detail = {"refused":"unknown"}
            f.write(json.dumps(dict(run_id=physical,manifest=manifest.name,time_utc=now(),detail=detail))+"\n")
            print(json.dumps(detail),file=sys.stderr)
    save(guard.WS/"STATE.json",refresh())
    return child.returncode


if __name__ == "__main__":
    sys.exit(main())
