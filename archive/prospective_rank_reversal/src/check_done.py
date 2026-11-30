"""Verify that the prospective test ended on the registered, audited branch."""
from datetime import datetime
import fcntl
import json
import re
import sys

from study import DESIGN, DISC, EVAL, LEDGER, REPO, RUN, STATE, WS, job_receipt, library, protocol, read, sha


def require(x,why):
    if not x:raise ValueError(why)


def check():
    cfg=protocol();s=read(STATE);ledger=LEDGER.read_text()
    require(s["running"] is None and not (RUN/"GPU_ACTIVE.json").exists(),"A supervisor remains active")
    with (RUN/".local_device.flock").open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(lock,fcntl.LOCK_UN)
    rr=read(EVAL/"results.json");aa=read(RUN/"audit/G1.json")
    require(s["gates"]["G0"]["verdict"]=="PASS" and s["gates"]["G1"]["verdict"]==rr["verdict"]==aa["verdict"],"Gate state")
    require(aa["agree"] is True and not aa["discrepancies"] and aa["evidence_sha256"]==sha(EVAL/"results.json")
            and aa["predictions_sha256"]==rr["predictions_sha256"]==sha(DISC/"predictions_frozen.json"),"Independent signoff")
    for gate in s["gates"].values():
        require(sha(REPO/gate["path"])==gate["sha256"] and gate["sha256"] in ledger,"Unregistered gate")
    require(sha(RUN/"audit/G1.json")==s["gates"]["G1"]["audit_sha256"] and sha(RUN/"audit/G1.json") in ledger,"Audit binding")
    require(s["prereg_sha256"]==sha(DESIGN/"prereg.frozen.json")==sha(WS/"PREREG_GATES.json"),"Changed preregistration")
    records={}
    for name in ("archive","cohort","g0","predict","evaluate","descriptions","audit"):
        records[name]=read(job_receipt(name))
    for name in ("archive","cohort","code","predictions"):
        p=DESIGN/(name+"_lock.json")
        require(sha(p) in ledger,"Unsigned "+name)
        for f,d in read(p)["files"].items():require(sha(REPO/f)==d,"Changed signed input "+f)
    times=[read(DESIGN/"prereg_receipt.json")["utc"],records["archive"]["started_utc"],records["archive"]["ended_utc"],
           read(DESIGN/"archive_lock.json")["utc"],records["cohort"]["started_utc"],records["cohort"]["ended_utc"],
           read(DESIGN/"cohort_lock.json")["utc"],read(DESIGN/"code_lock.json")["utc"],records["g0"]["started_utc"],records["g0"]["ended_utc"],
           s["gates"]["G0"]["utc"],records["predict"]["started_utc"],records["predict"]["ended_utc"],
           read(DESIGN/"predictions_lock.json")["utc"],records["evaluate"]["started_utc"],records["evaluate"]["ended_utc"],
           records["audit"]["started_utc"],records["audit"]["ended_utc"],s["gates"]["G1"]["utc"]]
    require(times==sorted(times),"Broken study chronology")
    for key,file in (("truth_sha256","truth.json"),("outcomes_sha256","pair_outcomes.csv"),("bootstrap_sha256","bootstrap_counts.json")):
        require(sha(EVAL/file)==rr[key],"Changed evaluation rows")
    def input_check(obj):
        if isinstance(obj,list):
            for o in obj:input_check(o)
        if isinstance(obj,dict):
            if "file" in obj and "sha256" in obj:require(sha(REPO/obj["file"])==obj["sha256"],"Changed source "+obj["file"])
            for o in obj.values():input_check(o)
    input_check(read(DESIGN/"external_sources.json"))
    for path,h in read(DESIGN/"G0.json")["role_archives"].items():require(sha(REPO/path)==h,"Discovery archive changed")
    all_jobs=[]
    for j in (RUN/"jobs").glob("*.a*/job.json"):
        end=[f for f in [j.parent/"SEALED.json",j.parent/"FAILED.json"] if f.is_file()]
        require(len(end)==1 and sha(end[0]) in ledger,"Open or unregistered job")
        rec=read(end[0]);all_jobs.append(rec)
        require(rec["child_reaped"] and rec["attempt"]<=cfg["budget"]["max_execution_attempts_per_job"],"Job ownership/attempt cap")
        require(rec["wall_seconds"]<=cfg["budget"]["max_per_job_seconds"] and rec["peak_rss_bytes"]<=cfg["budget"]["max_rss_gib"]*2**30,"Process limits")
        for f,h in rec["sources"].items():require(sha(REPO/f)==h,"Runner changed after use")
    all_jobs.sort(key=lambda x:x["started_utc"])
    require(all(b["started_utc"]>=a["ended_utc"] for a,b in zip(all_jobs,all_jobs[1:])),"Overlapping jobs")
    wall=sum(j["wall_seconds"] for j in all_jobs)
    require(abs(wall-s["cumulative_job_wall_seconds"])<1e-6 and wall<=cfg["budget"]["max_cumulative_job_wall_seconds"]
            and times[-1]<=s["deadline_utc"] and s["budget"]==cfg["budget"],"Budget accounting")
    require(sum(p.stat().st_size for p in RUN.rglob("*") if p.is_file())<=cfg["budget"]["max_new_storage_gib"]*2**30,"Disk")
    claims=library("claims_tools").verify(WS/"claims.json")
    require(sha(WS/"claims.json")==sha(DESIGN/"DELIVERY_claims.json") and claims["passed"],"Claims binding")
    for q in ("KILL_REPORT.md","FINAL_REPORT.md","PAPER_SECTION.md","RESEARCH_PLAN.md"):
        p=WS/q
        for target in re.findall(r'\]\(([^)\s]+)\)',p.read_text()):
            if not target.startswith(("https://","http://","#")):require((p.parent/target).resolve().exists(),"Missing link "+target)
    for gate in ("G0","G1"):require(len((WS/"status"/(gate+".md")).read_text().strip().splitlines())==5,"Gate status")
    if s["status"] in ("KILL_G1","COMPLETE"):
        for f,h in s["deliverables"].items():require(sha(REPO/f)==h and h in ledger,"Unsigned final file")
    return dict(passed=True,scientific_verdict=rr["verdict"],independently_agreed=True,typed_claims=claims["checked_claims"],
                reports_checked=claims["checked_reports"],completed_scientific_and_audit_jobs=len(records),total_attempts=len(all_jobs),
                all_children_reaped=True,device_lock_released=True,forecasts_preceded_holdout=True,
                cumulative_supervised_wall_seconds=wall)


if __name__=="__main__":
    try:print(json.dumps(check(),ensure_ascii=False))
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(json.dumps(dict(passed=False,error=str(exc)),ensure_ascii=False));sys.exit(1)
