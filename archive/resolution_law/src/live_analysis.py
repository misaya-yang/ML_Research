"""Read sealed action groups with their original units, token charges, and provenance."""
from collections import defaultdict
import json
from pathlib import Path
import numpy as np

from bank_common import guard,load_manifest,resolved_run
from replay import pass_at_budget


def groups_for_run(run,split):
    if split=="test":guard.require_prediction_freeze()
    run=resolved_run(run)
    d=guard.run_dir(run)
    job=json.loads((d/"job.json").read_text())
    mp=Path(job["cmd"][job["cmd"].index("--manifest")+1])
    m=load_manifest(mp);sha=guard.sha256_file(mp)
    if m["split"]!=split:raise ValueError("Refusing to read the wrong live split")
    rows=guard.load_sealed_rows(run)
    guard.assert_split(rows,split)
    assert len(rows)==m["expect_rows"]==job["expect_rows"]
    assert all(r["manifest_sha"]==sha and r["sampler_hash"]==m["sampler_hash"]
               and r["grader_hash"]==m.get("grader_sha",m.get("event_hash")) for r in rows)
    by=defaultdict(list)
    for r in rows:by[r["problem_id"]].append(r)
    assert list(by)==m["problem_ids"] and all(len(v)==m["rows_per_problem"] for v in by.values())
    seal=json.loads((d/"SEALED").read_text())
    return m,by,dict(run_id=run,manifest_sha256=sha,rows_sha256=seal["rows_sha256"],
                     started_utc=job["started_utc"],ended_utc=seal["ended_utc"])


def llm_units(m,by,ids,width):
    success=[];cost=[];actual=0;prefix=0
    for pid in ids:
        all_rows=by[pid]
        assert {(r["group"],r["lane"]) for r in all_rows}=={
            (j,k) for j in range(m["repetitions"]) for k in range(m["lanes"])}
        groups=defaultdict(list)
        for r in all_rows:
            actual+=r["new_tokens"]
            if r["lane"]<width:
                groups[r["group"]].append(r)
                prefix+=r["prefill_tokens"]
        success.append(np.mean([any(r["correct"] for r in group) for group in groups.values()]))
        cost.append(np.mean([sum(r["policy_tokens"] for r in group) for group in groups.values()]))
    return np.array(success),np.array(cost),dict(actual_new_tokens_in_run=actual,charged_prefill_tokens=prefix)


def diffusion_units(m,by,ids,arm,event):
    cfg=next(c for c in m["configurations"] if c["id"]==arm)
    success=[];cost=[]
    for pid in ids:
        group=[r for r in by[pid] if r["configuration"]==arm]
        assert {r["lane"] for r in group}==set(range(cfg["lanes"])) and len(group)==cfg["lanes"]
        success.append(any(r["events"][event] for r in group))
        cost.append(sum(r["nfe_spent"] for r in group))
    return np.array(success,dtype=float),np.array(cost,dtype=float),dict(charged_nfe=sum(cost))


def terminal_reference(groups,ids,event,spec,lam,width):
    hits=[];terminal=[];raw=[];cost=[]
    for pid in ids:
        fresh=sorted((r for r in groups[pid] if r["kind"]=="fresh"),key=lambda r:r["cont_id"])
        assert len(fresh)%width==0
        y=np.array([r["events"][event] for r in fresh]).reshape(-1,width)
        x=np.array([r["features"][spec["feature"]] for r in fresh]).reshape(-1,width)
        soft=1/(1+np.exp(-np.clip((x-spec["threshold"])/spec["soft_scale"],-600,600)))
        w=np.exp(lam*soft);w/=w.sum(1,keepdims=True)
        hits.append(np.mean(np.any(y,axis=1)));terminal.append(np.mean((y*w).sum(1)));raw.append(y.mean())
        cost.append(np.mean([sum(r["nfe_spent"] for r in fresh[j:j+width]) for j in range(0,len(fresh),width)]))
    return np.array(hits),np.array(cost),np.array(terminal),np.array(raw)


def attach_unit(cell,unit,s,c):
    a=cell["arrays"]
    if len(cell["ids"])!=len(s) or len(s)!=len(c) or np.any(c<=0):raise ValueError("Invalid live unit")
    return dict(cell,units=[*cell["units"],unit],
                arrays=dict(a,S=np.column_stack([a["S"],s]),C=np.column_stack([a["C"],c])))


def covariance_unit_upper(cell,d):
    a=cell["arrays"]
    j=next((j for j,t in enumerate(cell["depths"]) if t>=d),None)
    second=a["p"] if j is None else a["e2"][:,j]
    return 2*a["p"]+second-2*a["p2"]


def lane_marginals(by,cell,width,arm,event,bs):
    """Paired, lane-specific checks of the unchanged-marginal assumption."""
    from profiles import ci
    successes=[];lengths=[]
    for pid in cell["ids"]:
        rows=by[pid]
        if event:rows=[r for r in rows if r["configuration"]==arm]
        ys=[];ls=[]
        for lane in range(width):
            members=[r for r in rows if r["lane"]==lane]
            assert members
            ys.append(np.mean([r["events"][event] if event else r["correct"] for r in members]))
            ls.append(np.mean([r["nfe_spent"] if event else r["policy_tokens"] for r in members]))
        successes.append(ys);lengths.append(ls)
    outcomes=np.asarray(successes);costs=np.asarray(lengths)
    hit_diff=outcomes-cell["arrays"]["p"][:,None];cost_diff=costs-cell["arrays"]["ell"][:,None]
    return dict(lane_success=outcomes.mean(0).tolist(),success_minus_iid=hit_diff.mean(0).tolist(),
                success_difference_ci95=ci(hit_diff[bs].mean(1)),lane_mean_cost=costs.mean(0).tolist(),
                cost_minus_iid=cost_diff.mean(0).tolist(),cost_difference_ci95=ci(cost_diff[bs].mean(1)))
