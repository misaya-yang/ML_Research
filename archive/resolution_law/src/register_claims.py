"""Register facts by resolving their source fields; reject conflicting repeated claim IDs."""
import json
from pathlib import Path
from run_state import guard,ledger,save


def field(data,key):
    for token in key.split("."):
        data=data[int(token)] if isinstance(data,list) else data[token]
    return data


def register(cid,source,key,report,sentence):
    path=guard.WS/"claims.json"
    current=json.loads(path.read_text()) if path.exists() else []
    value=field(json.loads(source.read_text()),key)
    if sentence not in report.read_text():
        raise ValueError("Claim wording does not appear in the report")
    claim=dict(id=cid,value=value,source=str(source.relative_to(guard.REPO)),key=key,tol=0,
               report=str(report.relative_to(guard.REPO)),text=sentence)
    old=[c for c in current if c["id"]==cid]
    if old and old!=[claim]: raise ValueError(f"Conflicting claim {cid}")
    if not old:
        current.append(claim)
        save(path,current)


def theory_ledger():
    source=guard.RUNS/"analysis/theory/exact.json"
    facts=json.loads(source.read_text())
    templates=[
        ("theory_random_trees","core.instances","The core exact check enumerated {} independent seeded trees."),
        ("theory_core_error","core.max_abs_error","The maximum absolute core identity discrepancy was {}."),
        ("theory_bound_hits","core.coupling_violations","The two-lane covariance ceiling had {} violations."),
        ("theory_extended_cases","extended.instances","The extended check evaluated {} synthetic instances."),
        ("theory_extended_error","extended.max_abs_error","The maximum extended discrepancy was {} in the production checker."),
    ]
    sentences=[fmt.format(field(facts,key)) for cid,key,fmt in templates]
    proof=guard.REPO/"theory/proofs/resolution_law.md"
    if "Theory · VERIFIED" not in guard.LEDGER.read_text():
        ledger("Theory · VERIFIED",[str(proof.relative_to(guard.REPO))+" sha256 "+guard.sha256_file(proof),
               "receipts: "+str(source.relative_to(guard.REPO))+" and reviews/redteam/T1.md through T10.md",*sentences,
               "The finite-success branching threshold, fixed-marginal coupling optimum, multistage selection bound and conditional allocator guarantee are stated with their hypotheses."])
    for (cid,key,_),sentence in zip(templates,sentences):
        register(cid,source,key,guard.LEDGER,sentence)


if __name__=="__main__":
    theory_ledger()
