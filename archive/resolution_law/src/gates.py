"""Frozen gate decisions. Invalid inputs and incomplete evidence never yield a pass."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import numpy as np

from bank_common import guard,resolved_run
from profiles import diagnostic_slice,extract,summarize,write_profile
from run_state import now,save

OUT=guard.RUNS/"analysis"


def receipt(gate,inputs,checks,verdict):
    return dict(gate=gate,prereg_sha256=guard.sha256_file(guard.WS/"PREREG_GATES.json"),
                inputs=inputs,checks=checks,verdict=verdict,computed_utc=now())


def original_record(path,value):
    if path.exists():
        old=json.loads(path.read_text())
        unchanged=lambda o:{k:v for k,v in o.items() if k!="computed_utc"}
        if unchanged(old)!=unchanged(value):
            raise ValueError("Registered gate receipt differs on reproduction; preserve and investigate")
    else:
        save(path,value)


def compare(checks,name,value,threshold,op,cell=None):
    result=False if value is None else {"ge":lambda:value>=threshold,"le":lambda:value<=threshold,"eq":lambda:value==threshold}[op]()
    checks.append(dict(name=name,cell=cell,value=value,threshold=threshold,comparison=op,**{"pass":bool(result)}))
    return bool(result)


def g0():
    limits=guard.prereg()["G0"]
    checks=[];inputs=[]
    def rows(run):
        r=guard.load_sealed_rows(run)
        inputs.append(dict(run_id=run,rows_sha256=guard.require_sealed(run)[0]["rows_sha256"]))
        return r
    def test(key,value,op,cell=None):
        return compare(checks,key,value,limits[key],op,cell)
    trees=rows("CPU_exact_trees_v1")
    max_error=max(abs(float(Fraction(v))) for r in trees for v in r["errors"].values())
    theor=[test("theory_numerics_max_abs_err",max_error,"le"),
           test("theory_random_instances_min",len({r["seed"] for r in trees}),"ge"),
           test("estimator_unbiasedness_abs_z_max",abs(sum(r["u_error"] for r in trees))/
                sum(r["u_variance"] for r in trees)**.5,"le"),
           test("coupling_bound_violations_allowed",sum(r["bound_violation"] for r in trees),"le")]
    gold=rows("CPU_golden_grader_v1")
    assert len({r["grader_hash"] for r in gold})==1
    pipeline=[test("grader_golden_fixture_pass_fraction",sum(r["expected"]==r["observed"] for r in gold)/len(gold),"eq")]
    from archive_analysis import thought
    thought()
    archive=json.loads((OUT/"archives/thought_anchors.json").read_text())
    inputs.append(dict(run_id=archive["run_id"],rows_sha256=archive["rows_sha256"]))
    good_archive=test("archive_two_sided_consistency_min_fraction_of_bins",archive["consistency_fraction"],"ge")
    early=all(r["within_display_precision"] for bymodel in archive["receipt_check"].values() for r in bymodel.values())
    compare(checks,"prior_receipt_reproduced_within_display_precision",early,True,"eq")
    off_diagonal=0;throughput=[0.,0.]
    for name in ["L1","L3","D1"]:
        diagnostic_slice(f"G0_{name}_dev_v1")
        for cell,source,manifest in extract(f"G0_{name}_dev_v1","dev"):
            assert manifest["purpose"]=="gate_smoke"
            if source not in inputs: inputs.append(source)
            s=summarize(cell,source);v=s["checks"];label=s["cell"]
            save(OUT/f"smoke/{label}_dev.json",s)
            off_diagonal+=int(s["A_ci"] is not None and (s["A_ci"][0]>0 or s["A_ci"][1]<0))
            if cell["diff"]:
                pipeline.append(test("diffusion_depth0_rate_must_match_iid_within_95ci",v["depth_zero_agrees"],"eq",label))
            else:
                pipeline.extend([test("llm_prefix_token_exactness_fraction",v["prefix_exact"]/v["prefix_total"],"eq",label),
                                 test("llm_remaining_cap_rule_fraction",v["cap_good"]/v["prefix_total"],"eq",label),
                                 test("sibling_duplicate_rate_max_excess_over_iid",v["duplicate_excess"],"le",label)])
                assert manifest["grader_sha"]==gold[0]["grader_hash"]
                if manifest["model"]=="QM15":
                    throughput[0]+=v["tokens_or_nfe"]
                    throughput[1]+=v["engine_decode_s"]
    pipeline.append(test("llm_min_aggregate_decode_tok_per_s_qmath",throughput[0]/throughput[1],"ge"))
    signal=test("regime_signal_min_smoke_cells_with_A_ci_excluding_0",off_diagonal,"ge")
    if all(theor) and all(pipeline) and early:
        if good_archive:
            verdict="PASS" if signal else "PIVOT_C"
        elif signal:
            verdict="DEGRADE_ARCHIVE"
        else:
            verdict=None
    else:
        verdict=None
    out=receipt("G0",inputs,checks,verdict)
    if verdict is None:
        out["pending_reason"]="Original criteria failed. Diagnose before applying a registered branch. No gate verdict assigned."
    original_record(OUT/("gates/G0.json" if verdict else "gates/G0_unadjudicated.json"),out)
    print(json.dumps(dict(gate="G0",verdict=verdict,unsatisfied=[(r["name"],r["cell"]) for r in checks if not r["pass"]])))
    return verdict


def g0_amendment_candidate():
    """Preserve the literal miss. Different controls require an explicitly amended label."""
    from duplicate_diagnostic import summarize as collision_diagnostic
    original=OUT/"gates/G0_unadjudicated.json"
    raw=json.loads(original.read_text())
    assert raw["verdict"] is None and guard.sha256_file(original) in guard.LEDGER.read_text()
    devlog=(guard.WS/"DEVIATIONS.md").read_text()
    if "## D01 " not in devlog:raise ValueError("Missing explicit post-data amendment proposal")
    rule="sibling_duplicate_rate_max_excess_over_iid";limits=guard.prereg()["G0"]
    failures=[r for r in raw["checks"] if not r["pass"]]
    if not failures or any(r["name"]!=rule for r in failures):
        raise ValueError("This narrow amendment cannot resolve another failed check")
    ds=[]
    for cell in ["L1","L3"]:
        result=collision_diagnostic(f"G0_{cell}_dev_v1")
        registered=next(c for c in raw["checks"] if c["name"]==rule and c["cell"]==cell)
        assert abs(result["registered_excess"]-registered["value"])<1e-12
        compare(ds,"upper_95ci_sibling_excess_over_independent_original_suffix",
                result["conditional_excess_ci95"][1],limits[rule],"le",cell)
    if not all(r["pass"] for r in ds):
        raise ValueError("The proposed same-prefix independence guard also failed")
    # This candidate is defined only in the realized original case above: every
    # non-duplicate check, including the signal and archive checks, passed.
    proposed=receipt("G0",raw["inputs"],raw["checks"]+ds,"AMENDED-PASS")
    proposed.update(amendments=["D01"],original_verdict=None,original_criteria_met=False,
                 original_evidence=str(original.relative_to(guard.REPO)),original_sha256=guard.sha256_file(original),
                 original_failed_checks=failures,amended_checks=ds,
                 interpretation="The registered unconditional comparisons failed. D01 promotes a same-prefix mechanism diagnostic to the G0 independence check after observing those misses. Its upper confidence limit is compared with the original numerical tolerance.")
    original_record(OUT/"gates/G0_candidate_amended.json",proposed)
    return proposed["verdict"]


def g1():
    from atlas import merge,plot
    from baseline_controls import calculate as independent_controls
    from extend_atlas import completed,PLAN
    limits=guard.prereg()["G1"]
    directory=OUT/"atlas"
    state=json.loads((guard.WS/"STATE.json").read_text())
    roster=state["planned_dev_banks"]
    waivers=state.get("waived_dev_banks",{})
    assert all(w["ledger_marker"] in guard.LEDGER.read_text() for w in waivers.values())
    missing=[logical for logical in roster if logical not in waivers and
             not (guard.run_dir(resolved_run(logical))/"SEALED").is_file()]
    if missing:
        save(OUT/"gates/G1_waiting_primary.json",dict(missing=missing,waivers=waivers,
             status="Primary dev acquisitions remain; the precision extension is not yet indicated."))
        return None
    usage=completed()
    if PLAN.exists() and usage is None:
        print(json.dumps(dict(gate="G1",verdict=None,reason="frozen extension acquisition in progress")))
        return None
    latest={}
    for p in sorted(directory.glob("*_dev.json")):
        s=json.loads(p.read_text());base=s["cell"].split(".")[0];latest[base]=s["run_ids"][0]
    for e in usage or []:
        job=json.loads((guard.run_dir(e["run_id"])/"job.json").read_text())
        m=json.loads(Path(job["cmd"][job["cmd"].index("--manifest")+1]).read_text())
        latest[m["cell"]]=e["run_id"]
    for base,run in sorted(latest.items()):
        for cell,source,m in extract(run,"dev"):
            assert m["purpose"] in ("atlas","atlas_extension")
            write_profile(cell,source,m)
        independent_controls(run,"dev")
    atlas=merge();plot(atlas)
    from paired_atlas import calculate as paired_conditions
    paired_conditions()
    eligible=[c for c in atlas["cells"] if c["causal_gate_eligible"]]
    measured=len(eligible);classified=sum(c["classified"] for c in eligible)
    sides={c["regime"] for c in eligible}
    checks=[]
    size=compare(checks,"min_cells_measured",measured,limits["min_cells_measured"],"ge")
    precision=compare(checks,"min_cells_classified",classified,limits["min_cells_classified"],"ge")
    both=compare(checks,"both_off_diagonal_sides",{"below","above"}<=sides,True,"eq")
    verdict=("PASS" if both else "PARTIAL") if size and precision else None
    if usage is not None and verdict is None:
        verdict="FAIL" if classified>=4 else "KILL_ATLAS"
    live=[c for c in atlas["cells"] if c["split"]=="dev"]
    actual=set(latest);required={s.split("_bank_dev")[0] for s in roster if s not in waivers}
    if not required<=actual:raise ValueError("A sealed scheduled primary bank has no analyzed profile")
    inputs={r["run_id"]:r for c in live for r in c["inputs"]}
    value=receipt("G1",list(inputs.values()),checks,verdict)
    value.update(extension_usage=usage,atlas_sha256=guard.sha256_file(directory/"atlas.json"),
                 primary_roster=roster,waived_primary=waivers,completed_live_cells=[s["cell"] for s in live],
                 causal_cells=[s["cell"] for s in eligible])
    if verdict is None:
        value["pending_reason"]="Apply the registered extension and section 7 branch before a final decision."
    if verdict:
        original_record(OUT/"gates/G1.json",value)
    elif not PLAN.exists():
        save(OUT/"gates/G1_pending_extension.json",value)
    print(json.dumps(dict(gate="G1",verdict=verdict,classified=classified,measured=measured)))
    return verdict


def g2():
    from scipy.stats import spearmanr
    from validation import calculate
    guard.require_prediction_freeze()
    data=calculate();limits=guard.prereg()["G2"];checks=[]
    threshold,other=map(float,re.findall(r">= ([0-9.]+)",guard.prereg()["definitions"]["nontrivial_pair"]))
    assert threshold==other
    point=data["points"];test=[r for r in point if max(abs(r["gamma_pred"]-1),abs(r["gamma_real"]-1))>=threshold]
    sign=float(np.mean([np.sign(r["gamma_pred"]-1)==np.sign(r["gamma_real"]-1) for r in test])) if test else None
    xx=[r["gamma_pred"] for r in test];yy=[r["gamma_real"] for r in test]
    corr=float(spearmanr(xx,yy).statistic) if min(len(set(xx)),len(set(yy)))>1 else None
    coverage=sum(r["covered"] for r in point)/len(point)
    violations=[(r["cell"],r["arm"],r["budget_multiplier"]) for r in data["bounds"] if r.get("bound_violation_candidate")]
    coverage_cells=len(data["cells"])
    ct=compare(checks,"min_cells",coverage_cells,limits["min_cells"],"ge")
    nt=compare(checks,"min_nontrivial_pairs",len(test),limits["min_nontrivial_pairs"],"ge")
    a=compare(checks,"sign_agreement_min",sign,limits["sign_agreement_min"],"ge")
    b=compare(checks,"spearman_min",corr,limits["spearman_min"],"ge")
    c=compare(checks,"prediction_interval_coverage_min",coverage,limits["prediction_interval_coverage_min"],"ge")
    d=compare(checks,"bound_violations_allowed_after_audit",len(violations),limits["bound_violations_allowed_after_audit"],"le")
    partial=sign is not None and sign>=limits["partial_sign_agreement_min"] and corr is not None and corr>=limits["partial_spearman_min"]
    verdict="PASS" if all((ct,nt,a,b,c,d)) else "PARTIAL" if ct and nt and partial and d else "FAIL"
    out=receipt("G2",data["inputs"],checks,verdict)
    predicted=np.array([r["gamma_pred"] for r in point])
    low=np.array([r["prediction_interval"][0] for r in point]);high=np.array([r["prediction_interval"][1] for r in point])
    iterations=np.array([r["joint_test_bootstrap"] for r in point]).T
    sampled={"sign":[],"spearman":[],"coverage":[],"nontrivial_count":[]}
    for values in iterations:
        keep=np.maximum(np.abs(values-1),np.abs(predicted-1))>=threshold
        sampled["nontrivial_count"].append(int(keep.sum()))
        sampled["coverage"].append(float(np.mean((low<=values)&(values<=high))))
        if keep.any():sampled["sign"].append(float(np.mean(np.sign(values[keep]-1)==np.sign(predicted[keep]-1))))
        if len(set(values[keep]))>1 and len(set(predicted[keep]))>1:
            sampled["spearman"].append(float(spearmanr(predicted[keep],values[keep]).statistic))
    uncertainty={key:dict(ci95=np.quantile(v,[.025,.975]).tolist() if len(v)==len(iterations) else None,
                         defined=len(v),replicates=len(iterations)) for key,v in sampled.items()}
    out.update(prediction_sha256=data["prediction_sha256"],unidentified_rho=corr is None,
               bound_audit_candidates=violations,uncertainty=uncertainty,
               bootstrap="held-out shared problem IDs resampled within common cell-membership strata; forecasts fixed, nontrivial set re-evaluated",
               nontrivial_keys=[[r["cell"],r["family"],r["budget_multiplier"]] for r in test])
    save(OUT/"gates/G2.json",out);return verdict


def g3():
    from allocator import evaluate
    guard.require_prediction_freeze()
    data=evaluate();rows=data["cells"];limits=guard.prereg()["G3"]
    infeasible=[(r["cell"],r["multiplier"]) for r in rows if r["status"]=="infeasible"]
    checks=[]
    # Infeasible coordinates fail the registered universal guarantee. Do not
    # substitute a fictitious numerical performance for an unexecutable policy.
    valid_lcbs=[r["gamma_ci95"][0] for r in rows if r["gamma_ci95"] is not None]
    noninf=not infeasible and bool(valid_lcbs) and min(valid_lcbs)>=limits["noninferiority_gamma_lcb_min_every_cell"]
    checks.append(dict(name="noninferiority_gamma_lcb_min_every_cell",value=min(valid_lcbs) if valid_lcbs else None,
                  threshold=limits["noninferiority_gamma_lcb_min_every_cell"],infeasible=infeasible,**{"pass":noninf}))
    opp=[r for r in rows if r["oracle"]["gamma"]>=1.10]
    caps=[r["capture"] for r in opp if r["capture"] is not None]
    captured=len(caps)==len(opp) and all(c>=limits["capture_min_on_cells_with_best_gamma_ge_1_10"] for c in caps)
    checks.append(dict(name="capture_min_on_cells_with_best_gamma_ge_1_10",value=min(caps) if caps else None,
                       opportunities=len(opp),threshold=limits["capture_min_on_cells_with_best_gamma_ge_1_10"],**{"pass":captured}))
    comparisons={}
    for name in sorted({k for r in rows for k in r["fixed"]}):
        shared=[r for r in rows if name in r["fixed"]]
        if any(r["gamma"] is None for r in shared): result=dict(status="infeasible",positive=False)
        elif any(r["gamma"]==0 for r in shared): result=dict(status="allocator_zero_success",positive=False)
        elif any(r["fixed"][name]["gamma"]==0 for r in shared):result=dict(status="reference_zero_success",positive=True)
        else:
            delta=float(np.mean([np.log(r["gamma"])-np.log(r["fixed"][name]["gamma"]) for r in shared]))
            result=dict(status="finite",mean_paired_log_gain=delta,positive=delta>0)
        uncertainty=data["paired_log_dominance_uncertainty"][name]
        comparisons[name]=dict(coordinates=len(shared),ci95=uncertainty["ci95"],uncertainty_status=uncertainty["status"],**result)
    dominates=all(r["positive"] for r in comparisons.values())
    compare(checks,"must_beat_every_fixed_family_on_mean_log_gamma",dominates,limits["must_beat_every_fixed_family_on_mean_log_gamma"],"eq")
    compare(checks,"pilot_cost_charged",data["pilot_cost_charged"],limits["pilot_cost_charged"],"eq")
    verdict="FAIL" if not noninf else "PASS" if captured and dominates else "PARTIAL"
    sources={r["source"]["run_id"]:r["source"] for r in rows}
    out=receipt("G3",list(sources.values()),checks,verdict)
    out.update(choices_sha256=data["choices_sha256"],prediction_sha256=data["prediction_sha256"],dominance=comparisons)
    save(OUT/"gates/G3.json",out);return verdict


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("gate",choices=["G0","G1","G2","G3"])
    p.add_argument("--amendment-candidate",action="store_true")
    args=p.parse_args();label=args.gate
    if args.amendment_candidate and label!="G0":p.error("The D01 proposal is specific to G0")
    fn=g0_amendment_candidate if args.amendment_candidate else {"G0":g0,"G1":g1,"G2":g2,"G3":g3}[label]
    print(json.dumps(dict(gate=label,verdict=fn())))
