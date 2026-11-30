"""Record the prospective input, code and sequential data-release boundaries."""
import argparse
from pathlib import Path
from study import ANALYSIS, DESIGN, LEDGER, RAW, REPO, RUN, STATE, WS, log, now, protocol, read, relative, sha, write


def finished(stage):
    hits=list((RUN/"jobs").glob(stage+".a*/SEALED.json"))
    if len(hits)!=1:raise ValueError(f"Expected exactly one sealed {stage} run")
    return hits[0]


def lock(kind):
    p=protocol()
    if kind=="inputs":
        finished("design")
        target=DESIGN/"INPUT_LOCK.json"
        paths=[DESIGN/n for n in ("manifest.json","items.json")]
        files={q.name:sha(q) for q in paths}
    elif kind=="roles":
        finished("roles")
        target=DESIGN/"ROLE_LOCK.json"
        files={relative(RAW/"SEALED.json"):sha(RAW/"SEALED.json")}
    elif kind=="code":
        target=DESIGN/"CODE_LOCK.json"
        names=("ingest.py","study.py","job.py","pipeline.py","statistics_core.py","diagnostics.py","controls.py","admin.py")
        files={relative(WS/"src"/n):sha(WS/"src"/n) for n in names}
    elif kind=="witness":
        finished("fit")
        target=DESIGN/"WITNESS_LOCK.json"
        paths=[ANALYSIS/"development.json",*[ANALYSIS/(s+".weights.npz") for s in p["source"]["suites"]]]
        files={relative(q):sha(q) for q in paths}
    else:
        finished("holdout")
        target=DESIGN/"HOLDOUT_LOCK.json"
        files={relative(ANALYSIS/"holdout.json"):sha(ANALYSIS/"holdout.json")}
    if target.exists():
        if read(target)["files"]!=files or sha(target) not in LEDGER.read_text():
            raise ValueError("Refuse to replace an existing lock")
        return
    if kind=="code":
        for path,digest in files.items():
            archive=DESIGN/"code"/digest/Path(path).name
            archive.parent.mkdir(parents=True,exist_ok=True)
            if not archive.exists():
                with archive.open("xb") as f:f.write((REPO/path).read_bytes())
            if sha(archive)!=digest:raise ValueError("Source archive integrity")
    receipt = dict(kind=kind,utc=now().isoformat(),prereg_sha256=sha(WS/"PREREG_GATES.json"),files=files)
    if kind == "inputs":
        receipt.update(manifest_sha256=files["manifest.json"], items_sha256=files["items.json"])
    write(target,receipt,immutable=True)
    log(kind+" · FROZEN",[relative(target)+" SHA-256 "+sha(target),"Underlying files and their digests appear in this lock receipt."])
    print(kind,sha(target))


def decide(name):
    protocol()
    s=read(STATE)
    if s["gates"][name] is not None:raise ValueError("Gate already recorded")
    if name=="G0":
        finished("g0");e=ANALYSIS/"G0.json";verdict=read(e)["verdict"];audit=None
    else:
        finished("g1");e=ANALYSIS/"G1_provisional.json";verdict=read(e)["computed_verdict"]
        audit=RUN/"audit/G1.json";data=read(audit)
        if data.get("agree") is not True or data.get("verdict")!=verdict or data.get("evidence_sha256")!=sha(e):
            raise ValueError("The independent audit must agree with these exact bytes")
    info=dict(verdict=verdict,path=relative(e),sha256=sha(e),time=now().isoformat(),
              audit=relative(audit) if audit else None,audit_sha256=sha(audit) if audit else None)
    log(name+" · "+verdict,[relative(e)+" SHA-256 "+info["sha256"],
        "Independent audit "+relative(audit)+" SHA-256 "+sha(audit) if audit else "Original raw probes and prespecified positive and negative controls checked.",
        "Action: "+("freeze development witnesses" if name=="G0" and verdict=="PASS" else
                      "publish the final study and paper outline" if verdict=="PASS" else "seal the kill report and start the next candidate")])
    s["gates"][name]=info
    if verdict!="PASS":
        s["phase"]="stopped";s["status"]=verdict;s["next_action"]="Archive KILL_REPORT and start "+s["next_candidate_on_kill"]
    else:
        s["phase"]="confirmed" if name=="G1" else "fit"
        s["next_action"]="Publish and verify final package" if name=="G1" else "Run fit and freeze its exact witnesses before H access"
    write(STATE,s);print(name,verdict,sha(e))


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("action",choices=["lock","decide"]);parser.add_argument("key")
    a=parser.parse_args()
    if a.action=="lock":
        if a.key not in ("inputs","roles","code","witness","holdout"):raise ValueError("Unknown freeze")
        lock(a.key)
    else:
        if a.key not in ("G0","G1"):raise ValueError("Unknown gate")
        decide(a.key)
