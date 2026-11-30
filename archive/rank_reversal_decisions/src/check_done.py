"""Read-only check of the later-wave study and both runnable decision modes."""
import fcntl
import json
import re
import sys
from study import CAP, DESIGN, FIRST_SRC, LEDGER, REPO, RUN, STATE, WAVE, WS, finished, locked, module, protocol, read, sha


def require(v,why):
    if not v:raise ValueError(why)


def verify():
    cfg=protocol();s=read(STATE)
    require(s["running"] is None and not (RUN/"GPU_ACTIVE.json").exists(),"An owned job is active")
    with (RUN/".local_device.flock").open("rb") as h:
        fcntl.flock(h,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(h,fcntl.LOCK_UN)
    ledger=LEDGER.read_text()
    records={j:read(finished(j)) for j in ("capacity","wavedesign","wavefit","wavejudge","waveeval","audit","readout","evidencecost","optimalpackets","packetaudit")}
    code=locked(DESIGN/"code_lock.json");wave=locked(WAVE/"FORECAST_LOCK.json")
    pre=read(WAVE/"before_reveal.json");result=read(WAVE/"results.json");audit=read(RUN/"audit/G1.json")
    require(sha(WAVE/"before_reveal.json") in ledger and pre["forecast_sha256"]==result["forecast_sha256"]==sha(WAVE/"forecast.json"),"Unbound forecast or budget readout")
    require(audit["agree"] is True and not audit["discrepancies"] and audit["verdict"]==result["verdict"]==s["gates"]["G1"]["verdict"],"Scientific decision or independent audit")
    require(audit["evidence_sha256"]==sha(WAVE/"results.json") and audit["predictions_sha256"]==sha(WAVE/"forecast.json"),"Audit pointer")
    require(not audit["old_holdout_scores_opened"],"Closed earlier holdout was accessed")
    clocks=[code["utc"],records["wavefit"]["started_utc"],records["wavefit"]["ended_utc"],wave["utc"],pre["utc"],
            records["wavejudge"]["started_utc"],records["wavejudge"]["ended_utc"],records["waveeval"]["started_utc"],records["waveeval"]["ended_utc"],
            records["audit"]["started_utc"],records["audit"]["ended_utc"],s["gates"]["G1"]["utc"]]
    require(clocks==sorted(clocks),"Broken temporal blind")
    require(sha(WAVE/"truth.json")==result["truth_sha256"] and sha(WAVE/"adjudication.json")==result["adjudication_sha256"],"Changed evaluations")
    cap=read(CAP/"capacity.json")
    for f,h in cap["source_files"].items():require(sha(REPO/f)==h,"Training-only capacity input")
    require(read(CAP/"planning_table.json")["raw_sha256"]==sha(CAP/"capacity.json"),"Capacity readout")
    cli=read(DESIGN/"application_check.json")
    require(cli["forecast_cli_matches"] and cli["operating_cli_matches"] and cli["certificate_states"]["pair_before"]["status"]=="undetermined"
        and cli["certificate_states"]["pair_verified"]["status"]=="certified","Operational interfaces")
    for name,h in cli["source_files"].items():require(sha(WS/"src"/name)==h,"Changed application source")
    q=read(WAVE/"minimum_packets.json")
    require(q["source_bound_sha256"]==sha(WAVE/"evidence_cost.json") and len(q["calls"])==q["exact_count"]==result["metrics"]["paired_predictive"]["tp"],
            "Minimal evidence packet or candidate axis")
    qa=read(RUN/"audit/packet_check.json")
    require(qa["agree"] is True and qa["packet_sha256"]==sha(WAVE/"minimum_packets.json"),"Independent optimality proof")
    book=WS/"claims.json";cr=module(FIRST_SRC/"claims_tools.py").verify(book)
    require(sha(book)==sha(DESIGN/"report_claims.json") and cr["passed"],"Report claims")
    for file in ("FINAL_REPORT.md","THEORY.md","status/G0.md","status/G1.md"):
        p=WS/file
        for url in re.findall(r'\]\(([^)\s]+)\)',p.read_text()):
            if not url.startswith(("https://","http://","#")):require((p.parent/url).resolve().exists(),"Missing local link "+url)
    for g in ("G0","G1"):
        require(len((WS/"status"/(g+".md")).read_text().strip().splitlines())==5,"Gate reporting")
    js=[]
    for start in (RUN/"jobs").glob("*.a*/job.json"):
        rec=[x for x in (start.parent/"SEALED.json",start.parent/"FAILED.json") if x.is_file()]
        require(len(rec)==1 and sha(rec[0]) in ledger,"Missing terminal receipt")
        z=read(rec[0]);js.append(z)
        require(z["child_reaped"] and z["attempt"]<=cfg["budget"]["max_execution_attempts_per_job"] and
            z["peak_rss_bytes"]<=cfg["budget"]["max_rss_gib"]*2**30 and z["wall_seconds"]<=cfg["budget"]["max_per_job_seconds"],"Job budget")
        for f,h in z["sources"].items():require(sha(REPO/f)==h,"Runner was revised after invocation")
    js.sort(key=lambda a:a["started_utc"])
    require(all(b["started_utc"]>=a["ended_utc"] for a,b in zip(js,js[1:])),"Overlapping jobs")
    total=sum(j["wall_seconds"] for j in js)
    require(abs(total-s["cumulative_job_wall_seconds"])<1e-6 and total<=cfg["budget"]["max_cumulative_job_wall_seconds"] and
            js[-1]["ended_utc"]<=s["deadline_utc"],"Cumulative budget")
    require(sum(p.stat().st_size for p in RUN.rglob("*") if p.is_file())<=cfg["budget"]["max_new_storage_gib"]*2**30,"Disk budget")
    if s["status"]=="COMPLETE":
        for f,h in s["deliverables"].items():require(sha(REPO/f)==h and h in ledger,"Unregistered deliverable "+f)
    return dict(verified=True,prospective_verdict=result["verdict"],independent_agreement=True,minimum_packet_proofs_agreed=True,
         mathematical_claim_scope="individual bounded model-pair scores on this observed target",claim_count=cr["checked_claims"],
         all_job_children_reaped=True,device_lock_free=True,forecasts_preceded_target=True,original_holdout_used=False,
         job_attempts=len(js),supervised_wall_seconds=total)


if __name__=="__main__":
    try:print(json.dumps(verify()))
    except (ValueError,OSError,TypeError,KeyError) as e:
        print(json.dumps(dict(verified=False,error=str(e))));sys.exit(1)
