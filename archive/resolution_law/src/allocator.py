"""The literal nested pilot, a frozen dev decision, and charged held-out evaluation."""
import argparse
import json
from pathlib import Path
import numpy as np

from bank_common import guard
from bounds import entropy_approximation
from live_analysis import attach_unit,diffusion_units,groups_for_run,llm_units,terminal_reference
from profiles import cell_stats,ci,load_bank
from replay import joint_test_draws,paired_draws,pass_at_budget,policy_gamma
from run_state import ledger,now,save

FOLDER=guard.RUNS/"analysis/allocator"
CHOICES=FOLDER/"choices_dev.json"


def pilot_data(m,groups):
    diff=m["cell"].startswith("D")
    ids=m["problem_ids"];selection={};clusters=[]
    def take(rows,b):
        return [r for r in rows if r.get("base_id",0)<b and r["cont_id"]<4]
    used=[]
    for i in range(16):
        if diff:
            nblocks=len(ids)//32
            cl=i%min(16,nblocks);within=2*(i//min(16,nblocks))
            # Each selected unit uses two base roots in its registered cluster,
            # four independent depth-zero draws and four siblings per positive cut.
            roots=ids[32*cl+within:32*cl+within+2]
            key=f"block{cl}/pilot{i}";rows=[]
            for b,pid in enumerate(roots):
                for r in groups[pid]:
                    if r["kind"]=="base" or (r["kind"]=="cont" and r["cont_id"]<4) or (
                            b==0 and r["kind"]=="fresh" and r["cont_id"]<4):
                        rows.append(dict(r,base_id=b))
            clusters.append(cl)
        else:
            key=ids[i];rows=take(groups[key],2);clusters.append(i)
        selection[key]=rows
        used.append(dict(unit=key,cluster=clusters[-1],row_sources=[(r["problem_id"],r["row_index"]) for r in rows]))
    cost=sum(r["nfe_spent"] if diff else r["gen_len"] for rows in selection.values() for r in rows)
    return dict(m,B=2,K=4),selection,np.array(clusters),int(cost),used


def pilot_indices(clusters,reps):
    names=sorted(set(clusters));members=[np.flatnonzero(clusters==c) for c in names]
    assert len({len(x) for x in members})==1
    return np.array(members)[np.random.default_rng(67031).integers(len(names),size=(reps,len(names)))].reshape(reps,-1)


def identified_cell(cell,name,kind,knob,width=2):
    a=cell["arrays"]
    if kind=="couple":
        j=next((j for j,t in enumerate(cell["depths"]) if t>=knob),None)
        second=a["p"] if j is None else a["e2"][:,j]
        # Cov<=Var. Taking a later measured cut gives a weaker valid lower bound.
        s=np.clip(2*a["p"]-second,0,1);cost=2*a["ell"]
    elif kind=="fk":
        # Bounded positive multinomial potentials. Expected average event probability
        # is at least p times the product of lower expected offspring multipliers.
        lo=width/(1+(width-1)*np.exp(knob))
        s=a["p"]*lo**3;cost=width*a["ell"]
    else:
        assert kind=="full"
        s=a["p"];cost=width*a["ell"]
    return attach_unit(cell,name,s,cost)


def build_choices():
    sha=guard.require_prediction_freeze()
    frozen=json.loads(guard.FREEZE.read_text())
    choices=[];acquisitions={}
    reps=frozen["inference"]["bootstrap_replicates"]
    for base in sorted({p["cell"].split(".")[0] for p in frozen["point_predictions"]}):
        m,groups,src=load_bank(f"{base}_bank_dev_v1","dev")
        sub,selected,clusters,total,rows_used=pilot_data(m,groups)
        acquisitions[base]=dict(source=src,units=rows_used,total_cost=total,clusters=len(set(clusters)))
        idx=pilot_indices(clusters,reps)
        for event in ([e for e in m["events"] if base+"."+e in frozen["forecast_design"]["eligible_cells"]]
                      if base.startswith("D") else [None]):
            cell=cell_stats(sub,selected,event);name=cell["cell"]
            design=frozen["live_design"].get(name,{})
            for e in [r for r in frozen["point_predictions"] if r["cell"]==name and r["family"]=="branch2_fixed_t"]:
                budget=e["budget"];mult=e["budget_multiplier"];policies={}
                for unit in cell["units"]:
                    if unit=="iid" or unit.endswith("@0"):continue
                    if unit.startswith("resume") and base in ("L1","L2","L5"):continue
                    policies[unit]=(cell,"point")
                if "coupling_depth" in design:
                    d=design["coupling_depth"];key=f"{'antithetic' if event else 'couple'}_d{d}"
                    policies[key]=(identified_cell(cell,key,"couple",d),"identified_lower_endpoint")
                if "lambda" in design:
                    key=f"fk_{event}_n{mult}"
                    policies[key]=(identified_cell(cell,key,"fk",design["lambda"],mult),"identified_lower_endpoint")
                if base=="L1" and "entropy" in design:
                    aug,_=entropy_approximation(cell,selected,sub,[],design["entropy"]["entropy_threshold"])
                    policies["entropy2"]=(aug,"position_approximation")
                if base=="L3":
                    key=f"full_lattice_n{mult}"
                    policies[key]=(identified_cell(cell,key,"full",None,mult),"identified_lower_endpoint")
                base_estimates=[];draws=[];names=[]
                for unit,(view,kind) in policies.items():
                    try:
                        g=float(policy_gamma(view,unit,budget))
                        samples=policy_gamma(view,unit,budget,idx)
                    except ValueError:
                        continue  # unfitted pilot arm is reported explicitly below
                    names.append(unit);base_estimates.append(g);draws.append(samples)
                details={key:dict(estimand=kind,gamma_point=None,lcb=0.,status="pilot denominator unidentified")
                         for key,(_,kind) in policies.items()}
                if names:
                    estimates=np.array(base_estimates);samples=np.array(draws)
                    scales=samples.std(1,ddof=1)
                    z=np.divide(samples-estimates[:,None],scales[:,None],out=np.zeros_like(samples),where=scales[:,None]>0)
                    critical=max(0.,float(np.quantile(z.max(0),.95)))
                    for j,key in enumerate(names):
                        kind=policies[key][1]
                        lower=float(estimates[j]-critical*scales[j])
                        identified=kind=="identified_lower_endpoint"
                        details[key]=dict(estimand=kind,gamma_point=None if identified else base_estimates[j],
                           lower_endpoint=base_estimates[j] if identified else None,
                           lcb=min(1.,lower) if identified else lower,bootstrap_ci95=ci(samples[j]),status="estimated")
                if "lambda" in design:
                    # Reweighting does not change which members of an already purchased independent cloud hit.
                    details[f"importance_{event}_n{mult}"]=dict(estimand="any hit in the original independent cloud",
                        gamma_point=1.,lcb=1.,status="exact identity at equal NFE; weighted event mass is a separate endpoint")
                best=max(details,key=lambda key:details[key]["lcb"]) if details else "iid"
                chosen=best if best!="iid" and details[best]["lcb"]>1 else "iid"
                choices.append(dict(cell=name,multiplier=mult,budget=budget,chosen=chosen,candidates=details,
                    pilot_total_cost=total,n_test=e["n_test"],pilot_per_problem=total/e["n_test"]))
    payload=dict(created_utc=now(),prediction_sha256=sha,acquisitions=acquisitions,choices=choices,
                 rule="dev only; largest simultaneous bootstrap LCB above unity, otherwise iid; charge every acquired path")
    return payload


def pilot_choices():
    if CHOICES.exists():raise FileExistsError(CHOICES)
    payload=build_choices()
    FOLDER.mkdir(parents=True,exist_ok=True)
    with CHOICES.open("x") as f:json.dump(payload,f,indent=2,allow_nan=False);f.write("\n")
    ledger("Allocator choices · FROZEN",[str(CHOICES.relative_to(guard.REPO))+" sha256 "+guard.sha256_file(CHOICES),
           "Inputs are dev-only subsets. No held-out outcomes entered the choice."])


def evaluate():
    sha=guard.require_prediction_freeze();frozen=json.loads(guard.FREEZE.read_text())
    fixed=json.loads(CHOICES.read_text())
    assert fixed["prediction_sha256"]==sha and guard.sha256_file(CHOICES) in guard.LEDGER.read_text()
    reps=frozen["inference"]["bootstrap_replicates"];results=[];dominance_draws={}
    joint=joint_test_draws(frozen["test_design"],reps)
    for base in sorted(fixed["acquisitions"]):
        td=frozen["test_design"][base]
        m,groups,source=load_bank(td["run_id"],"test")
        assert source["manifest_sha256"]==td["manifest_sha256"] and len(groups)==td["n"]
        for event in ([e for e in m["events"] if base+"."+e in frozen["forecast_design"]["eligible_cells"]]
                      if base.startswith("D") else [None]):
            cell=cell_stats(m,groups,event);name=cell["cell"];design=frozen["live_design"].get(name,{})
            idx=paired_draws(cell,reps,len(cell["ids"]),95173)
            if "coupling_depth" in design:
                for d in sorted({4,design["coupling_depth"]}):
                    unit=f"{'antithetic' if event else 'couple'}_d{d}"
                    run="D1_live_test_v1" if event else f"{base}_{unit}_live_test_v1"
                    lm,by,_=groups_for_run(run,"test")
                    s,c,_=diffusion_units(lm,by,cell["ids"],unit,event) if event else llm_units(lm,by,cell["ids"],2)
                    cell=attach_unit(cell,unit,s,c)
                if event:
                    for mul in (2,4,8):
                        unit=f"fk_{event}_n{mul}"
                        s,c,_=diffusion_units(lm,by,cell["ids"],unit,event)
                        cell=attach_unit(cell,unit,s,c)
                        unit=f"importance_{event}_n{mul}"
                        s,c,_,_=terminal_reference(groups,cell["ids"],event,m["events"][event],design["lambda"],mul)
                        cell=attach_unit(cell,unit,s,c)
            if base=="L1" and "entropy" in design:
                lm,by,_=groups_for_run("L1_entropy_live_test_v1","test")
                s,c,_=llm_units(lm,by,cell["ids"],lm["lanes"])
                cell=attach_unit(cell,"entropy2",s,c)
            if base=="L3":
                lm,by,_=groups_for_run("L3_full_lattice_live_test_v1","test")
                for mul in (2,4,8):
                    s,c,_=llm_units(lm,by,cell["ids"],mul)
                    cell=attach_unit(cell,f"full_lattice_n{mul}",s,c)
            for r in [x for x in fixed["choices"] if x["cell"]==name]:
                b=r["budget"];mul=r["multiplier"];charge=r["pilot_per_problem"]
                primary=next(e for e in frozen["point_predictions"] if e["cell"]==name and
                             e["budget_multiplier"]==mul and e["family"]=="branch2_fixed_t")
                mid=primary["unit"].split("@")[1]
                defaults={"iid":"iid","fixed_branch":f"branch2@{mid}"}
                if base not in ("L1","L2","L5"):defaults["fixed_resume"]=f"resume@{mid}"
                if design:defaults["fixed_coupling"]=f"{'antithetic' if event else 'couple'}_d4"
                if event and base=="D1":
                    defaults["fixed_fk"]=f"fk_{event}_n{mul}"
                    defaults["terminal_importance_reference"]=f"importance_{event}_n{mul}"
                if base=="L1" and "entropy" in design:defaults["fixed_entropy"]="entropy2"
                if base=="L3":defaults["full_lattice"]=f"full_lattice_n{mul}"
                available=[u for u in cell["units"] if not u.endswith("@0") and
                  not (u.startswith("resume") and base in ("L1","L2","L5")) and
                  not (u.startswith(("fk_","full_lattice_","importance_")) and not u.endswith(f"_n{mul}"))]
                oracle=max(available,key=lambda u:policy_gamma(cell,u,b))
                oracle_gamma=float(policy_gamma(cell,oracle,b));chosen=r["chosen"]
                oracle_draw=np.max([policy_gamma(cell,u,b,idx) for u in available],axis=0)
                status="infeasible" if charge>b else "zero_remaining" if charge==b else "evaluated"
                g=None if status=="infeasible" else float(policy_gamma(cell,chosen,b,pilot_cost=charge))
                allocated=None if g is None else policy_gamma(cell,chosen,b,idx,pilot_cost=charge)
                band=None if allocated is None else ci(allocated)
                ref={key:dict(unit=u,gamma=float(policy_gamma(cell,u,b)),ci95=ci(policy_gamma(cell,u,b,idx)))
                     for key,u in defaults.items()}
                capture=(g-1)/(oracle_gamma-1) if g is not None and oracle_gamma>=1.10 else None
                capture_band=ci((allocated-1)/(oracle_draw-1)) if capture is not None and np.all(oracle_draw>1) else None
                if status=="evaluated":
                    joint_alloc=policy_gamma(cell,chosen,b,joint[base],pilot_cost=charge)
                for family,u in defaults.items():
                    group=dominance_draws.setdefault(family,[])
                    if status!="evaluated":group.append((status,None));continue
                    baseline=policy_gamma(cell,u,b,joint[base])
                    if np.any(joint_alloc<=0) or np.any(baseline<=0):
                        group.append(("zero_in_bootstrap",None))
                    else:group.append(("finite",np.log(joint_alloc)-np.log(baseline)))
                results.append(dict(cell=name,multiplier=mul,budget=b,chosen=chosen,pilot_per_problem=charge,
                    status=status,gamma=g,gamma_ci95=band,remaining_budget=max(0,b-charge),
                    oracle=dict(unit=oracle,gamma=oracle_gamma,ci95=ci(oracle_draw),scope="held-out descriptive ceiling; reselect at each draw"),
                    capture=capture,capture_ci95=capture_band,oracle_at_unity_bootstraps=int(np.sum(oracle_draw<=1)),
                    fixed=ref,source=source))
    dominance_ci={}
    for family,parts in dominance_draws.items():
        unavailable=sorted({status for status,_ in parts if status!="finite"})
        dominance_ci[family]=dict(status=unavailable or ["finite"],
               ci95=None if unavailable else ci(np.mean([d for _,d in parts],axis=0)))
    out=dict(created_utc=now(),prediction_sha256=sha,choices_sha256=guard.sha256_file(CHOICES),
             pilot_cost_charged=True,cells=results,paired_log_dominance_uncertainty=dominance_ci)
    save(FOLDER/"allocator.json",out)
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["choose","evaluate"])
    if p.parse_args().stage=="choose":pilot_choices()
    else:evaluate()
