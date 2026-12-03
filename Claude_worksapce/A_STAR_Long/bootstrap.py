"""Run on a fresh, user-selected Colab GPU after mounting private Drive."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--hours", type=float, default=11.75)
    ap.add_argument("--through", choices=["canary","dev","holdout"], default="holdout")
    ap.add_argument("--lanes", nargs="+", choices=["calm_quality","decisions"], default=["calm_quality","decisions"])
    a = ap.parse_args()
    if not 0 < a.hours <= 12:
        ap.error("--hours must be in (0,12]")
    # The session budget includes dependency install, model downloads and inference.
    deadline=time.time()+a.hours*3600
    if not os.path.ismount("/content/drive") or not a.out.resolve().is_relative_to(Path("/content/drive/MyDrive")):
        ap.error("Mount the private Drive, then choose an output under /content/drive/MyDrive")
    drv=shutil.disk_usage("/content")
    # BF16 7B weights plus CALM and optional XL cache live in the runtime scratch.
    min_gib = 30 if "decisions" in a.lanes else 8
    if drv.free < min_gib*1024**3 and not (Path.home()/".cache/huggingface/hub/models--ibm-granite--granite-3.3-8b-instruct").is_dir():
        ap.error(f"Less than {min_gib} GiB of local scratch available before setup")
    from long_run import name, save, load
    print("GPU_READY", name(), flush=True)
    probe=a.out/"bootstrap_probe.json";check={"t":time.time_ns()}
    save(probe,check)
    if load(probe)!=check:raise RuntimeError("Drive write read-back mismatch")
    probe.unlink()
    def run(args, timeout_s=None):
        remaining=deadline-time.time()
        if remaining < 30:
            raise RuntimeError("Outside budget before startup completed")
        subprocess.run(args, check=True, timeout=min(remaining,timeout_s) if timeout_s else remaining)
    pip_flags=["--disable-pip-version-check","--retries","2"]
    torch_check=(
        "import torch,transformers; assert transformers.__version__=='4.43.0'; "
        "assert torch.cuda.is_available(), 'No CUDA-enabled torch'; "
        "assert torch.cuda.is_bf16_supported(), 'No BF16 GPU support'; "
        "x=torch.ones((16,16),device='cuda',dtype=torch.bfloat16); assert (x@x)[0,0].item()==16; "
        "print('TORCH_READY',torch.__version__,torch.version.cuda,torch.cuda.get_device_capability(),flush=True)"
    )
    # Try the native CUDA build first. Fallback is isolated, bounded and uses public wheels.
    native=Path("/content/icml_astar_newcard_native")/"bin/python"
    py=native
    try:
        if not native.exists():
            run([sys.executable,"-m","venv","--system-site-packages",str(native.parent.parent)],180)
        run([str(native),"-m","pip","install","-q",*pip_flags,"-r",str(HERE/"requirements.txt")],600)
        run([str(native),"-c",torch_check],90)
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as problem:
        print("NATIVE_SETUP_FAILED; trying isolated Python 3.12 + torch 2.8 cu128",type(problem).__name__,flush=True)
        uv=shutil.which("uv")
        if uv is None:
            t=Path("/content/icml_astar_uv_bootstrap");t.mkdir(exist_ok=True)
            run([sys.executable,"-m","pip","install","-q",*pip_flags,"--target",str(t),"uv==0.9.27"],240)
            uv=str(t/"bin/uv")
        fb=Path("/content/icml_astar_newcard_py312")
        py=fb/"bin/python"
        if not py.exists():
            run([uv,"venv","--python","3.12","--seed",str(fb)],300)
        run([str(py),"-m","pip","install","-q",*pip_flags,"torch==2.8.0","--index-url","https://download.pytorch.org/whl/cu128"],1800)
        run([str(py),"-m","pip","install","-q",*pip_flags,"-r",str(HERE/"requirements.txt")],600)
        run([str(py),"-c",torch_check],120)
    cmd=[str(py),"-u",str(HERE/"long_run.py"),"--out",str(a.out),"--deadline-epoch",str(deadline),
         "--through",a.through,"--lanes",*a.lanes]
    os.environ.setdefault("TOKENIZERS_PARALLELISM","false")
    os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN","1")
    return subprocess.call(cmd)

if __name__ == "__main__":
    sys.exit(main())
