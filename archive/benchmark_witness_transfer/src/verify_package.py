"""Read-only verification of the registered study, sources, gates and documents."""
from datetime import datetime
import fcntl
import json
from pathlib import Path
import re
import sys

from claims_tools import verify
from study import ANALYSIS, DESIGN, LEDGER, PORTFOLIO, RAW, REPO, RUN, STATE, WS, gated, protocol, read, relative, sha


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify_hashes(files, base=REPO):
    for name, digest in files.items():
        require(sha(base/name) == digest, f"Digest differs for {name}")


def verify_links(path):
    for target in re.findall(r'\]\(([^)\s]+)\)', path.read_text()):
        if not target.startswith(("https://","http://","#")):
            require((path.parent/target).resolve().exists(), f"Missing link in {path.name}: {target}")


def package():
    p=protocol();s=read(STATE);ledger=LEDGER.read_text()
    require(s["running"] is None and not (PORTFOLIO/"GPU_ACTIVE.json").exists(),"A local job is active")
    with (PORTFOLIO/".local_device.flock").open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fcntl.flock(lock,fcntl.LOCK_UN)
    require(s["budget"] == p["budget"],"Frozen compute budget changed")
    for name in ("G0","G1"):
        gated(name)
    audit=RUN/"audit/G1.json";g1=ANALYSIS/"G1_provisional.json"
    r=read(audit)
    require(r["agree"] is True and r["verdict"]=="PASS" and r["evidence_sha256"]==sha(g1),"Auditor does not agree with the exact gate")
    require(sha(audit)==s["gates"]["G1"]["audit_sha256"] and sha(audit) in ledger,"G1 audit registry")
    stage_names=("design","roles","g0","fit","holdout","census","sensitivity","g1","reportstats","audit","figures")
    ended={}
    for name in stage_names:
        hits=list((RUN/"jobs").glob(name+".a*/SEALED.json"))
        require(len(hits)==1,f"Missing or multiple successful {name} attempts")
        receipt=read(hits[0])
        require(receipt["returncode"]==0 and receipt["child_reaped"] and sha(hits[0]) in ledger,f"Unsigned job {name}")
        verify_hashes(receipt["sources"])
        ended[name]=receipt
    jobs=sorted((RUN/"jobs").glob("*.a*/job.json"))
    receipts=[]
    for j in jobs:
        finish=[x for x in (j.parent/"SEALED.json",j.parent/"FAILED.json") if x.is_file()]
        require(len(finish)==1,"Open or ambiguous job "+relative(j))
        receipts.append(read(finish[0]))
    budget=p["budget"]
    receipts.sort(key=lambda row: row["started_utc"])
    for i,row in enumerate(receipts):
        require(row["child_reaped"] and row["attempt"]<=budget["max_execution_attempts_per_job"],"Job did not reap or exhausted attempts")
        require(row["peak_rss_bytes"]<=budget["max_rss_gib"]*2**30 and row["wall_seconds"]<=budget["max_per_job_seconds"],"Per-job budget")
        if i: require(row["started_utc"]>=receipts[i-1]["ended_utc"],"Overlapping compute runs")
    cumulative=sum(x["wall_seconds"] for x in receipts)
    require(abs(cumulative-s["cumulative_job_wall_seconds"])<1e-5 and cumulative<=budget["max_cumulative_job_wall_seconds"],"Cumulative budget")
    operations=read(ANALYSIS/"operations.json")
    verify_hashes(operations["sources"])
    require(abs(operations["cumulative_job_wall_seconds"]-cumulative)<1e-5 and operations["all_reaped"],"Run accounting in final report")
    require(receipts[-1]["ended_utc"]<=s["deadline_utc"],"Frozen deadline exceeded")
    require(sum(z.stat().st_size for z in PORTFOLIO.rglob("*") if z.is_file())<=budget["max_new_storage_gib"]*2**30,"Disk limit")
    gates=s["gates"]
    def t(stage, key): return datetime.fromisoformat(ended[stage][key])
    events=[datetime.fromisoformat(s["started_utc"]),t("design","started_utc"),t("design","ended_utc"),
            datetime.fromisoformat(read(DESIGN/"INPUT_LOCK.json")["utc"]),t("roles","started_utc"),t("roles","ended_utc"),
            datetime.fromisoformat(read(DESIGN/"ROLE_LOCK.json")["utc"]),t("g0","started_utc"),t("g0","ended_utc"),
            datetime.fromisoformat(gates["G0"]["time"]),t("fit","started_utc"),t("fit","ended_utc"),
            datetime.fromisoformat(read(DESIGN/"WITNESS_LOCK.json")["utc"]),t("holdout","started_utc"),t("holdout","ended_utc"),
            datetime.fromisoformat(read(DESIGN/"HOLDOUT_LOCK.json")["utc"]),t("census","started_utc"),t("census","ended_utc"),
            t("sensitivity","started_utc"),t("sensitivity","ended_utc"),t("g1","started_utc"),t("g1","ended_utc"),
            t("audit","started_utc"),t("audit","ended_utc"),datetime.fromisoformat(gates["G1"]["time"]),t("figures","started_utc")]
    require(events==sorted(events),"Out-of-order freeze or data access")
    for name in ("CODE_LOCK","INPUT_LOCK","ROLE_LOCK","WITNESS_LOCK","HOLDOUT_LOCK"):
        q=DESIGN/(name+".json");data=read(q);require(sha(q) in ledger,"Unsigned "+name)
        verify_hashes(data["files"],DESIGN if name=="INPUT_LOCK" else REPO)
        if name=="CODE_LOCK":
            require(datetime.fromisoformat(data["utc"])<t("g0","started_utc"),"G0 code freeze")
            for file,digest in data["files"].items():
                require(sha(DESIGN/"code"/digest/Path(file).name)==digest,"Missing archived code")
    raw=read(RAW/"SEALED.json")
    verify_hashes(raw["files"],RAW)
    def check_sources(mapping):
        for x in mapping.values():
            if "local_path" in x:
                require(sha(REPO/x["local_path"])==x["sha256"],"Changed original data file")
            else: check_sources(x)
    check_sources(raw["sources"])
    verify_hashes(read(g1)["inputs"])
    verify_hashes(read(ANALYSIS/"report_statistics.json")["sources"])
    art=read(RUN/"figures/manifest.json")
    verify_hashes(art["sources"])
    for entry in art["files"]:
        require(sha(REPO/entry["path"])==entry["sha256"],"Changed figure")
    selected=read(PORTFOLIO/"selection/decision.json")
    verify_hashes(selected["evidence"])
    require(sha(WS/"RESEARCH_QUESTION_PROPOSAL.md")==selected["proposal_sha256"],"Frozen proposal changed")
    print_review=read(PORTFOLIO/"selection/proposal_pages/render_receipt.json")
    for item in ("source","decision","pdf"):
        obj=print_review[item]
        require(sha(REPO/obj["path"])==obj["sha256"],"Printed proposal source or output differs")
    pages=print_review["page_checks"]
    require(print_review["pdf"]["pages"]==len(selected["candidates"])==len(pages),"Candidate pagination")
    for page,candidate in zip(pages,selected["candidates"],strict=True):
        require(page["candidate"]==candidate["id"] and page["title_and_ratings_match"]
                and page["body_text_exact_after_ignoring_layout_whitespace"],"One-page proposal differs")
    background=read(PORTFOLIO/"history/coverage.json")["required_background"]
    for name,meta in background.items():
        if name.startswith("experiments/resolution_law/"):
            require(sha(REPO/name)==meta["sha256"],"Closed Track C report changed")
    require(sha(WS/"claims.json")==sha(ANALYSIS/"FINAL_claims.json"),"Claim registry differs from signed snapshot")
    claims=verify(WS/"claims.json")
    require(claims["passed"],"Claims failed: "+str(claims["errors"]))
    for q in ("G0_REPORT.md","FINAL_REPORT.md","PAPER_SKELETON.md","THEORY.md","RESEARCH_QUESTION_PROPOSAL.md"):
        verify_links(WS/q)
    for gate in ("G0","G1"):
        require(len((WS/"status"/(gate+".md")).read_text().strip().splitlines())==5,"Five-line status")
    if s["status"]=="COMPLETE":
        for name,digest in s["final_files"].items():
            require(sha(REPO/name)==digest and digest in ledger,"Unregistered final deliverable "+name)
    return dict(passed=True,gates={k:v["verdict"] for k,v in gates.items()},independent_agreement=True,
                claims=claims["checked_claims"],bound_reports=claims["checked_reports"],sealed_jobs=len(ended),
                attempts=len(receipts),cumulative_job_wall_seconds=cumulative,owned_children_reaped=True,
                sources_and_receipts_verified=True,device_lock_released=True)


if __name__=="__main__":
    try:
        print(json.dumps(package(),ensure_ascii=False))
    except (ValueError,TypeError,KeyError,OSError) as exc:
        print(json.dumps(dict(passed=False,error=str(exc)),ensure_ascii=False))
        sys.exit(1)
