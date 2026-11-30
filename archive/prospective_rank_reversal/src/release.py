"""Freeze actual source manifests, code, discovery predictions, and gate verdicts."""
import argparse
from pathlib import Path

from study import DESIGN, DISC, EVAL, LEDGER, REPO, RUN, STATE, WS, job_receipt, log, now, protocol, read, relative, sha, write


def lock(name):
    protocol()
    if name=="archive":
        job_receipt("archive")
        files=[DESIGN/"external_sources.json",DESIGN/"questions.json",DESIGN/"source_provenance.json"]
    elif name=="cohort":
        job_receipt("cohort")
        files=[DESIGN/"cohort.json",DESIGN/"archive_lock.json"]
    elif name=="code":
        files=[WS/"src"/(n+".py") for n in ("study","historical","cohort","source","forecast","roles","pipeline","release","job","resample")]
        files.append(RUN/"audit/code_review_final.json")
    elif name=="predictions":
        job_receipt("predict")
        files=[DISC/"predictions_frozen.json",DISC/"shortlist.csv",DISC/"all_forecasts.csv",DESIGN/"code_lock.json"]
    else:raise ValueError(name)
    target=DESIGN/(name+"_lock.json");hashes={relative(f):sha(f) for f in files}
    if target.exists():
        if read(target)["files"]!=hashes or sha(target) not in LEDGER.read_text():raise ValueError("Cannot change a registered lock")
        return
    write(target,dict(name=name,utc=now().isoformat(),prereg_sha256=sha(WS/"PREREG_GATES.json"),files=hashes),immutable=True)
    log(name+" FROZEN",[relative(target)+" SHA-256 "+sha(target),*[f+" SHA-256 "+h for f,h in hashes.items()]])
    print(name,sha(target))


def decide(gate):
    protocol();s=read(STATE)
    if s["running"] is not None or s["gates"][gate] is not None:raise ValueError("Gate not ready")
    if gate=="G0":
        job_receipt("g0");p=DESIGN/"G0.json";v=read(p)["verdict"];extras=[]
    else:
        job_receipt("evaluate");job_receipt("audit")
        p=EVAL/"results.json";v=read(p)["verdict"];a=RUN/"audit/G1.json";r=read(a)
        if r["agree"] is not True or r["verdict"]!=v or r["evidence_sha256"]!=sha(p) or r["predictions_sha256"]!=sha(DISC/"predictions_frozen.json"):
            raise ValueError("Independent audit does not bind these results and exact predictions")
        extras=[a]
    s["gates"][gate]=dict(verdict=v,path=relative(p),sha256=sha(p),utc=now().isoformat(),
                              audit=relative(extras[0]) if extras else None,audit_sha256=sha(extras[0]) if extras else None)
    s["phase"]=("discovery forecasts" if gate=="G0" and v=="PASS" else "write up")
    s["next_action"]=("Predict, then ledger the precise shortlist" if gate=="G0" and v=="PASS" else "Publish the audited result without changing the preregistration")
    write(STATE,s)
    log(gate+" "+v,[relative(x)+" SHA-256 "+sha(x) for x in [p,*extras]])
    print(gate,v,sha(p))


if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("action",choices=("lock","decide"));a.add_argument("name");v=a.parse_args()
    (lock if v.action=="lock" else decide)(v.name)
