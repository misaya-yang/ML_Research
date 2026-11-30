"""Build the practical budget readout and example, without reselecting any alerts."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from decision import original
from study import CAP, DESIGN, OLD, RUN, WAVE, WS, finished, protocol, read, relative, require_stage, sha, write


def readout():
    require_stage("readout");finished("audit");finished("capacity")
    cfg=protocol();f=read(WAVE/"forecast.json");pre=read(WAVE/"before_reveal.json")
    if pre["forecast_sha256"]!=sha(WAVE/"forecast.json"):raise ValueError("Pre-reveal readout differs")
    tr=read(WAVE/"truth.json")["rows"];ad=read(WAVE/"adjudication.json")
    y=[row["truth"] for row in tr]
    k=len(pre["prefix_indices"]);fitted=f["selected"][f["primary"]]
    if fitted[:k]!=pre["prefix_indices"]:raise ValueError("Not the actual precommitted model-implied prefix")
    smaller={name:original.confusion(y,ix[:k]) for name,ix in f["selected"].items()}
    examples=[]
    for rank,i in enumerate(fitted,1):
        a=f["rows"][i];l,r=f["models"][a["left"]],f["models"][a["right"]];s=a["direction"]
        winner,other=(l,r) if s==1 else (r,l)
        examples.append(dict(row=i,rank=rank,overtaker=winner,opponent=other,model_probability=a["scores"][f["primary"]],
                             weights=a["weights"],uniform_margin=s*tr[i]["uniform_gap"],weighted_margin=s*tr[i]["weighted_gap"],
                             actual_strict_flip=tr[i]["truth"],first_exact_prefix=ad["calls"][rank-1]["first_questions"]))
    readout_doc=dict(full_budget=f["alert_budget"],smaller_budget=k,empirical_power_predecision_sha=sha(WAVE/"before_reveal.json"),
                      smaller_budget_comparators=smaller,best_simple_prefix_hits=max(x["tp"] for n,x in smaller.items() if n!=f["primary"]),
                      registered_equal_K=read(WAVE/"results.json")["metrics"],examples=examples,
                      caution="The smaller budget was determined and hashed before looking at the new scores. It is a model-based operating readout, not a substitute for fixed-K validation.")
    write(WAVE/"decision_readout.json",readout_doc,immutable=True)
    caps=read(CAP/"capacity.json")
    oldf=read(OLD/"discovery/predictions_frozen.json");old_lists=oldf["selected"]
    summary={}
    for world,entries in caps["worlds"].items():
        summary[world]={}
        for scale,c in entries.items():
            n=cfg["capacity"]["confirmation_draws"];K=c["K"]
            lo=np.asarray(c["checked_events"],dtype=int);hi=np.asarray(c["possible_events"],dtype=int)
            if np.any(hi<lo):raise ValueError("Floating-point event envelope failed")
            all_ix=dict(old_lists,joint_empirical_oracle_estimate=c["maximizing_discovery_rows"])
            ranges={key:[float(lo[ix].sum()/(K*n)),float(hi[ix].sum()/(K*n))] for key,ix in all_ix.items()}
            previous=ranges["heldout_increment"];best=ranges["joint_empirical_oracle_estimate"]
            summary[world][scale]=dict(target_rows=c["future_questions"],oracle_precision_MC_band=c["oracle_expected_precision_mc_band"],
                 oracle_expected_hits_MC_band=c["oracle_expected_hits_mc_band"],estimated_rate_numerical_envelopes=ranges,
                 expected_extra_hits_sample_envelope=[K*(best[0]-previous[1]),K*(best[1]-previous[0])])
    write(CAP/"planning_table.json",dict(worlds=summary,raw_sha256=sha(CAP/"capacity.json"),
          simultaneous_mc_coverage=caps["family_coverage"],K=oldf["alert_budget"],
          scope="Numerical point readouts are empirical simulation averages with possible/definite envelopes. Only the optimal-precision band includes sampling uncertainty of these Monte Carlo draws. Neither bound covers the choice of real-world distribution."),immutable=True)
    archive={k:[] for k in ("A","B")}
    for k in archive:
        with np.load(WAVE/(k+".npz"),allow_pickle=False) as z:archive[k]=[z[x].tolist() for x in sorted(z.files)]
    file=WAVE/"forecast_input.json"
    write(file,dict(models=f["models"],tasks=f["tasks"],A=archive["A"],B=archive["B"],
                    future_sizes=f["planned_holdout_sizes"],K=f["alert_budget"]),immutable=True)
    first=ad["calls"][0];row=f["rows"][first["row"]];sizes=read(WAVE/"results.json")["target_task_sizes"]
    common=dict(total_counts=sizes,weights=row["weights"])
    write(WAVE/"pair_before.json",dict(**common,verified_counts=[0]*len(sizes),verified_sums=["0"]*len(sizes)),immutable=True)
    write(WAVE/"pair_verified.json",dict(**common,verified_counts=first["task_rows"],verified_sums=first["sum_at_decision"]),immutable=True)
    with tempfile.TemporaryDirectory(dir=RUN) as cache:
        gt=Path(cache)/"output.json"
        subprocess.run([sys.executable,"-B",str(WS/"src/decision.py"),str(file),"--output",str(gt)],check=True,capture_output=True)
        again=read(gt)
        require_equal=("rows","selected","estimation","models","tasks","draws","seed")
        if any(f[x]!=again[x] for x in require_equal):raise ValueError("The application CLI did not reproduce the frozen forecast")
        decisions={}
        for name in ("pair_before","pair_verified"):
            z=subprocess.run([sys.executable,"-B",str(WS/"src/certificate.py"),str(WAVE/(name+".json"))],capture_output=True,text=True,check=True)
            decisions[name]=json.loads(z.stdout)
        if decisions["pair_before"]["status"]!="undetermined" or decisions["pair_verified"]["status"]!=first["status"]:
            raise ValueError("The certificate CLI did not reproduce stage evidence")
        op=subprocess.run([sys.executable,"-B",str(WS/"src/operating_point.py"),str(gt),"--precision",str(pre["required_precision"])],
                          check=True,capture_output=True,text=True)
        op_data=json.loads(op.stdout)
        if any(pre[key]!=val for key,val in op_data.items()):raise ValueError("Pre-reveal operating point not reproduced")
    write(DESIGN/"application_check.json",dict(forecast_cli_matches=True,operating_cli_matches=True,certificate_states=decisions,
                 input_sha256=sha(file),forecast_sha256=sha(WAVE/"forecast.json"),points_checked=len(f["rows"]),
                 source_files={name:sha(WS/"src"/name) for name in ("decision.py","certificate.py","operating_point.py")}),immutable=True)


if __name__=="__main__":readout()
