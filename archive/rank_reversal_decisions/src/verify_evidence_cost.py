"""Post-outcome proof of an order-independent evidence cost for actual positive calls."""
from fractions import Fraction
import numpy as np
from certificate import certify
from evidence_floor import evidence_floor
from study import WAVE, finished, read, require_stage, sha, write


def serial(v):
    if isinstance(v,Fraction):return str(v)
    if isinstance(v,dict):return {k:serial(x) for k,x in v.items()}
    if isinstance(v,(tuple,list)):return [serial(x) for x in v]
    return v


def run():
    require_stage("evidencecost");finished("waveeval");finished("audit")
    f=read(WAVE/"forecast.json");tr=read(WAVE/"truth.json")["rows"]
    quality=read(WAVE/"quality.json")
    if quality["npz_sha256"]!=sha(WAVE/"target.npz"):raise ValueError("Census changed")
    with np.load(WAVE/"target.npz",allow_pickle=False) as z:H=[z[n] for n in sorted(z.files)]
    ids=quality["kept_ids"];examples=[]
    for rank,i in enumerate(f["selected"][f["primary"]],1):
        if not tr[i]["truth"]:continue
        r=f["rows"][i];s=r["direction"];weights=[Fraction(w) for w in r["weights"]]
        ds=[[s*(Fraction.from_float(float(y[r["left"]]))-Fraction.from_float(float(y[r["right"]]))) for y in task] for task in H]
        v=evidence_floor(ds,weights); checked=[[] for _ in f["tasks"]]
        for t,j in v["verified_witness"]:checked[t].append(j)
        q=certify([len(y) for y in H],[len(x) for x in checked],
                  [sum((ds[t][j] for j in jj),Fraction()) for t,jj in enumerate(checked)],weights)
        if q["status"]!="certified":raise ValueError("Claimed witness does not certify")
        kept={task:[ids[task][j] for j in checked[t]] for t,task in enumerate(f["tasks"])}
        examples.append(dict(rank=rank,row=i,lower=v["min_verified_lower"],upper=v["min_verified_upper"],
            attained=v["exact"],verified_ids=kept,total_questions=sum(len(y) for y in H),proof=serial(v)))
    write(WAVE/"evidence_cost.json",dict(scope="Post-hoc lower bound over any verification order on each individual realized true alert; feasible verifying subsets use hindsight. No future-label forecasting credit.",
          true_alerts=examples,lower_bounds=[x["lower"] for x in examples],upper_bounds=[x["upper"] for x in examples],
          exact_optima=sum(x["attained"] for x in examples),max_lower=max((x["lower"] for x in examples),default=None),
          min_lower=min((x["lower"] for x in examples),default=None),all_witnesses_checked=True,
          forecast_sha256=sha(WAVE/"forecast.json"),truth_sha256=sha(WAVE/"truth.json")),immutable=True)


if __name__=="__main__":run()
