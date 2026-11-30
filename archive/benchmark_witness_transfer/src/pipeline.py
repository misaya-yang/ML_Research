"""One-way analysis of registered discovery, confirmation and census panels."""
import argparse
import hashlib
import os
from pathlib import Path

import numpy as np
from statistics_core import evaluate_suite, fit_suite, pair_design
from study import ANALYSIS, DESIGN, LEDGER, RAW, REPO, RUN, design, gated, load_role, protocol, read, relative, sha, write


def native(obj):
    if isinstance(obj,np.ndarray):return obj.tolist()
    if isinstance(obj,np.generic):return obj.item()
    if isinstance(obj,dict):return {k:native(v) for k,v in obj.items()}
    if isinstance(obj,(list,tuple)):return [native(x) for x in obj]
    return obj


def sealed_files(paths):
    return {relative(p):sha(p) for p in paths}


def check_code():
    lock=DESIGN/"CODE_LOCK.json"
    if sha(lock) not in LEDGER.read_text():raise ValueError("Unregistered computation code")
    for name,digest in read(lock)["files"].items():
        if sha(REPO/name)!=digest:raise ValueError(f"Code changed after freeze: {name}")


def identifiers(suite,tasks):
    rows=read(DESIGN/"items.json")["suites"][suite]
    return {t:{r:[e["item_id"] for e in rows[t][r]] for r in ("probe","A","B","H","R")} for t in tasks}


def record(name,obj):
    write(ANALYSIS/(name+".json"),native(obj),immutable=True)


def save_fit(path,fit):
    if path.exists():raise FileExistsError(path)
    tmp=path.with_name(path.name+".pending")
    with tmp.open("xb") as f:
        np.savez_compressed(f,**{k:np.asarray(v) for k,v in fit.items()})
        f.flush();os.fsync(f.fileno())
    os.link(tmp,path);tmp.unlink()


def get_fit(suite):
    path=ANALYSIS/(suite+".weights.npz")
    lock=DESIGN/"WITNESS_LOCK.json"
    if sha(lock) not in LEDGER.read_text() or read(lock)["files"][relative(path)]!=sha(path):
        raise ValueError("The requested fitted witnesses do not match the ledger")
    with np.load(path,allow_pickle=False) as f:
        return {k:(float(f[k]) if f[k].ndim==0 else f[k]) for k in f.files}


def g0(m,p):
    from controls import run_controls
    check_code()
    controls=run_controls()
    evidence = [DESIGN/"INPUT_LOCK.json", DESIGN/"CODE_LOCK.json"]
    source = p["source"]
    checks = {
        "synthetic": bool(controls["passed"]),
        "design_qualified": m["design_qualified"] and not m["design_issues"],
        "score_source": m["sources"]["score"]["sha256"] == source["score_zip_sha256"],
        "prompt_source": m["sources"]["prompt"]["sha256"] == source["prompt_zip_sha256"],
        "metadata_source": m["sources"]["mmlu_metadata"]["sha256"] == source["mmlu_metadata"]["test_parquet_sha256"],
        "roster_size": len(m["models"]) >= source["names"]["min_models"],
        "name_groups": len(set(m["groups"])) >= source["names"]["min_name_groups"],
    }
    for suite, desc in m["suites"].items():
        lost = sum(desc["discarded_content_rows"].values())
        checks[suite + "_content_loss"] = (
            desc["accepted_content_rows"] + lost == desc["total_rows"]
            and lost / desc["total_rows"] <= source["allowable_content_loss_fraction_per_suite"]
        )
    if not m["design_qualified"] or (RAW/"INTEGRITY_FAILURE.json").exists():
        failure = RAW/"INTEGRITY_FAILURE.json"
        if failure.exists():
            evidence.append(failure)
            checks["binary_cells"] = False
        record("G0", dict(gate="G0", verdict="KILL_G0", checks=checks, synthetic=controls,
                          design_issues=m["design_issues"], inputs=sealed_files(evidence),
                          systems=len(m["models"]), name_groups=len(set(m["groups"]))))
        return
    raw_anchor_file=RAW/"anchor_probes.json"
    assert sha(raw_anchor_file)==read(RAW/"SEALED.json")["files"][raw_anchor_file.name]
    anchors=read(raw_anchor_file)
    anchors=anchors["rows"] if isinstance(anchors,dict) else anchors
    expected_models={s.replace("/","__")+"-details" for s in p["source"]["anchors"]}
    probed=[];unique=set();details={};observed=set()
    for suite in p["source"]["suites"]:
        tasks=m["suites"][suite]["tasks"];ids=identifiers(suite,tasks)
        probe=load_role(suite,"probe")
        checks[suite+"_task_count"]=len(tasks)>=p["split"]["minimum_tasks"][suite]
        checks[suite+"_role_geometry"]=True
        lookup={}
        for ti,t in enumerate(tasks):
            for role,group in ids[t].items():
                if role in ("probe","A","B","H"):
                    checks[suite+"_role_geometry"] &= len(group)==p["split"][role]
                else:
                    checks[suite+"_role_geometry"] &= len(group)>=p["split"]["minimum_reserve"]
                if unique.intersection(group) or len(group)!=len(set(group)):
                    raise ValueError("Stimulus crosses task, suite or role")
                unique.update(group)
            for k,item in enumerate(ids[t]["probe"]):lookup[(t,item)]=(ti,k)
        mismatch=0;rows=[r for r in anchors if r["suite"]==suite]
        for r in rows:
            model=r["model"];ti,k=lookup[(r["task"],r["item_id"])]
            if model not in expected_models or k!=r["probe_index"]:raise ValueError("Wrong anchor identity")
            key=(suite,r["task"],model,k)
            if key in observed:raise ValueError("Duplicate raw anchor check")
            observed.add(key)
            result=int(probe[ti,k,m["models"].index(model)])
            mismatch+=int(result!=r["score"])
            probed.append({"suite":suite,"task":r["task"],"model":model,"item_id":r["item_id"],
                           "compact_score":result,"raw_score":r["score"],"source_locator":r["source_locator"]})
        expected=len(tasks)*p["split"]["probe"]*len(expected_models)
        checks[suite+"_original_comparison"]=len(rows)==expected and mismatch==0
        compact_sum=sum(r["compact_score"] for r in probed if r["suite"]==suite)
        details[suite]={"tasks":len(tasks),"probe_cells":len(rows),"expected":expected,"mismatches":mismatch,
                        "raw_correct":sum(r["score"] for r in rows),"compact_correct":compact_sum}
    record("g0_anchor_checks",probed)
    record("G0",dict(gate="G0",verdict="PASS" if all(checks.values()) else "KILL_G0",checks=checks,
          synthetic=controls,source_comparison=details,unique_stimuli=len(unique),systems=len(m["models"]),
          name_groups=len(set(m["groups"])),inputs=sealed_files([DESIGN/"INPUT_LOCK.json",DESIGN/"ROLE_LOCK.json",DESIGN/"CODE_LOCK.json"])))


def fit_stage(m,p):
    from diagnostics import development_outputs
    gated("G0");check_code()
    left,right,pi=pair_design(m["models"],m["groups"])
    out=dict(models=m["models"],groups=m["groups"],left=left,right=right,pair_weights=pi,suites={})
    for idx,suite in enumerate(p["source"]["suites"]):
        A,B=load_role(suite,"A"),load_role(suite,"B")
        fit=fit_suite(A,B,left,right,pi)
        save_fit(ANALYSIS/(suite+".weights.npz"),fit)
        diagnostics=development_outputs(A,B,fit,left,right,pi,seed=p["method"]["seed_bootstrap"]+idx)
        out["suites"][suite]={"tasks":m["suites"][suite]["tasks"],"apparent":fit["apparent"],"controls":diagnostics}
    record("development",out)


def holdout_stage(m,p):
    from diagnostics import confirmation_outputs
    check_code();left,right,pi=pair_design(m["models"],m["groups"])
    out={}
    for suite in p["source"]["suites"]:
        A,B,H=[load_role(suite,s) for s in ("A","B","H")]
        fit=get_fit(suite)
        primary=evaluate_suite(fit,H,m["suites"][suite]["N_remaining"],left,right,pi)
        diagnostic=confirmation_outputs(A,B,H,fit,left,right,pi,m["models"],m["groups"])
        out[suite]={"primary":primary,"controls":diagnostic}
    record("holdout",dict(suites=out,witness_sha256=sha(DESIGN/"WITNESS_LOCK.json")))


def task_gaps(matrices,left,right):
    means=np.array([a.mean(0) for a in matrices])
    return (means[:,left]-means[:,right]).T


def chosen_gain(fit,gaps,pi):
    w=(fit["weights_a"]+fit["weights_b"])/2
    return float(pi@((w-1/w.shape[1])*gaps).sum(axis=1))


def census_stage(m,p):
    from diagnostics import confirmation_outputs
    check_code();left,right,pi=pair_design(m["models"],m["groups"])
    out={};hold=read(ANALYSIS/"holdout.json");dev=read(ANALYSIS/"development.json")
    for suite in p["source"]["suites"]:
        A,B,H=[load_role(suite,s) for s in ("A","B","H")]
        reserve=load_role(suite,"R")
        rest=[np.concatenate((hh,rr)) for hh,rr in zip(H,reserve,strict=True)]
        sizes=np.array(m["suites"][suite]["N_remaining"])
        assert np.array_equal(sizes,[len(y) for y in rest])
        fit=get_fit(suite);gg=task_gaps(rest,left,right);point=chosen_gain(fit,gg,pi)
        apparent=fit["apparent"];h=hold["suites"][suite]["primary"]
        share=(A.shape[1]+B.shape[1])/(A.shape[1]+B.shape[1]+sizes)
        plug=(share*fit["gap_pooled"]+(1-share)*np.array(h["gap_h"]))
        actual=(share*fit["gap_pooled"]+(1-share)*gg)
        doc=confirmation_outputs(A,B,rest,fit,left,right,pi,m["models"],m["groups"])
        estimates = dict(dev["suites"][suite]["controls"]["baselines"], apparent=apparent,
                         confirmation=h["G_out"])
        # The shifted and pooled weights are alternative decisions. Assess errors
        # against their own residual census, not the primary decision's payoff.
        targets = {key: doc["transfer"].get(key, point) for key in estimates}
        baseline_errors = {
            key: dict(development_or_H_estimate=value, exact_remaining_target=targets[key],
                      signed_error=value-targets[key], absolute_error=abs(value-targets[key]))
            for key, value in estimates.items()
        }
        out[suite]=dict(remaining_census_gain=point,remaining_census_optimism=apparent-point,
            remaining_census_lost_fraction=(apparent-point)/apparent if apparent>0 else None,
            covered_by_registered_band=h["transfer_lower"] is not None and h["transfer_lower"]<=point<=h["transfer_upper"],
            full_nonprobe_gain_fpc_estimate=chosen_gain(fit,plug,pi),full_nonprobe_gain_census=chosen_gain(fit,actual,pi),
            remaining_task_counts=sizes,full_population_diagnostic=doc,baseline_errors=baseline_errors)
    record("census",dict(suites=out,holdout_lock_sha256=sha(DESIGN/"HOLDOUT_LOCK.json")))


def sensitivity(m,p):
    check_code();left,right,pi=pair_design(m["models"],m["groups"]);out={}
    published = RAW / "publisher_item_weighted.json"
    if sha(published) != read(RAW/"SEALED.json")["files"][published.name]:
        raise ValueError("Unsealed publisher scale")
    for suite in p["source"]["suites"]:
        tasks=m["suites"][suite]["tasks"];ids=identifiers(suite,tasks)
        role_order=("probe","A","B","H","R")
        roles={r:load_role(suite,r) for r in role_order}
        whole=[np.concatenate([roles[r][i] for r in role_order]) for i in range(len(tasks))]
        keys=[[x for r in role_order for x in ids[t][r]] for t in tasks]
        results=[]
        for j in range(64):
            pa=[];pb=[];ph=[];res=[]
            for k,t in enumerate(tasks):
                prefix=f"witness-resplit-v1|{j}|{suite}|{t}|".encode()
                order=sorted(range(len(keys[k])),key=lambda n:hashlib.sha256(prefix+keys[k][n].encode()).digest())
                panel=whole[k][order]
                pa.append(panel[8:40]);pb.append(panel[40:72]);ph.append(panel[72:120]);res.append(panel[72:])
            fitted=fit_suite(np.stack(pa),np.stack(pb),left,right,pi)
            gh=chosen_gain(fitted,task_gaps(ph,left,right),pi);gr=chosen_gain(fitted,task_gaps(res,left,right),pi)
            results.append(dict(split=j,apparent=fitted["apparent"],holdout=gh,residual_census=gr,
                                optimism=fitted["apparent"]-gr))
        # The unfiltered, published raw-item scale is an input audit, not the equal-task operating score.
        scores=np.concatenate(whole).mean(0)
        raw_published=read(published)[suite]
        if raw_published["models"] != m["models"] or raw_published["source_rows"] != m["suites"][suite]["total_rows"]:
            raise ValueError("Publisher accuracy refers to a different axis")
        out[suite]=dict(resplits=results,eligible_item_weighted_accuracy_by_system=scores,
                        equal_task_accuracy_by_system=np.mean([x.mean(0) for x in whole],axis=0),
                        original_publisher_scale=raw_published, original_publisher_sha256=sha(published))
    record("sensitivity",dict(suites=out,scope="Overlapping resplits describe design sensitivity on this fixed archive."))


def provisional_g1(m,p):
    check_code();gated("G0")
    hold=read(ANALYSIS/"holdout.json");cen=read(ANALYSIS/"census.json")
    dev=read(ANALYSIS/"development.json");sensitivity_result=read(ANALYSIS/"sensitivity.json")
    criteria=p["G1"]["for_each_of_both_suites"]
    suites={}
    for suite in p["source"]["suites"]:
        h=hold["suites"][suite]["primary"];c=cen["suites"][suite]
        dc=dev["suites"][suite]["controls"]
        hc=hold["suites"][suite]["controls"]
        cc=c["full_population_diagnostic"]
        baseline_keys={"uniform","cyclic_derangement","cross_exchange","bootstrap_efron","bootstrap_oob","pooled"}
        expected_pairs=len(dev["left"]);nr=2*expected_pairs
        group_set=set(m["groups"])
        diagnostics_complete=(
            set(dc["baselines"]) == baseline_keys
            and set(c["baseline_errors"]) == baseline_keys|{"apparent","confirmation"}
            and dc["baselines"]["uniform"] == 0
            and dc["pooled"]["items_per_task"] == p["method"]["pooled_panel_size"]
            and all(len(dc["bootstrap"][x]["replicates"]) == 256 for x in ("a","b"))
            and all(
                set(d["leave_one_name_group_out"]) == group_set
                and d["reversals"]["denominator_pair_panels"] == len(d["reversals"]["records"]) == nr
                and {"pooled","uniform","cyclic_derangement","primary"} <= set(d["transfer"])
                for d in (hc,cc)
            )
            and len(sensitivity_result["suites"][suite]["original_publisher_scale"]["item_weighted_accuracy"]) == len(m["models"])
        )
        def enough(v,b):return v is not None and v>=b
        checks=dict(positive_apparent=h["G_in"]>0,interval_identifiable=h["interval_identifiable"],
            transfer_lower=enough(h["transfer_lower"],criteria["minimum_transfer_lower"]),
            optimism_lower=enough(h["optimism_lower"],criteria["minimum_optimism_lower"]),
            lost_fraction_lower=enough(h["lost_lower_fraction"],criteria["minimum_fraction_of_apparent_lost_lower"]),
            census_in_band=c["covered_by_registered_band"],
            census_transfer=enough(c["remaining_census_gain"],criteria["minimum_transfer_lower"]),
            census_optimism=enough(c["remaining_census_optimism"],criteria["minimum_optimism_lower"]),
            census_fraction=enough(c["remaining_census_lost_fraction"],criteria["minimum_fraction_of_apparent_lost_lower"]),
            resplits_complete=[r["split"] for r in sensitivity_result["suites"][suite]["resplits"]]==list(range(64)),
            controls_present=diagnostics_complete)
        suites[suite]=dict(checks=checks,passed=all(checks.values()),
            apparent=h["G_in"],transfer=h["G_out"],transfer_ci=[h["transfer_lower"],h["transfer_upper"]],
            optimism=h["O"],optimism_ci=[h["optimism_lower"],h["optimism_upper"]],lost_lower_fraction=h["lost_lower_fraction"],
            census_gain=c["remaining_census_gain"],census_optimism=c["remaining_census_optimism"],census_lost_fraction=c["remaining_census_lost_fraction"])
    verdict="PASS" if all(r["passed"] for r in suites.values()) else "KILL_G1"
    record("G1_provisional",dict(gate="G1",computed_verdict=verdict,suites=suites,criteria=criteria,
        systems=len(m["models"]),name_groups=len(set(m["groups"])),pairs=len(dev["left"]),
        inputs=sealed_files([ANALYSIS/(n+".json") for n in ("G0","development","holdout","census","sensitivity")]+[DESIGN/"WITNESS_LOCK.json",DESIGN/"HOLDOUT_LOCK.json"])))


def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["g0","fit","holdout","census","sensitivity","g1"])
    s=p.parse_args().stage
    if os.environ.get("WITNESS_STAGE")!=s:raise RuntimeError("Use the local registered supervisor")
    cfg=protocol();m=design()
    jobs={"g0":g0,"fit":fit_stage,"holdout":holdout_stage,"census":census_stage,"sensitivity":sensitivity,"g1":provisional_g1}
    jobs[s](m,cfg)


if __name__=="__main__":main()
