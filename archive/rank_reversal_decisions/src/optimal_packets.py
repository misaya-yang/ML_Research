"""Create checkable, smallest evidence packets for the empirically confirmed alerts."""
from fractions import Fraction
import numpy as np
from certificate import certify
from minimum_verification import minimum_verification
from study import WAVE, finished, read, require_stage, sha, write


def main():
    require_stage("optimalpackets");finished("evidencecost")
    d=read(WAVE/"forecast.json");first=read(WAVE/"evidence_cost.json")["true_alerts"]
    qq=read(WAVE/"quality.json");ids=qq["kept_ids"]
    if sha(WAVE/"target.npz")!=qq["npz_sha256"]:raise ValueError("Target signature")
    with np.load(WAVE/"target.npz",allow_pickle=False) as z:H=[z[k] for k in sorted(z.files)]
    packets=[]
    for row in first:
        ix=row["row"];r=d["rows"][ix];s=r["direction"];w=[Fraction(v) for v in r["weights"]]
        diffs=[[s*(Fraction.from_float(float(z[r["left"]]))-Fraction.from_float(float(z[r["right"]]))) for z in x] for x in H]
        opt=minimum_verification(diffs,w);selected=[[] for _ in H]
        for t,j in opt["verified_witness"]:selected[t].append(j)
        input_data=dict(total_counts=[len(z) for z in H],verified_counts=[len(jj) for jj in selected],
                        verified_sums=[str(sum((diffs[t][j] for j in jj),Fraction())) for t,jj in enumerate(selected)],
                        weights=r["weights"])
        dec=certify(**input_data)
        if dec["status"]!="certified" or not row["lower"]<=opt["min_verified_lower"]<=opt["min_verified_upper"]<=row["upper"]:
            raise ValueError("Invalid verification packet")
        packets.append(dict(rank=row["rank"],row=ix,lower=opt["min_verified_lower"],upper=opt["min_verified_upper"],
             exact=opt["exact"],solver=opt["closure"],frontier_peak=opt["peak_frontier"],
             question_ids={t:[ids[t][j] for j in selected[k]] for k,t in enumerate(d["tasks"])},certificate_input=input_data,
             worst_uniform_gap=str(opt["worst_uniform"]),worst_weighted_gap=str(opt["worst_weighted"])))
    write(WAVE/"minimum_packets.json",dict(calls=packets,exact_count=sum(x["exact"] for x in packets),
            min_lower=min(x["lower"] for x in packets),max_lower=max(x["lower"] for x in packets),
            total_target=sum(len(z) for z in H),source_bound_sha256=sha(WAVE/"evidence_cost.json"),
            measurement="Hindsight minimal verification subsets, verified for each confirmed call separately. They are not a zero-look predictor or proof that an online policy can pick these exact subsets."),immutable=True)


if __name__=="__main__":main()
