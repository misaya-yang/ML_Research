"""Submit or supervise one local, budgeted job. The kernel lock outlives no process."""
import argparse
import datetime as dt
import fcntl
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import psutil
from study import DESIGN, LEDGER, PORTFOLIO, REPO, RUN, STATE, WS, log, now, protocol, read, relative, sha, write


def stop_owned(child):
    if child.poll() is None:
        try:
            os.killpg(child.pid, signal.SIGTERM)
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    child.wait()


def study_bytes():
    return sum(p.stat().st_size for p in PORTFOLIO.rglob("*") if p.is_file())


def supervise(stage, command):
    spec = protocol()
    device = PORTFOLIO / ".local_device.flock"
    active = PORTFOLIO / "GPU_ACTIVE.json"
    # The reusable zero-byte flock inode stays in place between acquisitions.
    with device.open("a+b") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log(stage+" · REFUSED", ["Another portfolio job holds the local device lock."])
            return 75
        if active.exists():
            prior = read(active)
            if psutil.pid_exists(prior["supervisor_pid"]):
                raise RuntimeError("A live owner already published its device receipt")
            log(stage+" · recovered marker", ["Previous supervisor is gone and the kernel lock was free."])
        s = read(STATE)
        if s["budget"] != spec["budget"] or s["status"].startswith(("KILL","COMPLETE")):
            raise ValueError("Budget mismatch or terminal study")
        b = spec["budget"]
        old = sorted((RUN/"jobs").glob(stage+".a*/job.json"))
        attempt = len(old)+1
        if attempt>b["max_execution_attempts_per_job"] or any(
              (p.parent/"SEALED.json").exists() for p in old):
            raise ValueError("Attempts exhausted or job already sealed")
        deadline = dt.datetime.fromisoformat(s["deadline_utc"])
        remaining = min((deadline-now()).total_seconds(), b["max_cumulative_job_wall_seconds"]-s["cumulative_job_wall_seconds"])
        if remaining<=0:
            s["status"]="KILL_BUDGET"
            write(STATE,s);log(stage+" · KILL_BUDGET",["Frozen wall budget already exhausted."])
            return 124
        folder = RUN/"jobs"/f"{stage}.a{attempt}"
        folder.mkdir()
        start=now();tick=time.monotonic();child=None;rcode=1;reason="supervisor failure";peak=0
        source_files={relative(Path(x).resolve()):sha(Path(x).resolve()) for x in command if x.endswith(".py") and Path(x).is_file()}
        job=dict(stage=stage,attempt=attempt,command=command,supervisor_pid=os.getpid(),started_utc=start.isoformat(),
                 prereg_sha256=s["prereg_sha256"],device_lock=str(device),sources=source_files)
        requested=[]
        def on_signal(signum,_frame): requested.append(signum)
        for sig in (signal.SIGTERM,signal.SIGINT):signal.signal(sig,on_signal)
        try:
            write(active,job);write(folder/"job.json",job,immutable=True)
            s["running"]={"stage":stage,"supervisor_pid":os.getpid(),"attempt":attempt}
            s["next_action"]="Poll this owned job and process its sealed receipt."
            write(STATE,s)
            log(stage+" · START",["Run "+relative(folder),"Command "+shlex.join(command),
                                   "Kernel advisory lock acquired; CPU-only computation."])
            env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",WITNESS_STAGE=stage)
            env.update({k:str(b["max_threads"]) for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS","NUMEXPR_NUM_THREADS")})
            with (folder/"stdout.log").open("wb") as out,(folder/"stderr.log").open("wb") as err:
                child=subprocess.Popen(command,cwd=REPO,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
                proc=psutil.Process(child.pid);last_disk=0
                while child.poll() is None:
                    elapsed=time.monotonic()-tick
                    try: rss=sum(p.memory_info().rss for p in [proc,*proc.children(recursive=True)] if p.is_running())
                    except (psutil.NoSuchProcess,psutil.ZombieProcess):rss=0
                    peak=max(peak,rss)
                    if requested:reason="owned supervisor interrupted";rcode=130;break
                    if elapsed>min(remaining,b["max_per_job_seconds"]) or rss>b["max_rss_gib"]*2**30:
                        reason="frozen time or RSS budget exceeded";rcode=124;break
                    if elapsed-last_disk>15 or last_disk==0:
                        last_disk=elapsed
                        if study_bytes()>b["max_new_storage_gib"]*2**30:
                            reason="frozen storage budget exceeded";rcode=124;break
                    write(folder/"heartbeat.json",dict(utc=now().isoformat(),supervisor=os.getpid(),child=child.pid,elapsed_s=elapsed,rss=rss))
                    try:child.wait(timeout=1.)
                    except subprocess.TimeoutExpired:pass
                else:
                    rcode=child.wait();reason="success" if rcode==0 else "child exited nonzero"
                if child.poll() is None:stop_owned(child)
        finally:
            if child is not None:stop_owned(child)
            elapsed=time.monotonic()-tick
            rec=dict(**job,ended_utc=now().isoformat(),wall_seconds=elapsed,peak_rss_bytes=peak,returncode=rcode,reason=reason,
                     child_pid=child.pid if child else None,child_reaped=child is None or child.poll() is not None)
            result=folder/("SEALED.json" if rcode==0 else "FAILED.json")
            write(result,rec,immutable=True)
            s=read(STATE);s["running"]=None;s["cumulative_job_wall_seconds"]+=elapsed
            if rcode==124:s["status"]="KILL_BUDGET"
            s["next_action"]="Consume "+relative(result)
            write(STATE,s)
            log(stage+" · "+result.stem,["Receipt "+relative(result)+" SHA-256 "+sha(result),
                "Exit "+str(rcode)+"; wall seconds "+format(elapsed,'.3f')+"; owned child reaped."])
            if active.exists() and read(active).get("supervisor_pid")==os.getpid():active.unlink()
            fcntl.flock(lock,fcntl.LOCK_UN)
        return rcode


def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["submit","supervise"])
    p.add_argument("stage");p.add_argument("command",nargs=argparse.REMAINDER)
    a=p.parse_args();cmd=a.command[1:] if a.command[:1]==["--"] else a.command
    if not re.fullmatch(r"[a-z][a-z0-9_]*",a.stage) or not cmd:raise ValueError("Invalid job or command")
    if a.mode=="supervise":return supervise(a.stage,cmd)
    logpath=RUN/"jobs"/(a.stage+".submit.log")
    with logpath.open("ab") as out:
        proc=subprocess.Popen(["/usr/bin/nohup","/usr/bin/nice","-n","10",sys.executable,"-B",str(Path(__file__).resolve()),
            "supervise",a.stage,"--",*cmd],cwd=REPO,stdin=subprocess.DEVNULL,stdout=out,stderr=out,start_new_session=True)
    print(json.dumps(dict(stage=a.stage,pid=proc.pid,log=relative(logpath))))
    return 0


if __name__=="__main__":sys.exit(main())
