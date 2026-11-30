"""The two planned same-model comparisons restricted to common dev problems."""
import json
import numpy as np
from bank_common import digest,guard
from profiles import area,cell_stats,ci,curve,load_bank
from replay import paired_draws
from run_state import save


def calculate():
    atlas=json.loads((guard.RUNS/"analysis/atlas/atlas.json").read_text())
    by={c["cell"]:c for c in atlas["cells"] if c["split"]=="dev"}
    pairs=[]
    for a,b,label in [("D1.E1","D1.E2","CIFAR, mean luminance to red–green variability"),
                      ("L5","L2","Q3 math, non-thinking to thinking"),
                      ("L3","L3b","Countdown, direct answer to short reasoning")]:
        if a not in by or b not in by:continue
        ma,ga,sa=load_bank(by[a]["run_ids"][0],"dev")
        mb,gb,sb=(ma,ga,sa) if by[a]["run_ids"]==by[b]["run_ids"] else load_bank(by[b]["run_ids"][0],"dev")
        assert ma["model_sha"]==mb["model_sha"]
        ids=[p for p in ga if p in gb]
        diff=a.startswith("D")
        idx=paired_draws(dict(ids=ids,diff=diff),2000,len(ids),67503)
        results=[];boot=[]
        invalid=False
        for name,m,g in [(a,ma,ga),(b,mb,gb)]:
            event=name.split(".")[1] if diff else None
            cell=cell_stats(m,{p:g[p] for p in ids},event);x=cell["arrays"]
            den=x["p"].mean()-x["p2"].mean()
            bd=x["p"][idx].mean(1)-x["p2"][idx].mean(1)
            if den<=0 or np.any(bd<=0):
                invalid=True;results.append(dict(cell=name,A=None,undefined_bootstraps=int(np.sum(bd<=0))))
                continue
            cost,profile=curve(cell,np.arange(len(ids)));bx,byy=curve(cell,idx)
            draws=np.array([area(cx,gy) for cx,gy in zip(bx,byy,strict=True)])
            condition=dict(cell=name,A=area(cost,profile),A_ci95=ci(draws),cap=m["cap"])
            if diff:condition["event"]=m["events"][event]
            else:condition.update(temperature=m["sampler"]["temperature"],thinking=m["prompt"]["thinking"])
            results.append(condition)
            boot.append(draws)
        pairs.append(dict(contrast=label,from_cell=a,to_cell=b,n_common=len(ids),common_ids_sha256=digest(ids),
                          inputs=[sa,sb],conditions=results,area_difference=None if invalid else results[1]["A"]-results[0]["A"],
                          paired_ci95=None if invalid else ci(boot[1]-boot[0]),bootstrap_seed=67503,replicates=len(idx),
                          scope=("Identical roots, weights, sampler and costs. Both the feature and its target prevalence differ."
                                 if diff else "Common weights and problem IDs. Prompt, temperature and cap jointly define these cell contrasts.")))
    folder=guard.RUNS/"analysis/atlas"
    for row in pairs:
        sources=[s["run_id"] for s in row["inputs"]]
        path=folder/"paired_by_run"/(row["from_cell"]+"_to_"+row["to_cell"])/("__".join(sources)+".json")
        if path.exists():
            if json.loads(path.read_text())!=row:raise ValueError("Paired estimate differs for the same sealed sources")
        else:save(path,row)
    save(folder/"paired_condition_contrasts.json",dict(split="dev",pairs=pairs))


if __name__=="__main__":calculate()
