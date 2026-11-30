"""Run budgeted local jobs under nohup; GPU jobs take the repository-wide device lock."""
import argparse
from contextlib import contextmanager,ExitStack
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import time
import psutil
from study import RUN,REPO,STATE,log,now,protocol,read,relative,sha,write


@contextmanager
def state_access():
    with (RUN/".state.lock").open("a+b") as fd:
        fcntl.flock(fd,fcntl.LOCK_EX)
        state=read(STATE)
        yield state
        write(STATE,state)


def acquire(stack,path,readonly=False):
    fd=stack.enter_context(path.open("rb" if readonly else "a+b"))
    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)


def heavy_foreign():
    result=[]
    for p in psutil.process_iter(["pid","status","cmdline"]):
        try:
            if p.pid==os.getpid() or p.info["status"] in (psutil.STATUS_STOPPED,psutil.STATUS_ZOMBIE):continue
            cmd=p.info["cmdline"] or []
            if not cmd:continue
            binname=Path(cmd[0]).name
            if binname in {"llama-server","vllm","llama-cli"} or (binname=="ollama" and "runner" in cmd):
                result.append(p.pid)
            elif binname.lower().startswith("python") and any(x in {"mlx_lm.generate","mlx_lm.server","vllm.entrypoints.openai.api_server"} or
                    Path(x).name in {"bootstrap_gpu.py","run_diffusion_bank.py","gpu_forward.py"} for x in cmd[1:]):
                result.append(p.pid)
        except (OSError,psutil.Error):pass
    return result


def stop(child):
    if child and child.poll() is None:
        try:
            os.killpg(child.pid,signal.SIGTERM)
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL)
        except ProcessLookupError:pass
    if child:child.wait()


def run(kind,stage,cmd):
    b=protocol()["budget"]
    with ExitStack() as stack:
        try:
            acquire(stack,RUN/("."+kind+".lock"))
            if kind=="gpu":
                previous=REPO/"results/local_runs/ancestry-budget-20261125/models/.research_generation.lock"
                if previous.is_file():acquire(stack,previous,readonly=True)
                foreign=heavy_foreign()
                if foreign:
                    log(stage+" refused",["Existing heavy inference PIDs: "+",".join(map(str,foreign))]);return 75
        except BlockingIOError:
            log(stage+" refused",["The "+kind+" slot is held."]);return 75
        attempts=list((RUN/"jobs").glob(stage+".a*/job.json"))
        if any((j.parent/"SEALED.json").is_file() for j in attempts) or len(attempts)>=b["max_execution_attempts_per_job"]:
            raise ValueError("Already sealed or attempt ceiling reached")
        start=now();phase_clock=time.monotonic();folder=RUN/"jobs"/f"{stage}.a{len(attempts)+1}"
        with state_access() as s:
            if s["status"]!="ACTIVE" or s["budget"]!=b:raise ValueError("Inactive or changed budget")
            active=dict(s.get("running") or {})
            if stage in active:raise ValueError("Stage already active")
            active_time=sum((start-datetime.fromisoformat(v["utc"])).total_seconds() for v in active.values())
            remaining=min((datetime.fromisoformat(s["deadline_utc"])-start).total_seconds(),b["max_cumulative_job_wall_seconds"]-s["cumulative_job_wall_seconds"]-active_time)
            if remaining<=0:raise ValueError("Development tranche budget exhausted")
            folder.mkdir()
            entry=dict(stage=stage,kind=kind,attempt=len(attempts)+1,supervisor_pid=os.getpid(),started_utc=start.isoformat(),command=cmd,
                       prereg_sha256=s["prereg_sha256"],source_hashes={relative(Path(x)):sha(Path(x)) for x in cmd if x.endswith(".py") and Path(x).is_file()})
            write(folder/"job.json",entry,immutable=True);active[stage]=dict(utc=start.isoformat(),pid=os.getpid(),kind=kind)
            s["running"]=active;s["next_action"]="Monitor registered runs and process sealed outputs."
        log(stage+" START",[relative(folder),shlex.join(cmd),kind+" slot acquired."])
        interrupted=[]
        for sig in (signal.SIGTERM,signal.SIGINT):signal.signal(sig,lambda n,f:interrupted.append(n))
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",WITNESS_STAGE=stage,KB_JOB_KIND=kind,HF_HUB_DISABLE_TELEMETRY="1",TOKENIZERS_PARALLELISM="false")
        if kind not in ("io","io_aux"):env.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
        for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","VECLIB_MAXIMUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
            env[key]=str(b["max_threads"])
        child=None;peak=0;rc=1;reason="supervisor exception";disk_check=-20.
        try:
            with (folder/"stdout.log").open("wb") as stdout,(folder/"stderr.log").open("wb") as stderr:
                child=subprocess.Popen(cmd,cwd=REPO,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,env=env,start_new_session=True)
                process=psutil.Process(child.pid)
                while True:
                    if child.poll() is not None:
                        rc=child.wait();reason="completed" if rc==0 else "child exit";break
                    elapsed=time.monotonic()-phase_clock
                    try:rss=sum(x.memory_info().rss for x in [process,*process.children(recursive=True)] if x.is_running())
                    except (OSError,psutil.Error):rss=0
                    peak=max(peak,rss)
                    if interrupted:rc=130;reason="owned supervisor interrupted";break
                    if elapsed>min(remaining,b["max_per_job_seconds"]) or rss>b["max_rss_gib"]*2**30:
                        rc=124;reason="local process budget";break
                    if elapsed-disk_check>=15:
                        disk_check=elapsed
                        try:bytes_used=sum(q.stat().st_size for q in RUN.rglob("*") if q.is_file())
                        except FileNotFoundError:bytes_used=0
                        if bytes_used>b["max_new_storage_gib"]*2**30:rc=124;reason="study disk budget";break
                    write(folder/"heartbeat.json",dict(utc=now().isoformat(),supervisor_pid=os.getpid(),child_pid=child.pid,elapsed=elapsed,rss=rss))
                    try:child.wait(timeout=1)
                    except subprocess.TimeoutExpired:pass
        finally:
            stop(child);elapsed=time.monotonic()-phase_clock
            rec=dict(**entry,ended_utc=now().isoformat(),wall_seconds=elapsed,peak_rss_bytes=peak,returncode=rc,reason=reason,child_pid=child.pid if child else None,child_reaped=child is None or child.poll() is not None)
            final=folder/("SEALED.json" if rc==0 else "FAILED.json")
            write(final,rec,immutable=True)
            with state_access() as s:
                active=dict(s.get("running") or {});active.pop(stage,None);s["running"]=active or None
                s["cumulative_job_wall_seconds"]+=elapsed;s["next_action"]="Consume "+relative(final)
            log(stage+" "+final.stem,[relative(final)+" SHA-256 "+sha(final),"Exit "+str(rc)+"; owned child reaped."])
        return rc


def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("submit","supervise"));p.add_argument("kind",choices=("cpu","gpu","io","io_aux"))
    p.add_argument("stage");p.add_argument("command",nargs=argparse.REMAINDER);a=p.parse_args()
    cmd=a.command[1:] if a.command[:1]==["--"] else a.command
    if not re.fullmatch("[a-z][a-z0-9_]*",a.stage) or not cmd:raise ValueError("Bad stage")
    if a.mode=="supervise":return run(a.kind,a.stage,cmd)
    with (RUN/"jobs"/(a.stage+".submit.log")).open("ab") as out:
        child=subprocess.Popen(["/usr/bin/nohup","/usr/bin/nice","-n","10",sys.executable,"-B",str(Path(__file__).resolve()),"supervise",a.kind,a.stage,"--",*cmd],
                              cwd=REPO,stdin=subprocess.DEVNULL,stdout=out,stderr=out,start_new_session=True)
    print(json.dumps(dict(stage=a.stage,kind=a.kind,supervisor=child.pid)));return 0


if __name__=="__main__":sys.exit(main())
