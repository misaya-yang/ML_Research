"""Summarize the preregistered sensitivity checks for tables with numeric provenance."""
import os
from statistics import median

import numpy as np
from study import ANALYSIS, DESIGN, REPO, RUN, protocol, read, relative, sha, write


def main():
    if os.environ.get("WITNESS_STAGE") != "reportstats":
        raise ValueError("Use the budgeted local supervisor")
    p=protocol()
    provisional=ANALYSIS/"G1_provisional.json"
    if not list((RUN/"jobs").glob("g1.a*/SEALED.json")):
        raise RuntimeError("The primary gate inputs must have completed first")
    evidence=read(provisional)
    for path,digest in evidence["inputs"].items():
        if sha(REPO/path)!=digest:
            raise ValueError(f"Changed evidence: {path}")
    data={n:read(ANALYSIS/(n+".json")) for n in ("development","census","sensitivity","holdout")}
    manifest=read(DESIGN/"manifest.json")
    out={}
    for suite in p["source"]["suites"]:
        desc=manifest["suites"][suite]; c=data["census"]["suites"][suite]
        h=data["holdout"]["suites"][suite]
        rr=data["sensitivity"]["suites"][suite]["resplits"]
        rv=c["full_population_diagnostic"]["reversals"]
        loo=c["full_population_diagnostic"]["leave_one_name_group_out"]
        shift=c["full_population_diagnostic"]["transfer"]["cyclic_derangement"]
        g=c["remaining_census_gain"]
        total=desc["total_rows"];eligible=sum(desc["task_counts_before_eligibility"][t] for t in desc["tasks"])
        out[suite]=dict(source_items=total,eligible_items=eligible,
            discarded_or_ineligible=total-eligible,discarded_fraction=(total-eligible)/total,
            discovery_items_each=len(desc["tasks"])*p["split"]["A"],h_items=len(desc["tasks"])*p["split"]["H"],
            remaining_items=sum(desc["N_remaining"]),resplits=len(rr),
            resplit_census={f:float(z) for f,z in zip(("minimum","median","maximum"),np.quantile([r["residual_census"] for r in rr],[0,.5,1]),strict=True)},
            resplit_optimism={f:float(z) for f,z in zip(("minimum","median","maximum"),np.quantile([r["optimism"] for r in rr],[0,.5,1]),strict=True)},
            leave_group_census_min=min(r["transfer"]["primary"] for r in loo.values()),
            leave_group_census_max=max(r["transfer"]["primary"] for r in loo.values()),
            census_minus_cyclic=g-shift,realized_fraction=g/evidence["suites"][suite]["apparent"],
            census_repeat_given_discovery=rv["paired_same_endpoint"]["any"]/rv["discovery"]["any"],
            census_direction_repeat_given_discovery=rv["paired_same_endpoint_and_direction"]/rv["discovery"]["any"],
            H_repeat_given_discovery=h["controls"]["reversals"]["paired_same_endpoint"]["any"]/rv["discovery"]["any"])
    files=[provisional,DESIGN/"manifest.json",*[ANALYSIS/(n+".json") for n in data]]
    write(ANALYSIS/"report_statistics.json",dict(suites=out,
          sources={relative(f):sha(f) for f in files},scope="Descriptive functions of preregistered outputs; resplits share cases."),immutable=True)


if __name__=="__main__":
    main()
