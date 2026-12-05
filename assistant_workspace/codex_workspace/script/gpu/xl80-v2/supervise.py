import fcntl,json,os,subprocess,time,traceback
from pathlib import Path
from run_xl80 import ROOT as R,write
P=Path('/content/p4_general')
def log(phase,**k):
    d=dict(phase=phase,supervisor_pid=os.getpid(),utc=time.strftime('%FT%TZ',time.gmtime()),**k)
    write(R/'status.json',d); print(json.dumps(d),flush=True)
def p4():
    stage=(P/'STAGE').read_text().strip()
    pid=int((P/'orchestrator.pid').read_text())
    proc=Path('/proc')/str(pid)
    if not proc.exists(): return stage,False
    try:return stage, (b'run_all.sh' in (proc/'cmdline').read_bytes())
    except FileNotFoundError:return stage,False
def main():
    with (R/'run.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        while True:
            stage,live=p4()
            if stage=='ALL_DONE' or not live:break
            log('queued_after_P4',p4_stage=stage,stages=['smoke','dev','confirm','scale'])
            time.sleep(20)
        py='/content/calm-py312/bin/python'
        for lane in ('smoke','dev','confirm','scale'):
            seal=R/'receipts'/lane/'complete.json'
            if seal.exists():continue
            for attempt in range(1,4):
                with (R/(lane+'.log')).open('a') as f:
                    proc=subprocess.Popen([py,'-Bu','run_xl80.py',lane],cwd=R,env=os.environ,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
                    log('running',lane=lane,worker=proc.pid,attempt=attempt)
                    while proc.poll() is None:
                        time.sleep(15)
                    if proc.returncode==0 and seal.exists():break
                    log('retry',lane=lane,exit=proc.returncode,attempt=attempt)
                    time.sleep(6)
            else:
                log('failed',lane=lane,log=lane+'.log')
                return
        log('finished',stages=['smoke','dev','confirm','scale'])
if __name__=='__main__':
    try:main()
    except Exception as e:
        traceback.print_exc();log('failed_supervisor',error=type(e).__name__,detail=str(e));raise
