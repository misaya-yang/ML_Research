"""Append an evidence-backed decision only after an independent gate agreement."""
import argparse
import json
from run_state import guard,ledger,now,refresh,save
from register_claims import register


def main():
    p=argparse.ArgumentParser()
    p.add_argument("gate",choices=["G0","G1","G2","G3"])
    p.add_argument("--alternatives",required=True)
    p.add_argument("--action",required=True)
    p.add_argument("--phase",required=True)
    p.add_argument("--queue",nargs="*")
    a=p.parse_args()
    evidence=guard.RUNS/f"analysis/gates/{a.gate}.json"
    auditor=guard.RUNS/f"reviews/auditor/{a.gate}.json"
    ev=json.loads(evidence.read_text());audit=json.loads(auditor.read_text())
    assert ev["gate"]==audit["gate"]==a.gate and audit["agree"] is True and ev["verdict"]
    assert ev["prereg_sha256"]==guard.sha256_file(guard.WS/"PREREG_GATES.json")
    if "verdict" in audit:assert audit["verdict"]==ev["verdict"]
    if ev["verdict"].startswith("AMENDED-"):
        assert audit["main_evidence_sha256"]==guard.sha256_file(evidence)
        assert audit["amendments"]==ev["amendments"] and ev["amendments"]
    state=refresh();old=state["gates"][a.gate]
    if old.get("verdict") is not None:raise ValueError("Gate decision already recorded")
    for src in ev["inputs"]:
        if "run_id" in src:
            seal=guard.require_sealed(src["run_id"])[0]
            assert src["rows_sha256"]==seal["rows_sha256"]
    evname=str(evidence.relative_to(guard.REPO));audname=str(auditor.relative_to(guard.REPO))
    observations=[]
    for check in ev["checks"]:
        label=check["name"]+((" ("+check["cell"]+")") if check.get("cell") else "")
        observations.append(f"{label}: observed {check['value']}, criterion {check['threshold']}, passed {check['pass']}.")
    ledger(a.gate+" · "+ev["verdict"],["evidence: "+evname+" sha256 "+guard.sha256_file(evidence),
           "independent raw-row audit: "+audname+" sha256 "+guard.sha256_file(auditor),
           *observations,"alternatives considered: "+a.alternatives,"verdict: "+ev["verdict"],"action: "+a.action])
    for i,sentence in enumerate(observations):
        for field in ("value","threshold","pass"):
            register(f"{a.gate}_check_{i}_{field}",evidence,f"checks.{i}.{field}",guard.LEDGER,sentence)
    state["gates"][a.gate]=dict(verdict=ev["verdict"],evidence=evname,auditor=audname,decided_utc=now(),notes=a.alternatives)
    if ev.get("amendments"):
        state["gates"][a.gate].update(amendments=ev["amendments"],original_evidence=ev["original_evidence"],
                                      original_sha256=ev["original_sha256"])
    state.update(phase=int(a.phase) if a.phase.isdigit() else a.phase,next_action=a.action,last_updated_utc=now())
    if a.queue is not None:state["queue_gpu"]=a.queue
    save(guard.WS/"STATE.json",state)


if __name__=="__main__":main()
