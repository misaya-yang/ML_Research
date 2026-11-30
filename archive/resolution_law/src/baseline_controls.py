"""Absolute independent-sampling controls behind the matched-budget gain ratios."""
import argparse
import json
from math import comb
import numpy as np
from bank_common import guard
from profiles import ci,load_bank
from replay import paired_draws,pass_at_budget
from run_state import save


def calculate(run,split,loaded=None):
    if split=="test":guard.require_prediction_freeze()
    m,groups,source=loaded if loaded is not None else load_bank(run,split)
    assert m["split"]==split
    diff=m["cell"].startswith("D")
    frozen=json.loads(guard.FREEZE.read_text()) if split=="test" else None
    for event in list(m["events"]) if diff else [None]:
        name=m["cell"]+("."+event if event else "")
        if frozen and name not in frozen["forecast_design"]["eligible_cells"]:continue
        records=[];costs=[];prefill=[];format_rate=[];truncation=[];exact=[]
        for rows in groups.values():
            roots=[r for r in rows if r["kind"] in ("base","fresh")]
            ys=[r["events"][event] if diff else r["correct"] for r in roots]
            n=len(ys);fail=n-sum(ys)
            records.append(np.mean(ys));costs.append(np.mean([r["nfe_spent"] if diff else r["gen_len"] for r in roots]))
            exact.append([1-comb(fail,k)/comb(n,k) for k in (2,4,8)])
            if not diff:
                prefill.append(np.mean([r["prefill_tokens"] for r in roots]))
                format_rate.append(np.mean([r["format_ok"] for r in roots]))
                truncation.append(np.mean([r["truncated"] for r in roots]))
        probs=np.asarray(records);length=np.asarray(costs);passk=np.asarray(exact)
        replicates=frozen["inference"]["bootstrap_replicates"] if frozen else 2000
        idx=paired_draws(dict(ids=list(groups),diff=diff),replicates,len(groups),63917)
        out=dict(cell=name,split=split,inputs=[source],sample_count=len(groups)*(m["K"]+m["B"]),
                 independent_per_problem=m["K"]+m["B"],pass1=float(probs.mean()),pass1_ci95=ci(probs[idx].mean(1)),
                 mean_cost=float(length.mean()),mean_cost_ci95=ci(length[idx].mean(1)),cap=m["cap"],
                 cost_unit="image-NFE" if diff else "generated tokens",bootstrap_seed=63917,
                 bootstrap_replicates=replicates,clusters=len(groups)//(32 if diff else 1),budgets=[])
        if not diff:
            out.update(temperature=m["sampler"]["temperature"],top_p=m["sampler"]["top_p"],
                       format_fraction=float(np.mean(format_rate)),truncation_fraction=float(np.mean(truncation)),
                       format_ci95=ci(np.asarray(format_rate)[idx].mean(1)),
                       truncation_ci95=ci(np.asarray(truncation)[idx].mean(1)),mean_prefill=float(np.mean(prefill)),
                       mean_prefill_ci95=ci(np.asarray(prefill)[idx].mean(1)))
        for j,k in enumerate([2,4,8]):
            budget=next(e["budget"] for e in frozen["point_predictions"] if e["cell"]==name and
                        e["budget_multiplier"]==k) if frozen else float(k*length.mean())
            if diff:
                baseline=float(pass_at_budget(probs.mean(),length.mean(),budget))
                draws=pass_at_budget(probs[idx].mean(1),length[idx].mean(1),budget)
            else:
                per=pass_at_budget(probs,length,budget);baseline=float(per.mean());draws=per[idx].mean(1)
            out["budgets"].append(dict(multiplier=k,budget=budget,matched_iid_success=baseline,matched_ci95=ci(draws),
                exact_pass_at_k=float(passk[:,j].mean()),exact_pass_at_k_ci95=ci(passk[idx,j].mean(1))))
        if frozen:out["prediction_sha256"]=guard.require_prediction_freeze()
        save(guard.RUNS/f"analysis/baselines/{name}_{split}.json",out)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("run");p.add_argument("--split",choices=["dev","test"],required=True)
    a=p.parse_args();calculate(a.run,a.split)
