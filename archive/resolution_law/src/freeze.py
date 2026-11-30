"""Build a dev-only forecast, audit its exact bytes, then publish the immutable freeze."""
import argparse
from datetime import datetime,timedelta,timezone
import json
from pathlib import Path
from statistics import NormalDist
import numpy as np

from bank_common import guard,resolved_run
from bounds import covariance_ceiling,depth_for_coupling,entropy_approximation,smc_ceiling
from live_manifests import choose_lambda
from profiles import cell_stats,load_bank
from replay import paired_draws,pass_at_budget,policy_gamma,predict_points,predictionInterval
from run_state import ledger,now,refresh,save


CANDIDATE=guard.FREEZE.with_name("predictions_candidate.json")


def freeze_deadline():
    state=json.loads((guard.WS/"STATE.json").read_text())
    return datetime.fromisoformat(state["started_utc"])+timedelta(hours=18)


def forecast_design():
    state=json.loads((guard.WS/"STATE.json").read_text())
    g1=state["gates"]["G1"]
    if not g1["verdict"] or "KILL" in g1["verdict"]:
        raise ValueError("G1 has not authorized a blind test")
    audit=json.loads((guard.REPO/g1["auditor"]).read_text())
    if audit.get("agree") is not True: raise ValueError("G1 agreement is required")
    atlas_path=guard.RUNS/"analysis/atlas/atlas.json"
    atlas=json.loads(atlas_path.read_text())
    reduced=g1["verdict"].removeprefix("AMENDED-")=="FAIL"
    eligible=[s for s in atlas["cells"] if s.get("blind_test_eligible") and (not reduced or s["classified"])]
    runs=sorted({r for s in eligible for r in s["run_ids"]})
    if not runs: raise ValueError("No eligible dev profile")
    return dict(dev_runs=runs,eligible_cells=[s["cell"] for s in eligible],reduced_g2=reduced,
        freeze_deadline_utc=freeze_deadline().isoformat(),
        atlas_sha256=guard.sha256_file(atlas_path),g1_evidence=g1["evidence"],
        g1_sha256=guard.sha256_file(guard.REPO/g1["evidence"]),g1_auditor=g1["auditor"],
        g1_auditor_sha256=guard.sha256_file(guard.REPO/g1["auditor"]),test_run_ids=state.get("test_run_ids",{}),
        replicates=1000 if any("bootstrap_1000" in str(z) for z in state["descoped"]) else 2000,
        entropy_available=not any("drop_entropy" in str(z) for z in state["descoped"]))


def build_payload(design=None):
    design=forecast_design() if design is None else design
    assert guard.sha256_file(guard.RUNS/"analysis/atlas/atlas.json")==design["atlas_sha256"]
    assert guard.sha256_file(guard.REPO/design["g1_evidence"])==design["g1_sha256"]
    assert guard.sha256_file(guard.REPO/design["g1_auditor"])==design["g1_auditor_sha256"]
    lambdas=None;inputs=[];entries=[];settings=[];bounds=[];live={};test_design={}
    reps=design["replicates"];entropy_available=design["entropy_available"]
    for run in design["dev_runs"]:
        m,groups,source=load_bank(run,"dev")
        assert m["purpose"] in ("atlas","atlas_extension")
        base=m["cell"]
        test_id=design["test_run_ids"].get(base,f"{base}_bank_test_v1")
        test_path=guard.WS/"manifests"/(test_id+".json")
        test_manifest=json.loads(test_path.read_text());test_sha=guard.sha256_file(test_path)
        assert test_sha in guard.LEDGER.read_text() and test_manifest["split"]=="test" and test_manifest["cell"]==base
        assert test_manifest["sampler_hash"]==m["sampler_hash"]
        test_design[base]=dict(run_id=resolved_run(test_id),logical_manifest=test_path.name,manifest_sha256=test_sha,membership_sha256=test_manifest["problem_ids_sha"],
             n=len(test_manifest["problem_ids"]),cluster_size=32 if base.startswith("D") else 1)
        if base.startswith("D"):
            test_design[base]["effective_rng_reservation_sha256"]=guard.sha256_file(
                guard.WS/"manifests/seed_domains"/(test_id+".json"))
        inputs.append(source)
        if "parent" in source:inputs.append(source["parent"])
        for src in m["calibration_inputs"] if not m["cell"].startswith("D") else [m["calibration"]]:
            inputs.append(src)
        for ev in (list(m["events"]) if m["cell"].startswith("D") else [None]):
            if m["cell"]+("."+ev if ev else "") not in design["eligible_cells"]:continue
            cell=cell_stats(m,groups,ev);label=cell["cell"]
            nt=test_design[base]["n"];nd=len(cell["ids"])
            devdraw=paired_draws(cell,reps,nd,85391); future=paired_draws(cell,reps,nt,18139)
            primary=predict_points(cell,nt,reps);entries.extend(primary)
            # Full fixed-grid forecasts are preserved without multiplicity-weighting the G2 triples.
            for multiplier in (2,4,8):
                budget=float(multiplier*cell["arrays"]["ell"].mean())
                for u in cell["units"]:
                    if u=="iid":continue
                    pred=float(policy_gamma(cell,u,budget))
                    ds=policy_gamma(cell,u,budget,devdraw);fs=policy_gamma(cell,u,budget,future)
                    settings.append(dict(cell=label,unit=u,budget_multiplier=multiplier,budget=budget,
                       oracle_checked=u.startswith("resume@") and base in ("L1","L2","L5"),
                       gamma_pred=pred,prediction_interval=predictionInterval(pred,ds,fs)))
            if m["cell"] not in ("L1","L3","L3b","D1"):continue
            d=depth_for_coupling(cell);live[label]=dict(coupling_depth=d,fixed_coupling_depth=4)
            if m["cell"]=="D1":
                if lambdas is None:
                    lambdas,src=choose_lambda();inputs.append(src)
                live[label]["lambda"]=lambdas[ev]["strength"]
            for mult in [2,4,8]:
                budget=float(mult*cell["arrays"]["ell"].mean())
                clusters=nt//test_design[base]["cluster_size"]
                conservative_mde=(NormalDist().inv_cdf(.975)+NormalDist().inv_cdf(.8))/np.sqrt(clusters)
                if cell["diff"]:
                    baseline=float(pass_at_budget(cell["arrays"]["p"].mean(),cell["arrays"]["ell"].mean(),budget))
                    base_draw=pass_at_budget(cell["arrays"]["p"][devdraw].mean(1),
                                             cell["arrays"]["ell"][devdraw].mean(1),budget)
                else:
                    baseline=float(pass_at_budget(cell["arrays"]["p"],cell["arrays"]["ell"],budget).mean())
                    base_draw=pass_at_budget(cell["arrays"]["p"],cell["arrays"]["ell"],budget)[devdraw].mean(1)
                precision=dict(independent_test_clusters=clusters,paired_success_difference_mde=float(conservative_mde),
                       approximate_gamma_mde=float(conservative_mde/baseline),
                       method="planning normal approximation at 80% power; conservative cluster SD bound 1 for a paired success difference in [-1,1], divided by dev iid success for the local gain scale")
                for q in sorted({d,4}):
                    point=float(covariance_ceiling(cell,q,budget))
                    draw=covariance_ceiling(cell,q,budget,devdraw)
                    arm=f"antithetic_d{q}" if ev else f"couple_d{q}"
                    bounds.append(dict(cell=label,arm=arm,family="early_coupling_lattice_or_antithetic",
                        width=2,depth=q,budget_multiplier=mult,budget=budget,gamma_bound=point,
                        bound_ci95=np.quantile(draw,[.025,.975]).tolist(),dev_bound_bootstrap=draw.tolist(),reference_only=False,
                        planned_precision=precision,trivial_gamma_ceiling=1/baseline,
                        improvement_over_trivial_ceiling=1/baseline-point,
                        improvement_ci95=np.quantile(1/base_draw-draw,[.025,.975]).tolist()))
                if ev:
                    lam=live[label]["lambda"]
                    b=float(smc_ceiling(cell,mult,lam,budget))
                    bs=smc_ceiling(cell,mult,lam,budget,devdraw)
                    bounds.append(dict(cell=label,arm=f"fk_{ev}_n{mult}",family="selection_smc_fk",width=mult,
                        strength=lam,budget_multiplier=mult,budget=budget,gamma_bound=b,
                        bound_ci95=np.quantile(bs,[.025,.975]).tolist(),dev_bound_bootstrap=bs.tolist(),reference_only=False,
                        planned_precision=precision,trivial_gamma_ceiling=1/baseline,
                        improvement_over_trivial_ceiling=1/baseline-b,
                        improvement_ci95=np.quantile(1/base_draw-bs,[.025,.975]).tolist()))
                    bounds.append(dict(cell=label,arm=f"importance_{ev}_n{mult}",family="terminal_importance_reference",
                        width=mult,budget_multiplier=mult,budget=budget,gamma_bound=1.,
                        source_method="weight the original independent fresh bank draws, charge every sample NFE",
                        explanation="Report the normalized weighted terminal event mass. Any-hit of this same cloud is ordinary independent coverage.",
                        reference_only=True,planned_precision=precision))
                if label=="L3":
                    bounds.append(dict(cell=label,arm="full_lattice",family="full_lattice_reference",width=mult,
                        budget_multiplier=mult,budget=budget,gamma_bound=None,reference_only=True,planned_precision=precision))
            if label=="L1" and entropy_available:
                min_score=guard.prereg()["minimums"]["L1_dev_problems"]
                fit_ids=cell["ids"][::4][:max(0,nd-min_score)]
                if not fit_ids:raise ValueError("Separate dev entropy fit receipt required at the L1 minimum")
                ev_ids=[p for p in cell["ids"] if p not in set(fit_ids)]
                ev_cell=cell_stats(m,{p:groups[p] for p in ev_ids},None)
                aug,knobs=entropy_approximation(ev_cell,groups,m,fit_ids);live[label]["entropy"]=knobs
                ef=paired_draws(aug,reps,nt,18139);ed=paired_draws(aug,reps,len(ev_ids),85391)
                for mult in [2,4,8]:
                    budget=float(mult*cell["arrays"]["ell"].mean());pred=float(policy_gamma(aug,"entropy2",budget))
                    ds=policy_gamma(aug,"entropy2",budget,ed)
                    array=aug["arrays"];unit=aug["units"].index("entropy2");base_count=test_manifest["B"]
                    # Future entropy evaluation has just one sibling per triggered
                    # base. Model the resulting finite-unit noise on dev-fitted laws.
                    fitted=array["S"][ef,unit]
                    sampled=np.random.default_rng(12653).binomial(base_count,fitted)/base_count
                    future_hit=pass_at_budget(sampled,array["C"][ef,unit],budget).mean(1)
                    future_iid=pass_at_budget(array["S"][ef,0],array["C"][ef,0],budget).mean(1)
                    fs=future_hit/future_iid
                    z=NormalDist().inv_cdf(.975)+NormalDist().inv_cdf(.8)
                    entries.append(dict(cell=label,family="entropy_branch_fixed_t_approximation",unit="entropy2",point_family=True,
                        budget_multiplier=mult,budget=budget,gamma_pred=pred,dev_ci95=np.quantile(ds,[.025,.975]).tolist(),
                        prediction_interval=predictionInterval(pred,ds,fs),min_detectable_gamma_difference=float(z*np.std(fs,ddof=1)),
                        n_test=nt,replicates=reps,oracle_checked=False,
                        interval_model="held-out dev cluster draw; conditional Bernoulli noise for the registered number of base units; conditional costs fixed at the dev fixed-position mixture. Trigger-specific cost and outcome dependence is tested on the live arm."))
    distinct={}
    for src in inputs:
        r=src["run_id"]
        seal,job,_=guard.require_sealed(r)
        if seal["rows_sha256"]!=src["rows_sha256"]: raise ValueError("Source seal mismatch")
        mp=Path(job["cmd"][job["cmd"].index("--manifest")+1])
        mm=json.loads(mp.read_text())
        if mm["split"]!="dev": raise ValueError("Non-dev prediction input")
        distinct[r]=dict(run_id=r,split="dev",rows_sha256=seal["rows_sha256"],manifest_sha256=guard.sha256_file(mp))
        seed_path=guard.WS/"manifests/seed_domains"/(mp.stem+".json")
        if seed_path.exists():distinct[r]["effective_rng_reservation_sha256"]=guard.sha256_file(seed_path)
    payload=dict(created_utc=now(),prereg_sha256=guard.sha256_file(guard.WS/"PREREG_GATES.json"),
        splits_sha256=guard.sha256_file(guard.WS/"splits.json"),inputs=list(distinct.values()),
        source_sha256={f:guard.sha256_file(guard.WS/"src"/f) for f in
                       ["freeze.py","profiles.py","replay.py","bounds.py","live_manifests.py",
                        "validation.py","live_analysis.py","allocator.py","gates.py"]},
        forecast_design=design,live_design=live,test_design=test_design,point_predictions=entries,all_fixed_settings=settings,bounds=bounds,
        inference=dict(bootstrap_replicates=reps,score_unit="one triple per cell, point family and budget",
              selection="nontrivial if either absolute gain displacement is at least the registered threshold",
              per_cell_superiority="For each cell, maximize the bootstrap-standardized gain across all estimable deployable positive-depth settings and budgets, jointly resampling registered clusters. Compare the observed maximum against the centered maximum distribution and apply Holm across cells. Also retain individual gains, oracle-checked math coverage, zero-depth controls and terminal reweighting.",
              interval="independent future-minus-dev cluster bootstrap, at test and dev cohort sizes",
              gate_bounds="Record every raw frozen bound exceedance. Compare independent test gain minus dev envelope with a two-sided 95% bootstrap CI. Separately audit same-test-kernel unit gaps. A positive lower limit in either comparison is referred for independent audit before applying the gate.",
              costs="fixed absolute dev budgets; generated tokens or image-NFE with shared and discarded costs charged"))
    return payload


def candidate():
    if CANDIDATE.exists() or guard.FREEZE.exists(): raise FileExistsError("An existing forecast must be preserved")
    payload=build_payload()
    CANDIDATE.parent.mkdir(parents=True,exist_ok=True)
    with CANDIDATE.open("x") as f:json.dump(payload,f,indent=2,allow_nan=False);f.write("\n")
    print(guard.sha256_file(CANDIDATE))


def publish():
    sha=guard.sha256_file(CANDIDATE)
    audit=json.loads((guard.RUNS/"reviews/auditor/FREEZE.json").read_text())
    if audit.get("agree") is not True or audit.get("candidate_sha256")!=sha:
        raise ValueError("No R1 agreement for these exact candidate bytes")
    if guard.FREEZE.exists(): raise FileExistsError(guard.FREEZE)
    for job_path in (guard.RUNS/"runs").glob("*/job.json"):
        job=json.loads(job_path.read_text());cmd=job["cmd"]
        if "--manifest" in cmd:
            m=json.loads(Path(cmd[cmd.index("--manifest")+1]).read_text())
            if m["split"]=="test":raise ValueError(f"Test acquisition already exists before freeze: {job_path}")
    for name,digest in json.loads(CANDIDATE.read_text())["source_sha256"].items():
        source=guard.WS/"src"/name
        if guard.sha256_file(source)!=digest:raise ValueError("Forecast code changed between candidate and audited freeze")
        dest=guard.RUNS/"archives/code"/digest/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.exists():dest.open("xb").write(source.read_bytes())
        assert guard.sha256_file(dest)==digest
    if datetime.now(timezone.utc)>freeze_deadline():
        raise RuntimeError("The H18 publication deadline has elapsed; preserve the draft and record the missed time box")
    with guard.FREEZE.open("xb") as f: f.write(CANDIDATE.read_bytes())
    assert guard.sha256_file(guard.FREEZE)==sha
    ledger("FREEZE · FROZEN",[f"{guard.FREEZE.relative_to(guard.REPO)} sha256 {sha}",
           "R1 independently verified dev-only ancestry, frozen parameters, bounds, intervals and planned test sizes.",
           "Test generation is now authorized for the registered cells and arms."])
    guard.require_prediction_freeze()
    state=refresh();state.update(phase=4,next_action="Queue the first frozen P0 blind test bank through launch_bank.py.")
    save(guard.WS/"STATE.json",state)
    print(sha)


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("stage",choices=["candidate","publish"])
    if parser.parse_args().stage=="candidate":candidate()
    else:publish()
