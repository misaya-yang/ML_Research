"""Run the existing complete collision-map simulator and dyadic cost integration on a new empirical pool."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.stats import beta


LOCAL=Path(__file__).resolve().parents[2]/"results/local_runs"
sys.path.insert(0,str(LOCAL/"parallel-nonagent-a1-costpilot-20261202"))
import costs


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("laws",type=Path);ap.add_argument("output",type=Path)
    args=ap.parse_args()
    panel=json.loads(args.laws.read_text())
    if not panel or any(x["valid"]<=0 or sum(x["counts"])!=x["valid"] or x["valid"]>64 for x in panel):
        raise SystemExit("A valid conditional answer law is required for every fixed ID. Report missing coverage first.")
    args.output.mkdir(parents=True,exist_ok=False)
    source=LOCAL/"parallel-nonagent-a1-costextension-20261202/full_cftp.cpp"
    binary=args.output/"cftp"
    subprocess.run(["c++","-O2","-std=c++17",str(source),"-o",str(binary)],check=True)
    k=8
    one_pass="".join(str(len(x["counts"]))+" "+" ".join(map(str,x["counts"]))+"\n" for x in panel)
    # Six passes in one invocation use distinct legacy task-index seeds, 2304 maps-to-coalescence runs per task.
    with (args.output/"cftp_samples.csv").open("w") as f:
        subprocess.run([str(binary.resolve())],input=one_pass*6,text=True,stdout=f,check=True)
    streams=[[] for _ in panel]
    with (args.output/"cftp_samples.csv").open() as f:
        for row in csv.DictReader(f):
            task=int(row["task"])-12
            streams[task%len(panel)].append((int(row["blocks"]),int(row["censored"]),int(row["calls"])))
    rng=np.random.default_rng(2026120208)
    costs.MAX_CELLS=max(costs.MAX_CELLS,3*len(panel)*18)
    rows=[]
    for table,stream in zip(panel,streams,strict=True):
        if len(stream)!=2304:raise ValueError("simulation count mismatch")
        p=np.array(table["counts"],dtype=float)/table["valid"]
        early=(1.+sum((p**j).sum() for j in range(1,k)))/(p**k).sum()
        cent=[];tail=0.
        for _ in range(3):
            if len(p)==1:
                cent.extend([float(k)]*costs.GROUPS)
            else:
                sizes,s,c,t=costs.dyadic_groups(p,k,rng)
                estimates=costs.integrate(sizes,s,c,np.eye(costs.GROUPS))[1]
                cent.extend(estimates);tail=max(tail,t)
        # Integrate pooled endpoint probabilities for the point estimate; group estimates quantify numerical variation.
                if _==0:sum_s=s.mean(axis=1);sum_c=c.mean(axis=1)
                else:sum_s+=s.mean(axis=1);sum_c+=c.mean(axis=1)
        proposed=float(k) if len(p)==1 else float(costs.integrate(sizes,(sum_s/3)[:,None],(sum_c/3)[:,None],np.ones((1,1)))[1][0])
        blocks,censored,calls=np.array(stream).T
        first=costs.mean_first_kfold(p,k)
        capped=float(censored.mean())
        cap_upper=float(beta.ppf(1.-.01/len(panel),int(censored.sum())+1,len(stream)-int(censored.sum()))) if capped<1 else 1.
        cftp=first*blocks.mean()
        cftp_se=first*blocks.std(ddof=1)/np.sqrt(len(stream))
        if len(p)<=2:
            cftp=first/(p**k).sum();cftp_se=0.;cap_upper=0.
        ratio=min(cftp,early)/proposed
        raw=p*(table["valid"]/64)
        raw_er=(1+sum((raw**j).sum() for j in range(1,k)))/(raw**k).sum()
        raw_scale=64/table["valid"]
        proposed_se=float(np.std(cent,ddof=1)/np.sqrt(len(cent)))
        # A pointwise numerical interval with conservative omitted-tail terms, for a predeclared precision check.
        lower=max(0.,min(early,cftp-1.96*cftp_se))/(proposed+1.96*proposed_se+tail)
        cftp_upper=(cftp+1.96*cftp_se)/(1-cap_upper) if cap_upper<1 else float("inf")
        upper=min(early,cftp_upper)/max(1e-12,proposed-1.96*proposed_se)
        precision=(upper-lower)/(2*ratio)
        rows.append(dict(pid=table["pid"],valid=table["valid"],cftp=cftp,early=early,progressive=proposed,
                         ratio=ratio,raw_calls_ratio=min(cftp*raw_scale,raw_er)/(proposed*raw_scale),
                         ratio_numerical95_with_tail=[lower,upper],relative_halfwidth=precision,
                         passes_3pct_precision=bool(precision<=.03),n_cftp=len(stream),integrals_per_level=3*costs.REPS,
                         cftp_censored=int(censored.sum()),cap_tail_bound=cap_upper,dyadic_cost_tail_bound=tail,
                         sampled_calls_mean=float(calls.mean())))
    ratios=np.array([r["ratio"] for r in rows])
    boot=np.median(rng.choice(ratios,(5000,len(ratios)),replace=True),axis=1)
    result={"k":k,"documents":len(rows),"median_ratio":float(np.median(ratios)),
            "paired_problem_reweight95":np.quantile(boot,[.025,.975]).tolist(),
            "above_1p5":int((ratios>1.5).sum()),"precision_passes":sum(r["passes_3pct_precision"] for r in rows),
            "input_sha256":hashlib.sha256(args.laws.read_bytes()).hexdigest(),
            "cftp_source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"per_problem":rows}
    (args.output/"summary.json").write_text(json.dumps(result,indent=2,default=float)+"\n")
    print(json.dumps({k:result[k] for k in ("documents","median_ratio","above_1p5","precision_passes")}))

if __name__=="__main__":main()
