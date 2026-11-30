"""Post-hoc robustness check of the original seven-document Monte Carlo interval."""

import csv
import json
from math import floor
import random
import statistics
import time
from run import Budget, OUT, peak_mib

SEED = 2026112704
RESAMPLES = 8192
LOCKED_IDS = (81,160,194,217,233,236,333)


def percentile(xs, probability):
    # Hyndman-Fan 7, linear interpolation between ordered statistics.
    pos = (len(xs)-1)*probability
    i = floor(pos)
    fraction = pos-i
    return xs[i]+fraction*(xs[min(i+1,len(xs)-1)]-xs[i])


def main():
    budget=Budget(guard_mib=72)
    grouped={doc: [] for doc in LOCKED_IDS}
    with (OUT/"real_trials.csv").open() as f:
        for row in csv.DictReader(f):
            grouped[int(row["doc"])].append(int(row["total_calls"]))
    assert all(len(x)==32 for x in grouped.values())
    primary=json.loads((OUT/"real_summary.json").read_text())
    floor_mean=primary["macro"]["balanced_floor"]
    rng=random.Random(SEED)
    scale=len(grouped)*32*floor_mean
    stat=[]
    for _ in range(RESAMPLES):
        # Separate draws within each fixed document; document weights remain equal.
        count=sum(sum(rng.choices(grouped[doc],k=32)) for doc in LOCKED_IDS)
        stat.append(count/scale)
        budget.tick()
    stat.sort()
    point=sum(map(sum,grouped.values()))/scale
    assert abs(point-primary["contrasts"]["balanced_floor"]["new_over_reference"])<1e-12
    interval=[percentile(stat,.025),percentile(stat,.975)]
    budget.tick(force=True)
    cpu,wall=time.process_time()-budget.start_cpu,time.monotonic()-budget.start_wall
    result={"analysis":"post-hoc robustness, fixed seven documents, within-document nonparametric bootstrap",
            "seed":SEED,"resamples":RESAMPLES,"queries":0,"existing_outputs":224,
            "fixed_doc_ids":LOCKED_IDS,"sampled_with_replacement_per_doc":32,
            "statistic":"macro mean total queries divided by macro analytic balanced floor",
            "point":point,"original_t_interval":primary["contrasts"]["balanced_floor"]["ratio_ci95"],
            "percentile_95_hyndman_fan_7":interval,"includes_one":interval[0]<=1<=interval[1],
            "sd_bootstrap":statistics.stdev(stat),"wall_seconds":wall,"cpu_seconds":cpu,
            "cpu_percent_one_core":100*cpu/wall,"peak_rss_mib":peak_mib()}
    (OUT/"fixed_panel_bootstrap.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
