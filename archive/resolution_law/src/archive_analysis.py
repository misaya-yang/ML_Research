"""Problem-paired inference on the public conditioned-trace archives."""
from collections import defaultdict
import json
from pathlib import Path
import re
import numpy as np

from bank_common import guard
from run_state import save


def band(values):
    x=np.array(values,dtype=float)
    return np.quantile(x,[.025,.975]).tolist()


def thought():
    run="CPU_thought_anchors_v1"
    rows=guard.load_sealed_rows(run)
    guard.assert_split(rows,"archive")
    groups=defaultdict(lambda:defaultdict(dict))
    for r in rows:
        pair=groups[r["model"]][r["problem_id"]]
        assert r["correct"] not in pair
        pair[r["correct"]]=r
    result={}
    golden={}
    prior=guard.REPO/"results/local_runs/claude-cutoff-restart-20261125/early_variance.log"
    sections=re.split(r"\n(?=deepseek-)",prior.read_text().strip())
    target={s.split(":")[0]:{int(t):(float(med),float(mean)) for t,med,mean in
            re.findall(r"first\s+(\d+) chunk\(s\): share of outcome variance resolved: median ([+-][\d.]+), mean ([+-][\d.]+)",s)}
            for s in sections}
    for model,pairs in sorted(groups.items()):
        eligible=[]
        for pid,pair in sorted(pairs.items()):
            assert set(pair)=={0,1} and pair[0]["prompt_sha"]==pair[1]["prompt_sha"]
            a,b=pair[0]["accuracy"],pair[1]["accuracy"]
            p=(a[0]+b[0])/2
            if 0<p<1:
                eligible.append((pid,p,a,b))
        rng=np.random.default_rng(230117)
        boot=rng.integers(0,len(eligible),size=(2000,len(eligible)))
        d=np.array([p*(1-p) for _,p,_,_ in eligible])
        gmodel={}
        for lo,hi in [(1,2),(3,5),(6,10),(11,20),(21,40),(41,None)]:
            def avg(a,y):
                if hi is not None:
                    return sum(a[j] if j<len(a) else y for j in range(lo,hi+1))/(hi-lo+1)
                # Geometric tail over all indices >= 41. Each additional 20 indices
                # halve the remaining mass; the terminal tail is integrated exactly.
                q=2**(-1/20)
                return sum((1-q)*q**(j-lo)*a[j] for j in range(lo,len(a)))+q**max(0,len(a)-lo)*y
            minus=np.array([(1-p)*(p-avg(a,0)) for _,p,a,b in eligible])
            plus=np.array([p*(avg(b,1)-p) for _,p,a,b in eligible])
            diff=plus-minus
            ci=band(diff[boot].sum(1)/d[boot].sum(1))
            gmodel[f"{lo}-{hi or 'end'}"]=dict(g_failure=float(minus.sum()/d.sum()),
                g_success=float(plus.sum()/d.sum()),difference=float(diff.sum()/d.sum()),
                ci95=ci,contains_zero=ci[0]<=0<=ci[1],eligible_ids=[r[0] for r in eligible])
        result[model]=gmodel
        golden[model]={}
        for j,(historical_median,historical_mean) in target[model].items():
            # Reproduce the prior receipt's complete-case mixture estimator only here.
            check=[1-(p*b[j]*(1-b[j])+(1-p)*a[j]*(1-a[j]))/(p*(1-p))
                   for _,p,a,b in eligible if j<min(len(a),len(b))]
            md,mean=float(np.median(check)),float(np.mean(check))
            golden[model][str(j)]=dict(median=md,mean=mean,prior_displayed_median=historical_median,
                prior_displayed_mean=historical_mean,within_display_precision=max(abs(md-historical_median),abs(mean-historical_mean))<=.005001)
    count=sum(v["contains_zero"] for model in result.values() for v in model.values())
    total=sum(map(len,result.values()))
    out=dict(run_id=run,rows_sha256=guard.require_sealed(run)[0]["rows_sha256"],bin_definition="uniform finite bins; last bin geometric half-life 20 chunks",
             eligible="interior paired chunk-zero plug-in p only; resolved absent chunk has terminal Y",
             models=result,consistent_bins=count,total_bins=total,consistency_fraction=count/total,
             receipt_check=golden,prior_receipt=str(prior.relative_to(guard.REPO)),prior_date="2026-11-25")
    save(guard.RUNS/"analysis/archives/thought_anchors.json",out)
    print(json.dumps(dict(consistent=count,total=total)))


def prefix():
    from grading import equivalent,grader_hash
    run="CPU_prefix_archive_v1"
    rows=guard.load_sealed_rows(run)
    guard.assert_split(rows,"archive")
    by=defaultdict(list)
    def integer(a):
        try: return int(str(a).strip())
        except (ValueError,TypeError): return None
    def correct(value,gold):
        if value is None or not str(value).strip() or str(value).strip().lower() in {"none","null"}:
            return False
        a,b=integer(value),integer(gold)
        if a is not None and b is not None:
            return a==b
        return equivalent(str(gold).strip(),str(value).strip())
    for r in rows:
        gold=r["gold"]
        assert gold is not None and str(gold).strip()
        answers=[None if a is None else str(a).strip() for a,t,*_ in r["all_answers"]]
        original=np.array([correct(a,gold) for a in answers])
        if len(set(original))<2:
            continue
        same,fresh,rescue=[],[],[]
        for i,regen in enumerate(r["regen_answers"]):
            if original[i] or answers[i] is None or not regen:
                continue
            ra=[None if x[0] is None else str(x[0]).strip() for x in regen]
            same.append(np.mean([a==answers[i] for a in ra]))
            fresh.append(sum(a==answers[i] for j,a in enumerate(answers) if j!=i)/(len(answers)-1))
            rescue.append(np.mean([correct(a,gold) for a in ra]))
        if same:
            by[(r["model"],r["dataset"],r["removed_percent"])].append(
                (r["problem_id"],*[float(np.mean(v)) for v in (same,fresh,rescue)],float(original.mean())))
    result=[]
    for (model,dataset,removed),group in sorted(by.items()):
        x=np.array([r[1:] for r in group])
        idx=np.random.default_rng(7331).integers(0,len(x),size=(2000,len(x)))
        result.append(dict(model=model,dataset=dataset,prefix_kept=1-removed/100,n_problems=len(x),
           same_wrong=float(x[:,0].mean()),fresh_same=float(x[:,1].mean()),rescue=float(x[:,2].mean()),
           fresh_success=float(x[:,3].mean()),same_difference_ci95=band((x[:,0]-x[:,1])[idx].mean(1)),
           rescue_difference_ci95=band((x[:,2]-x[:,3])[idx].mean(1))))
    save(guard.RUNS/"analysis/archives/prefix_consistency.json",
         dict(run_id=run,rows_sha256=guard.require_sealed(run)[0]["rows_sha256"],statistics=result,grader_sha=grader_hash(),
              scope="Descriptive realized-length regeneration only. Excluded from identity curves and G1 classification."))


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("archive",choices=["thought","prefix"])
    if p.parse_args().archive=="thought": thought()
    else: prefix()
