"""Isolated CPU-only checks for refusal, retry numbering and owned signal finalization."""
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
    with TemporaryDirectory(prefix="selftest_launcher_",dir=guard.RUNS/"analysis/bootstrap") as scratch:
        root=Path(scratch);env=dict(os.environ,RL_RUNS_ROOT=scratch,PYTHONDONTWRITEBYTECODE="1")
        def command(label,body,options=()):
            return [sys.executable,"-B",str(WS/"tools/gpu_job.py"),"--run-id",label,"--max-hours",".02",
                    "--expect-rows","1","--skip-busy-check",*options,"--",sys.executable,"-B","-c",body]
        fixture="fixture_admission";d=root/"runs"/fixture;d.mkdir(parents=True)
        (d/"FAILED").write_text(json.dumps(dict(attempt=1)))
        (d/"job.json").write_text(json.dumps(dict(attempt=1,run_id=fixture)))
        good="import os,pathlib; (pathlib.Path(os.environ['RL_RUN_DIR'])/'rows.jsonl').write_text('{}\\n')"
        refusal=subprocess.run(command(fixture,good,["--allow-retry","--min-free-disk-gb","999999"]),
                               env=env,capture_output=True,text=True)
        assert refusal.returncode==75 and json.loads(refusal.stderr)["refused"]=="LOWDISK"
        assert (d/"FAILED").exists() and not (d/"FAILED.attempt1").exists() and not (root/".gpu.lock").exists()
        accepted=subprocess.run(command(fixture,good,["--allow-retry"]),env=env,capture_output=True,text=True)
        assert accepted.returncode==0,accepted.stderr
        sealed=json.loads((d/"SEALED").read_text())
        assert sealed["attempt"]==2 and (d/"FAILED.attempt1").exists()
        rejected=subprocess.run(command(fixture,good,["--allow-retry"]),env=env,capture_output=True,text=True)
        assert rejected.returncode==75 and json.loads((d/"SEALED").read_text())==sealed
        # Reproduce the stranded marker produced by the original preflight bug.
        stale="fixture_old_refusal";old=root/"runs"/stale;old.mkdir()
        (old/"FAILED.attempt1").write_text(json.dumps(dict(attempt=1)))
        (old/"job.json").write_text(json.dumps(dict(attempt=1)))
        recovered=subprocess.run(command(stale,good,["--allow-retry"]),env=env,capture_output=True,text=True)
        assert recovered.returncode==0 and json.loads((old/"SEALED").read_text())["attempt"]==2
        capped="fixture_capped";cap=root/"runs"/capped;cap.mkdir()
        for j in (1,2,3):(cap/("FAILED" if j==3 else f"FAILED.attempt{j}")).write_text(json.dumps(dict(attempt=j)))
        limited=subprocess.run(command(capped,good,["--allow-retry"]),env=env,capture_output=True,text=True)
        assert limited.returncode==75 and json.loads(limited.stderr)["refused"]=="RETRY_CAP"
        stop="fixture_owned_stop";sd=root/"runs"/stop
        wrapper=subprocess.Popen(command(stop,"import time; time.sleep(30)"),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        deadline=time.monotonic()+10
        while not (sd/"heartbeat").exists() and time.monotonic()<deadline:
            time.sleep(.025)
        assert wrapper.poll() is None and (sd/"heartbeat").exists()
        wrapper.send_signal(signal.SIGTERM)
        _,err=wrapper.communicate(timeout=10)
        assert wrapper.returncode!=0 and "Traceback" not in err and not (root/".gpu.lock").exists()
        failed=json.loads((sd/"FAILED").read_text())
        assert failed["reason"]=="SIGNAL_15"
        blocked="fixture_unpublished";live_lock=root/".gpu.lock"
        with live_lock.open("x") as writer:
            inode=os.fstat(writer.fileno()).st_ino
            second=subprocess.run(command(blocked,good),env=env,capture_output=True,text=True)
            assert second.returncode==75 and live_lock.stat().st_ino==inode
        live_lock.unlink()
        crash="fixture_spawn_failure";bad=command(crash,"pass")
        bad=bad[:bad.index("--")+1]+["/this/path/does/not/exist/rl_cpu_fixture"]
        startup=subprocess.run(bad,env=env,capture_output=True,text=True)
        spawn=json.loads((root/"runs"/crash/"FAILED").read_text())
        assert startup.returncode==1 and spawn["reason"]=="CHILD_LAUNCH_ERROR" and not live_lock.exists()
        child75="fixture_child75"
        mapped=subprocess.run(command(child75,"raise SystemExit(75)"),env=env,capture_output=True,text=True)
        child_fail=json.loads((root/"runs"/child75/"FAILED").read_text())
        assert mapped.returncode!=75 and mapped.returncode!=0 and child_fail["exit_code"]==75 and not live_lock.exists()
        return dict(refusal_exit=refusal.returncode,refusal_preserved_canonical_failure=True,
                    accepted_retry_attempt=sealed["attempt"],sealed_overwrite_refused=True,
                    stranded_marker_retry_attempt=2,three_attempt_cap_preserved=True,
                    owned_stop_reason=failed["reason"],owned_stop_child_exit=failed["exit_code"],own_lock_released=True,
                    unpublished_holder_preserved=True,spawn_failure_recorded=spawn["reason"],
                    admitted_child_75_wrapper_exit=mapped.returncode,
                    launcher_sha256=guard.sha256_file(WS/"tools/gpu_job.py"))


def test_launcher():
    observations()


if __name__=="__main__":
    out=observations()
    print(json.dumps(out))
