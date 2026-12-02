"""Recover the original numerical denominator and replace the censored CFTP numerator."""

import csv
import hashlib
import json
import math
from collections import Counter
from decimal import Decimal, localcontext, ROUND_CEILING, ROUND_FLOOR
from pathlib import Path
import statistics
import sys
import time

from cftp_cost import certified_cost
from general_classes import certified_general

SOURCE = Path(__file__).resolve().parents[2]/"a1-colab-premium-20261202"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decimal_endpoint(x, upper=False, digits=12):
    with localcontext() as ctx:
        ctx.prec = digits+24
        ctx.rounding = ROUND_CEILING if upper else ROUND_FLOOR
        return str((Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-digits)))


def pair_decimal(pair):
    return [decimal_endpoint(pair[0]),decimal_endpoint(pair[1],True)]


def summarize_law(table, previous, block_counts):
    counts = table["counts"]
    if len(set(counts))<=2:
        mu,blocks,call_bounds,slack=certified_cost(counts)
        mode="integer transitions and fraction-free block solves"
        cert={"max_scaled_residual_slack":slack,"time_scale":10**20}
    else:
        mu,blocks,call_bounds,cert=certified_general(counts)
        mode="downward-rounded integer tensor transitions and integer Bellman residual bounds"
    old_mu=previous["cftp"]/statistics.mean(block_counts)
    assert math.isclose(float(mu),old_mu,rel_tol=5e-11)
    se=old_mu*statistics.stdev(block_counts)/math.sqrt(len(block_counts))
    early,progressive,tail=(previous[x] for x in ("early","progressive","dyadic_cost_tail_bound"))
    l_orig,u_orig=previous["ratio_numerical95_with_tail"]
    old_lnum=max(0,min(early,previous["cftp"]-1.96*se))
    old_unum=min(early,(previous["cftp"]+1.96*se)/(1-previous["cap_tail_bound"]))
    pse=(old_lnum/l_orig-progressive-tail)/1.96
    pse2=(progressive-old_unum/u_orig)/1.96
    assert math.isclose(pse,pse2,rel_tol=1e-7,abs_tol=1e-10) and pse>0
    lnum,unum=[min(early,float(x)) for x in call_bounds]
    point=(lnum+unum)/(2*progressive)
    l=lnum/(progressive+1.96*pse+tail)
    u=unum/(progressive-1.96*pse)
    # The smallest point estimate in the certified numerator interval is
    # conservative in the denominator of the reported relative half-width.
    width=(u-l)/(2*(lnum/progressive))
    raw=tuple(x*64/table["valid"] for x in call_bounds)
    return {"pid":table["pid"],"valid":table["valid"],"multiplicity_of_positive_counts":
            dict(sorted(Counter(counts).items())),"k":8,"method":mode,"certificate":cert,
            "E_block_length":str(mu),"E_blocks":pair_decimal(blocks),
            "E_effective_calls":pair_decimal(call_bounds),"E_raw_calls":pair_decimal(raw),
            "old_cftp":previous["cftp"],"old_censored":previous["cftp_censored"],
            "unchanged_progressive":progressive,"recovered_progressive_se":pse,
            "unchanged_progressive_tail":tail,"unchanged_rejection":early,
            "R_midpoint":point,"R_point_estimate_numerator_bracket":[lnum/progressive,unum/progressive],
            "ratio_numerical95_with_tail":[l,u],"relative_halfwidth_upper":width,
            "passes_3pct_precision":width<=.03,"old_relative_halfwidth":previous["relative_halfwidth"],
            "old_pass":previous["passes_3pct_precision"]}


def main():
    # No model responses, model execution or new random simulations are used.
    laws=SOURCE/"pilot-accuracy-qwen7b/law_counts.json"
    prior=SOURCE/"pilot-cost/summary.json"
    sample=SOURCE/"pilot-cost/cftp_samples.csv"
    old=json.loads(prior.read_text())
    panel=json.loads(laws.read_text())
    assert sha(laws)==old["input_sha256"]
    streams=[[] for _ in panel];censored=[0]*len(panel)
    with sample.open() as f:
        for row in csv.DictReader(f):
            j=(int(row["task"])-12)%len(panel)
            streams[j].append(int(row["blocks"]))
            censored[j]+=int(row["censored"])
    result=[]
    for j,(law,report,stream) in enumerate(zip(panel,old["per_problem"],streams)):
        assert law["pid"]==report["pid"] and len(stream)==2304 and censored[j]==report["cftp_censored"]
        start=time.monotonic()
        result.append(summarize_law(law,report,stream))
        print(f'{j+1:2d} {law["pid"]} {result[-1]["relative_halfwidth_upper"]:.4%} {time.monotonic()-start:.2f}s',
              file=sys.stderr,flush=True)
    values=[x["R_midpoint"] for x in result]
    output={"sources_sha256":{f.name:sha(f) for f in (laws,prior,sample)},"k":8,
            "documents":len(result),"original_precision_passes":old["precision_passes"],
            "precision_passes":sum(x["passes_3pct_precision"] for x in result),
            "median_R_midpoint":statistics.median(values),
            "median_R_numerator_bracket":[statistics.median(x["R_point_estimate_numerator_bracket"][i]
                                                             for x in result) for i in (0,1)],
            "median_R_pointwise_numeric_endpoints":[statistics.median(x["ratio_numerical95_with_tail"][i]
                                                                     for x in result) for i in (0,1)],
            "above_1p5":sum(x>1.5 for x in values),
            "min_lower_numeric_endpoint":min(x["ratio_numerical95_with_tail"][0] for x in result),
            "per_problem":result}
    print(json.dumps(output,indent=2))


if __name__=="__main__":
    main()
