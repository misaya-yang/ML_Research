"""Owned, short-lived CPU fixtures for launcher group finalization and freshness."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

WS=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(WS/"tools"))
import rl_guard as guard


def observations():
    with TemporaryDirectory(prefix="selftest_owned_group_",dir=guard.RUNS/"analysis/bootstrap") as scratch:
        root=Path(scratch);env=dict(os.environ,RL_RUNS_ROOT=scratch,PYTHONDONTWRITEBYTECODE="1")
        def cmd(name,code):
            return [sys.executable,"-B",str(WS/"tools/gpu_job.py"),"--run-id",name,"--max-hours",".02",
                    "--expect-rows","1","--skip-busy-check","--",sys.executable,"-B","-c",code]
        name="fixture_owned_group";folder=root/"runs"/name
        descendant="""import json,os,signal,time
from pathlib import Path
folder=Path(os.environ['RL_RUN_DIR'])
signal.signal(signal.SIGTERM,signal.SIG_IGN)
(folder/'descendant.ready').write_text('ready')
time.sleep(2.5)
(folder/'descendant_observation.json').write_text(json.dumps({'lock_present':(folder.parents[1]/'.gpu.lock').exists(),'already_finalized':(folder/'FAILED').exists()}))
"""
        direct="import subprocess,sys,time\nsubprocess.Popen([sys.executable,'-B','-c',"+repr(descendant)+"])\ntime.sleep(30)"
        w=subprocess.Popen(cmd(name,direct),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        until=time.monotonic()+10
        while not (folder/"descendant.ready").exists() and time.monotonic()<until:time.sleep(.025)
        assert (folder/"descendant.ready").exists()
        w.send_signal(signal.SIGTERM);w.communicate(timeout=15)
        observed=json.loads((folder/"descendant_observation.json").read_text())
        assert observed=={"lock_present":True,"already_finalized":False} and not (root/".gpu.lock").exists()
        failure=json.loads((folder/"FAILED").read_text());assert failure["reason"]=="SIGNAL_15"
        uncertain="fixture_unverified";d=root/"runs"/uncertain;d.mkdir()
        dead=subprocess.Popen([sys.executable,"-B","-c","pass"]);dead.wait()
        lock=root/".gpu.lock";lock.write_text(json.dumps(dict(run_id=uncertain,pid=dead.pid)))
        (d/"job.json").write_text(json.dumps(dict(attempt=2,wrapper_pid=dead.pid)))
        results=[]
        for stale in [False,True]:
            if stale:
                (d/"child.json").write_text(json.dumps(dict(attempt=1,wrapper_pid=dead.pid-1,pgid=dead.pid)))
                (d/"heartbeat").write_text(json.dumps(dict(attempt=1,wrapper_pid=dead.pid-1,child_pid=dead.pid)))
            proc=subprocess.run(cmd("fixture_contender","pass"),env=env,capture_output=True,text=True)
            results.append(proc.returncode)
            assert proc.returncode==75 and json.loads(proc.stderr)["refused"]=="LOCKED"
            assert json.loads(lock.read_text())["pid"]==dead.pid and not (root/"runs/fixture_contender/job.json").exists()
        return dict(descendant=observed,terminal_reason=failure["reason"],unverified_initial_and_stale_retry_exits=results,
                    launcher_sha256=guard.sha256_file(WS/"tools/gpu_job.py"))


def test_owned_groups():
    observations()


if __name__=="__main__":print(json.dumps(observations()))
