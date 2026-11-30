"""One blind comparison per frozen triple, with the complete live-arm inventory."""
import json
from pathlib import Path
import numpy as np

from bank_common import guard,resolved_run
from bounds import covariance_ceiling,smc_ceiling
from live_analysis import (attach_unit,covariance_unit_upper,diffusion_units,groups_for_run,lane_marginals,
                           llm_units,terminal_reference)
from profiles import cell_stats,ci,load_bank,write_profile
from replay import joint_test_draws,paired_draws,pass_at_budget,policy_gamma
from run_state import now,save


def p_above_iid(g,draws):
    return float((1+np.count_nonzero(draws-g>=g-1))/(len(draws)+1))


def holm(rows):
    order=sorted(range(len(rows)),key=lambda j:rows[j]["p_one_sided"])
    previous=0.
    for i,j in enumerate(order):
        r=rows[j]
        previous=max(previous,min(1.,(len(rows)-i)*r["p_one_sided"]))
        r["holm_p"]=previous;r["beats_iid_holm"]=previous<=.05 and r["gamma_ci95"][0]>1


def cell_superiority(cell,tests):
    """One predeclared cell test for the maximum over eligible positive-depth actions."""
    names=[];scores=[];centered=[];unidentified=[]
    for (unit,mult),(point,draw) in sorted(tests.items()):
        if unit.endswith("@0"):continue
        sd=float(np.std(draw,ddof=1))
        if sd<=0 or not np.isfinite(sd):
            unidentified.append([unit,mult]);continue
        names.append([unit,mult]);scores.append((point-1)/sd);centered.append((draw-point)/sd)
    if not names:
        return dict(cell=cell,estimable=0,zero_standard_error=unidentified,p_one_sided=1.,maximizer=None)
    null=np.max(centered,axis=0);j=int(np.argmax(scores));actual=scores[j]
    probability=float((1+np.count_nonzero(null>=actual))/(1+len(null)))
    return dict(cell=cell,estimable=len(names),zero_standard_error=unidentified,p_one_sided=probability,
                max_statistic=float(actual),maximizer=names[j],gamma_at_maximizer=float(tests[tuple(names[j])][0]),
                within_cell_adjustment="maximum standardized centered paired-cluster bootstrap statistic",
                zero_depth_controls="Reported in all_fixed_settings; zero depth has no intermediate shared state.")


def calculate():
    from baseline_controls import calculate as independent_controls
    sha=guard.require_prediction_freeze()
    frozen=json.loads(guard.FREEZE.read_text())
    reps=frozen["inference"]["bootstrap_replicates"]
    joint=joint_test_draws(frozen["test_design"],reps)
    point=[];bounds=[];fixed_settings=[];omnibus=[];source_by_id={};handled=set()
    for base in sorted({e["cell"].split(".")[0] for e in frozen["point_predictions"]}):
        guard.require_prediction_freeze()
        design=frozen["test_design"][base]
        m,groups,source=load_bank(design["run_id"],"test")
        assert source["manifest_sha256"]==design["manifest_sha256"] and m["problem_ids_sha"]==design["membership_sha256"]
        independent_controls(design["run_id"],"test",(m,groups,source))
        source_by_id[source["run_id"]]=source
        live_cache={}
        def live(run):
            if run not in live_cache:live_cache[run]=groups_for_run(run,"test")
            lm,by,src=live_cache[run];source_by_id[run]=src
            assert lm["sampler_hash"]==m["sampler_hash"] and lm["freeze_sha256"]==sha
            return lm,by
        for label in sorted({e["cell"] for e in frozen["point_predictions"] if e["cell"].split(".")[0]==base}):
            event=label.split(".")[1] if "." in label else None
            cell=cell_stats(m,groups,event)
            write_profile(cell,source,m)
            ids=cell["ids"];bs=paired_draws(cell,reps,len(ids),95173)
            tested={}
            for e in [r for r in frozen["point_predictions"] if r["cell"]==label]:
                unit=e["unit"];actual=cell
                if unit=="entropy2":
                    run="L1_entropy_live_test_v1";lm,by=live(run)
                    s,c,_=llm_units(lm,by,ids,lm["lanes"])
                    actual=attach_unit(cell,unit,s,c);handled.add((resolved_run(run),"entropy"))
                g=float(policy_gamma(actual,unit,e["budget"]));dist=policy_gamma(actual,unit,e["budget"],bs)
                if not e["oracle_checked"]:
                    tested[(unit,e["budget_multiplier"])]=(g,dist)
                pi=e["prediction_interval"]
                point.append(dict(**e,gamma_real=g,gamma_ci95=ci(dist),p_one_sided=p_above_iid(g,dist),
                                  joint_test_bootstrap=policy_gamma(actual,unit,e["budget"],joint[base]).tolist(),
                                  covered=pi[0]<=g<=pi[1],denominator="matched frozen-sampler iid"))
            for e in [r for r in frozen["all_fixed_settings"] if r["cell"]==label]:
                g=float(policy_gamma(cell,e["unit"],e["budget"]))
                draw=policy_gamma(cell,e["unit"],e["budget"],bs)
                if not e["oracle_checked"]:
                    tested[(e["unit"],e["budget_multiplier"])]=(g,draw)
                fixed_settings.append(dict(**e,gamma_real=g,gamma_ci95=ci(draw),p_one_sided=p_above_iid(g,draw),
                                      covered=e["prediction_interval"][0]<=g<=e["prediction_interval"][1]))
            for e in [r for r in frozen["bounds"] if r["cell"]==label]:
                arm=e["arm"];width=e["width"];budget=e["budget"];meta={}
                if arm.startswith("importance"):
                    lam=frozen["live_design"][label]["lambda"]
                    s,c,weighted,raw=terminal_reference(groups,ids,event,m["events"][event],lam,width)
                    meta=dict(weighted_terminal_event=float(weighted.mean()),weighted_terminal_ci95=ci(weighted[bs].mean(1)),
                              unweighted_terminal_event=float(raw.mean()),paired_any_hit_weighting_effect=0,
                              source=source["run_id"],charged_nfe_per_cloud=float(np.mean(c)))
                elif event:
                    run="D1_live_test_v1";lm,by=live(run)
                    s,c,meta=diffusion_units(lm,by,ids,arm,event);handled.add((resolved_run(run),arm))
                else:
                    run=f"{base}_{arm}_live_test_v1";lm,by=live(run)
                    s,c,meta=llm_units(lm,by,ids,width);handled.add((resolved_run(run),lm["arm"]))
                measured=attach_unit(cell,arm,s,c)
                g=float(policy_gamma(measured,arm,budget));draw=policy_gamma(measured,arm,budget,bs)
                if not arm.startswith("importance"):
                    tested[(arm,e["budget_multiplier"])]=(g,draw)
                if e["family"] in ("early_coupling_lattice_or_antithetic","full_lattice_reference"):
                    meta["marginal_checks"]=lane_marginals(by,cell,width,arm,event,bs)
                info=dict(**{k:v for k,v in e.items() if k!="dev_bound_bootstrap"},gamma_real=g,gamma_ci95=ci(draw),
                          p_one_sided=p_above_iid(g,draw),details=meta)
                if not e["reference_only"]:
                    if e["family"]=="early_coupling_lattice_or_antithetic":
                        test_bound=float(covariance_ceiling(cell,e["depth"],budget))
                        gap=s-covariance_unit_upper(cell,e["depth"])
                        # An unbiased raw two-lane success contrast avoids per-problem clipping.
                        gap_point=float(gap.mean());gap_ci=ci(gap[bs].mean(1));scale="pair success probability"
                    else:
                        test_bound=float(smc_ceiling(cell,width,e["strength"],budget))
                        ub=smc_ceiling(cell,width,e["strength"],budget,bs)
                        gap_point=g-test_bound;gap_ci=ci(draw-ub);scale="matched-cost gain"
                    frozen_gap_ci=ci(draw-np.asarray(e["dev_bound_bootstrap"]))
                    info.update(test_gamma_bound=test_bound,bound_gap=gap_point,bound_gap_ci95=gap_ci,
                                bound_gap_scale=scale,raw_frozen_exceedance=g>e["gamma_bound"],
                                frozen_gain_gap=g-e["gamma_bound"],frozen_gain_gap_ci95=frozen_gap_ci,
                                frozen_violation_candidate=frozen_gap_ci[0]>0,same_kernel_violation_candidate=gap_ci[0]>0,
                                bound_violation_candidate=frozen_gap_ci[0]>0 or gap_ci[0]>0)
                bounds.append(info)
            omnibus.append(cell_superiority(label,tested))
    holm(point+[r for r in bounds if not r["reference_only"]])
    prior=0.
    for j,r in enumerate(sorted(omnibus,key=lambda q:q["p_one_sided"])):
        prior=max(prior,min(1.,(len(omnibus)-j)*r["p_one_sided"]))
        r.update(holm_across_cells=prior,any_detected_improvement=prior<=.05)
    # The full test arm index must reconcile, including references and bought pilots.
    indexed=set()
    for path in (guard.RUNS/"runs").glob("*/SEALED"):
        job=json.loads((path.parent/"job.json").read_text());cmd=job["cmd"]
        if "--manifest" not in cmd:continue
        manifest=json.loads(Path(cmd[cmd.index("--manifest")+1]).read_text())
        if manifest.get("split")=="test" and manifest.get("purpose")=="live":
            names=([c["id"] for c in manifest["configurations"]] if manifest["cell"]=="D1" else [manifest["arm"]])
            indexed.update((path.parent.name,k) for k in names)
    if indexed!=handled:raise ValueError(f"Test live index differs from analyzed arms: {sorted(indexed^handled)}")
    out=dict(created_utc=now(),prediction_sha256=sha,cells=sorted({r["cell"] for r in point}),points=point,
             bounds=bounds,all_fixed_settings=fixed_settings,per_cell_superiority=omnibus,
             inputs=list(source_by_id.values()),live_inventory=[list(x) for x in sorted(indexed)],
             multiplicity="Primary individual contrasts use Holm, with oracle-checked math coverage labeled. The deployable positive-depth any-improvement control uses a within-cell maximum over distinct settings and a Holm correction across cell tests.")
    save(guard.RUNS/"analysis/validation/validation.json",out)
    return out


if __name__=="__main__":
    calculate()
