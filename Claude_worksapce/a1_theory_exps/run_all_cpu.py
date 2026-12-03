"""Run every CPU experiment (exp1, exp2, exp3, exp4, exp6, exp7), each resumable.

  python run_all_cpu.py --quick --out out/quick                 # a few minutes, sanity only
  python run_all_cpu.py --out ~/a1_runs/full                    # full grids
  python run_all_cpu.py --extreme --out ~/a1_runs/extreme --parallel --workers 4
                                                                 # largest grids; all experiments at once
Rerun the same command after any stop. Arguments other than --parallel are passed to every experiment
(e.g. --max_hours 10 --budget 1e9). With --parallel each experiment runs in its own process and log file
(OUT/<exp>.log); --workers is per experiment, so pick it so that 6 x workers ~ your core count.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPS = ["exp1_fractional_separation.py", "exp2_eta_exponent.py", "exp3_k_dependence.py", "exp4_exactness.py",
        "exp6_phase_diagram.py", "exp7_constant_gap.py"]

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--parallel"]
    parallel = "--parallel" in sys.argv
    r = subprocess.run([sys.executable, str(HERE / "test_smoke.py")])
    if r.returncode:
        sys.exit("smoke test failed; not starting the long runs")
    out = Path(args[args.index("--out") + 1]).expanduser() if "--out" in args else HERE / "out"
    out.mkdir(parents=True, exist_ok=True)
    if parallel:
        procs = []
        for e in EXPS:
            log = open(out / (e[:-3] + ".log"), "a")
            procs.append((e, subprocess.Popen([sys.executable, str(HERE / e)] + args, stdout=log, stderr=log)))
            print(f"started {e}, log {log.name}", flush=True)
        bad = [e for e, p in procs if p.wait()]
        sys.exit(f"failed: {bad}" if bad else 0)
    for e in EXPS:
        cmd = [sys.executable, str(HERE / e)] + args
        print("\n=== " + " ".join(cmd), flush=True)
        r = subprocess.run(cmd)
        if r.returncode:
            sys.exit(f"{e} failed with code {r.returncode}")
