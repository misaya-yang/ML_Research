"""Run every CPU experiment in order (exp1, exp2, exp3, exp4, exp6), each resumable.

  python run_all_cpu.py --quick                       # ~3 minutes, sanity only
  python run_all_cpu.py --out ~/a1_runs/full          # full grids; rerun the same command after any stop
Arguments after the known ones are passed to every experiment (e.g. --max_hours 10 --budget 1e9).
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPS = ["test_smoke.py", "exp1_fractional_separation.py", "exp2_eta_exponent.py", "exp3_k_dependence.py",
        "exp4_exactness.py", "exp6_phase_diagram.py"]

if __name__ == "__main__":
    args = sys.argv[1:]
    for e in EXPS:
        cmd = [sys.executable, str(HERE / e)] + ([] if e == "test_smoke.py" else args)
        print("\n=== " + " ".join(cmd), flush=True)
        r = subprocess.run(cmd)
        if r.returncode:
            sys.exit(f"{e} failed with code {r.returncode}")
