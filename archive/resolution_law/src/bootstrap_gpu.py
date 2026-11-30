"""Local inference smoke. The wrapper owns the run directory and the GPU lock."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


REPO = Path(__file__).resolve().parents[3]
MODELS = REPO / "results/local_runs/ancestry-budget-20261125/models"
MLXPY = MODELS.parent / "mlx_env/bin/python"
TORCHPY = Path.home() / "miniconda3/envs/aidemo/bin/python"
PARTICLE = Path.home() / "models/particle-research"
MODELNAMES = {"QM15": "qmath-4bit", "Q3": "qwen3-1.7b-4bit"}


def llm(name):
    from importlib.metadata import version
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import generate_step
    from mlx_lm.sample_utils import make_sampler

    model, tokenizer = load(str(MODELS / MODELNAMES[name]))
    seed = {"QM15": 41001, "Q3": 41002}[name]
    mx.random.seed(seed)
    ids = tokenizer.apply_chat_template(
        [{"role": "user", "content": "List the positive integers in order, starting at one."}],
        tokenize=True, add_generation_prompt=True,
    )
    output = [int(token) for token, _ in generate_step(
        mx.array(ids), model, max_tokens=16, sampler=make_sampler(temp=0.7, top_p=0.95)
    )]
    assert mx.default_device() == mx.Device(mx.gpu) and len(output) == 16
    return dict(component=name, backend="mlx-gpu", mlx=version("mlx"), mlx_lm=version("mlx-lm"),
                tokens=output, prompt_ids=ids, seed=seed, purpose="environment_only")


def diffusion():
    import torch
    import diffusers
    from diffusers import UNet2DModel

    assert torch.backends.mps.is_available()
    folder = PARTICLE / "google/ddpm-cifar10-32"
    model = UNet2DModel.from_pretrained(str(folder), local_files_only=True).to("mps").eval()
    generator = torch.Generator(device="cpu").manual_seed(41003)
    x = torch.randn(1, 3, 32, 32, generator=generator).to("mps")
    with torch.inference_mode():
        output = model(x, 0).sample
        assert output.device.type == "mps" and output.shape == x.shape and output.isfinite().all().item()
        torch.mps.synchronize()
    return dict(component="D1", backend="torch-mps", torch=torch.__version__, diffusers=diffusers.__version__,
                shape=list(output.shape), seed=41003, finite=True, purpose="environment_only")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--component", choices=[*MODELNAMES, "D1"])
    args = parser.parse_args()
    folder = Path(os.environ["RL_RUN_DIR"]).resolve()
    root = REPO / "results/local_runs/resolution_law_20261128"
    lock = json.loads((root / ".gpu.lock").read_text())
    assert folder.parent == root / "runs" and lock["run_id"] == folder.name
    if args.component:
        receipt = diffusion() if args.component == "D1" else llm(args.component)
        print(json.dumps(receipt))
        return
    receipts = []
    for component in [*MODELNAMES, "D1"]:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", HF_HUB_OFFLINE="1",
                   TOKENIZERS_PARALLELISM="false", OMP_NUM_THREADS="4",
                   OPENBLAS_NUM_THREADS="4", MKL_NUM_THREADS="4", HF_HUB_DISABLE_TELEMETRY="1",
                   MPS_ENABLE_FALLBACK="0", PYTORCH_ENABLE_MPS_FALLBACK="0")
        if component == "D1":
            env["PYTHONPATH"] = str(PARTICLE / "runtime")
        exe = TORCHPY if component == "D1" else MLXPY
        result = subprocess.run([str(exe), "-B", __file__, "--component", component],
                                env=env, stdout=subprocess.PIPE, text=True, check=True)
        receipt = json.loads(result.stdout.strip().splitlines()[-1])
        assert receipt["component"] == component
        receipts.append(receipt)
    with (folder / "rows.jsonl").open("w") as f:
        for receipt in receipts:
            f.write(json.dumps(receipt) + "\n")


if __name__ == "__main__":
    main()
